"""Activity message and Adaptive Card action handlers.

Responsibilities:

* Route text messages and ``Action.Submit`` clicks (:func:`on_message`).
* Ask the model for a joke with bounded conversation history and a typing indicator
  (:func:`tell_joke`).
* Accept ratings from ``Action.Execute`` invokes (:func:`on_execute_rating`) and from the
  ``Action.Submit`` fallback (:func:`on_rating`). Each card accepts its first score only.

State lives in the SDK's ``ConversationState``, keyed by the channel conversation ID:
FoundryStorage when hosted, MemoryStorage locally. Ratings never call the model.
"""

import asyncio
import contextlib
import logging
import os
from uuid import uuid4

from aiohttp import ClientError
from microsoft_agents.activity import Activity, ActivityTypes, AdaptiveCardInvokeResponse
from pydantic import ValidationError

import agent
import cards
import telemetry
from models import Joke, parse_joke

logger = logging.getLogger("pirate-joke-agent")

HISTORY_KEY = "history"
"""ConversationState key for the list of ``{"role", "text"}`` turns."""
RATINGS_KEY = "ratings"
"""ConversationState key mapping rating IDs to the first accepted score."""
CARD_ACTIVITIES_KEY = "card_activities"
"""ConversationState key mapping rating IDs to the sent card's message ID."""
MAX_TURNS = 60
"""Maximum number of complete user/assistant exchanges kept in history."""
MAX_HISTORY_BYTES = 24 * 1024
"""Maximum UTF-8 size of the history passed to the model."""
MAX_RATING_IDS = 256
"""Number of recent card IDs remembered per conversation for ratings and message IDs."""
EXECUTE_UPDATE_TIMEOUT = 1.0
"""Seconds allowed for the best-effort original-message update during an invoke."""
ANOTHER_JOKE_PROMPT = "Tell me another joke."
"""Prompt sent to the model when the user clicks *Another joke*."""


def _text_bytes(text: str) -> int:
    """Return the UTF-8 size of ``text`` in bytes."""
    return len(text.encode("utf-8"))


def _recent_history(history: list[dict], budget: int = MAX_HISTORY_BYTES) -> list[dict]:
    """Return the longest suffix of complete exchanges within the turn and byte limits.

    Args:
        history: Alternating user/assistant turns, oldest first.
        budget: Maximum UTF-8 bytes for the returned turns.

    Returns:
        A contiguous suffix of ``history`` containing whole user/assistant pairs.
    """
    start = len(history)
    for _ in range(min(MAX_TURNS, len(history) // 2)):
        user, assistant = history[start - 2 : start]
        budget -= _text_bytes(user["text"]) + _text_bytes(assistant["text"])
        if budget < 0:
            break
        start -= 2
    return history[start:]


def _timeout() -> float:
    """Return the model call timeout in seconds from ``AGENT_TIMEOUT_SECONDS`` (default 60)."""
    return float(os.getenv("AGENT_TIMEOUT_SECONDS", "60"))


async def _keep_typing(context) -> None:
    """Resend the typing indicator every 3 seconds until cancelled.

    Teams hides a typing indicator after a few seconds, so it must be repeated during long calls.
    """
    while True:
        await asyncio.sleep(3)
        await context.send_activity(Activity(type=ActivityTypes.typing))


async def on_message(context, state, ask=agent.ask) -> None:
    """Handle a message activity.

    A message with a ``value`` dict containing ``type`` is an ``Action.Submit`` click and is routed
    to :func:`on_card_click`. Otherwise non-empty text asks for a joke.

    Args:
        context: The SDK turn context.
        state: The SDK turn state (``state.conversation`` is used).
        ask: Model call, injectable for tests. Defaults to :func:`agent.ask`.
    """
    value = context.activity.value
    if isinstance(value, dict) and value.get("type"):
        await on_card_click(context, state, value, ask)
        return
    text = (context.activity.text or "").strip()
    if text:
        await tell_joke(context, state, text, ask)


async def on_card_click(context, state, value: dict, ask=agent.ask) -> None:
    """Route an ``Action.Submit`` click by ``value["type"]``.

    Args:
        context: The SDK turn context.
        state: The SDK turn state.
        value: The submitted card data. Supported types: ``another`` and ``rating``.
        ask: Model call, injectable for tests.
    """
    kind = value.get("type")
    if kind == "another":
        await tell_joke(context, state, ANOTHER_JOKE_PROMPT, ask)
    elif kind == "rating":
        await on_rating(context, state, value)
    else:
        logger.warning("Unknown card action type: %s", kind)


async def tell_joke(context, state, text: str, ask=agent.ask) -> None:
    """Ask the model for a joke and send it as an Adaptive Card.

    Sends a typing indicator while the model works, saves the exchange to bounded history,
    and remembers the sent card's message ID for later in-place rating updates. Timeouts and
    model errors produce a friendly error card; history is unchanged in that case.

    Args:
        context: The SDK turn context.
        state: The SDK turn state.
        text: The user's prompt.
        ask: Model call, injectable for tests.
    """
    history = state.conversation.get_value(HISTORY_KEY, list) or []
    user = {"role": "user", "text": text}
    messages = [*_recent_history(history, MAX_HISTORY_BYTES - _text_bytes(text)), user]

    await context.send_activity(Activity(type=ActivityTypes.typing))
    typing = asyncio.create_task(_keep_typing(context))
    try:
        raw = await asyncio.wait_for(ask(messages), _timeout())
    except TimeoutError:
        await context.send_activity(cards.to_activity(cards.error_card("The Cap'n be lost at sea. Try again, matey!")))
        return
    except Exception:
        logger.exception("Agent call failed")
        error = cards.error_card("The Cap'n can't talk right now. Try again later.")
        await context.send_activity(cards.to_activity(error))
        return
    finally:
        typing.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await typing

    joke = parse_joke(raw)
    reply_text = joke.model_dump_json() if joke is not None else raw
    if _text_bytes(text) + _text_bytes(reply_text) <= MAX_HISTORY_BYTES:
        history = [*history, user, {"role": "assistant", "text": reply_text}]
    state.conversation.set_value(HISTORY_KEY, _recent_history(history))

    rating_id = uuid4().hex
    card = cards.joke_card(joke, rating_id=rating_id) if joke else cards.text_card(raw, rating_id)
    sent = await context.send_activity(cards.to_activity(card))
    if sent.id:
        activity_ids = state.conversation.get_value(CARD_ACTIVITIES_KEY, dict) or {}
        activity_ids[rating_id] = sent.id
        state.conversation.set_value(CARD_ACTIVITIES_KEY, dict(list(activity_ids.items())[-MAX_RATING_IDS:]))


def _rating_id(context, value: dict) -> str | None:
    """Return the card's rating ID, falling back to the replied-to message ID for older cards."""
    rating_id = value.get("rating_id")
    if isinstance(rating_id, str) and 0 < len(rating_id) <= 128:
        return rating_id
    reply_to_id = getattr(context.activity, "reply_to_id", None)
    return reply_to_id if isinstance(reply_to_id, str) and reply_to_id else None


def _remember_rating(state, rating_id: str | None, rating: int) -> tuple[int, bool]:
    """Store the first score for ``rating_id``.

    Args:
        state: The SDK turn state.
        rating_id: Card identifier; ``None`` disables deduplication.
        rating: The submitted score.

    Returns:
        ``(score, duplicate)``: the accepted score (the earlier one for duplicates) and whether
        this submission repeated an earlier rating.
    """
    if not rating_id:
        return rating, False

    ratings = state.conversation.get_value(RATINGS_KEY, dict)
    if not isinstance(ratings, dict):
        ratings = {}
    existing = ratings.get(rating_id)
    if existing is not None:
        return existing, True

    ratings[rating_id] = rating
    if len(ratings) > MAX_RATING_IDS:
        ratings = dict(list(ratings.items())[-MAX_RATING_IDS:])
    state.conversation.set_value(RATINGS_KEY, ratings)
    return rating, False


def _joke_from_value(value: dict) -> Joke | None:
    """Return the joke embedded in card action data, or ``None`` if absent or invalid."""
    raw_joke = value.get("joke")
    if not isinstance(raw_joke, dict):
        return None
    try:
        return Joke.model_validate(raw_joke)
    except ValidationError:
        logger.warning("Ignoring invalid joke data on a rating action")
        return None


async def _process_rating(context, state, value: dict) -> tuple[int, bool, Joke | None] | None:
    """Validate, deduplicate and record a rating.

    Args:
        context: The SDK turn context.
        state: The SDK turn state.
        value: Card action data with ``rating`` and optionally ``rating_id``, ``joke`` and ``comment``.

    Returns:
        ``(score, duplicate, joke)``, or ``None`` when the rating is missing or not a number.
        Scores are clamped to 1-5. Telemetry is recorded only for new ratings.
    """
    try:
        rating = min(5, max(1, int(value.get("rating"))))
    except (TypeError, ValueError):
        logger.warning("Ignoring rating click without a valid rating")
        return None

    rating_id = _rating_id(context, value)
    rating, duplicate = _remember_rating(state, rating_id, rating)
    if duplicate:
        logger.info("Duplicate rating ignored for agent=%s", agent.AGENT_NAME)
    else:
        telemetry.record_rating(
            agent_name=agent.AGENT_NAME,
            conversation_id=context.activity.conversation.id,
            rating=rating,
            comment=value.get("comment"),
        )
    return rating, duplicate, _joke_from_value(value)


def _rated_card(rating: int, joke: Joke | None) -> dict:
    """Return the rated joke card, or a thank-you card when the joke is unknown."""
    return cards.joke_card(joke, rating) if joke else cards.thanks_card(rating)


async def _update_rating_card(context, card_id: str, card: dict, timeout: float | None = None) -> bool:
    """Replace a sent message with ``card``.

    Args:
        context: The SDK turn context.
        card_id: Message ID of the card to replace.
        card: The replacement Adaptive Card.
        timeout: Optional limit in seconds; ``None`` waits for the channel.

    Returns:
        ``True`` if the channel accepted the update; ``False`` on connector errors, timeouts or
        channels that do not support updates. Failures are logged without message content.
    """
    try:
        async with asyncio.timeout(timeout):
            await context.update_activity(cards.to_activity(card, activity_id=card_id))
    except (ClientError, TimeoutError, RuntimeError, ValueError) as error:
        logger.warning("Rating card activity update failed: %s", type(error).__name__)
        return False
    logger.info("Rating card activity update succeeded")
    return True


async def on_rating(context, state, value: dict) -> None:
    """Handle a rating from the ``Action.Submit`` fallback.

    Updates the original card when the channel supports it. Otherwise sends a short text reply
    for new ratings; repeated clicks send nothing.

    Args:
        context: The SDK turn context.
        state: The SDK turn state.
        value: The submitted card data.
    """
    result = await _process_rating(context, state, value)
    if result is None:
        return
    rating, duplicate, joke = result
    card_id = context.activity.reply_to_id
    if card_id and await _update_rating_card(context, card_id, _rated_card(rating, joke)):
        return
    if not duplicate:
        await context.send_activity(f"Arr, ye gave it {rating}/5. Thank ye, matey!")


async def on_execute_rating(context, state, data) -> AdaptiveCardInvokeResponse:
    """Handle an ``Action.Execute`` rating invoke.

    Records the rating, makes a time-bounded attempt to update the original message so the
    rating survives a transcript redraw, and returns the rated card as the invoke response.

    Args:
        context: The SDK turn context.
        state: The SDK turn state.
        data: The action's ``data`` object (any type; non-dicts are treated as empty).

    Returns:
        An HTTP 200 invoke response whose value is the rated card, or an error card when the
        rating is invalid.
    """
    value = data if isinstance(data, dict) else {}
    result = await _process_rating(context, state, value)
    if result is None:
        card = cards.error_card("I couldn't read that rating. Please try again, matey!")
    else:
        rating, _, joke = result
        card = _rated_card(rating, joke)
        activity_ids = state.conversation.get_value(CARD_ACTIVITIES_KEY, dict) or {}
        card_id = activity_ids.get(_rating_id(context, value)) or context.activity.reply_to_id
        if card_id:
            await _update_rating_card(context, card_id, card, timeout=EXECUTE_UPDATE_TIMEOUT)
        else:
            logger.info("Rating card activity update skipped: no original activity ID")
    return AdaptiveCardInvokeResponse(status_code=200, type=cards.CONTENT_TYPE, value=card)
