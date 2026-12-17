"""Adaptive Card (schema 1.5) builders.

All functions are pure: data in, card ``dict`` out. They never embed model output as card JSON;
untrusted text is only ever placed in a ``TextBlock``.

Rating buttons use ``Action.Execute`` (Universal Actions) with an ``Action.Submit`` fallback, so
clients that support Universal Actions get an in-place card replacement while older clients still
send a message activity.
"""

from microsoft_agents.activity import Activity, ActivityTypes, Attachment

from models import Joke

CONTENT_TYPE = "application/vnd.microsoft.card.adaptive"
"""MIME type of an Adaptive Card attachment and invoke response."""

ANOTHER_JOKE = {"type": "Action.Submit", "title": "🦜 Another joke, Cap'n!", "data": {"type": "another"}}
"""Card action that asks for a new joke. Arrives as a message activity with ``value.type == "another"``."""

RATE_VERB = "rate"
"""``Action.Execute`` verb routed to the rating invoke handler."""


def _card(body: list[dict], actions: list[dict] | None = None) -> dict:
    """Wrap body elements and actions in an Adaptive Card 1.5 envelope."""
    card = {
        "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
        "type": "AdaptiveCard",
        "version": "1.5",
        "body": body,
    }
    if actions:
        card["actions"] = actions
    return card


def _text(text: str, **style) -> dict:
    """Return a wrapping ``TextBlock`` with optional style properties."""
    return {"type": "TextBlock", "text": text, "wrap": True, **style}


def _rating(joke: Joke | None, rating: int | None, rating_id: str | None = None) -> list[dict]:
    """Return the rating section: five buttons and a comment box, or a thank-you line once rated.

    Each button carries the joke and ``rating_id`` so the handler can redraw the card and
    deduplicate repeated clicks without server-side lookups.
    """
    if rating:
        stars = "⭐" * rating
        return [_text(f"Ye rated it {stars} ({rating}/5). Arr, thank ye, matey!", isSubtle=True, separator=True)]

    def button(stars: int) -> dict:
        data = {"type": "rating", "rating": stars}
        if rating_id:
            data["rating_id"] = rating_id
        if joke:
            data["joke"] = joke.model_dump()
        submit = {"type": "Action.Submit", "title": f"{stars}⭐", "data": data}
        return {"type": "Action.Execute", "title": f"{stars}⭐", "verb": RATE_VERB, "data": data, "fallback": submit}

    return [
        _text("Rate me joke:", weight="Bolder", separator=True),
        {"type": "ActionSet", "actions": [button(n) for n in range(1, 6)]},
        {"type": "Input.Text", "id": "comment", "placeholder": "Optional comment", "isMultiline": True},
    ]


def joke_card(joke: Joke, rating: int | None = None, rating_id: str | None = None) -> dict:
    """Build the joke card.

    Args:
        joke: The validated joke.
        rating: ``None`` for an unrated card (hidden punchline, reveal toggle, rating buttons);
            1-5 for a rated card (punchline visible, thank-you line, no rating controls).
        rating_id: Unique ID for this card, embedded in the rating buttons for deduplication.

    Returns:
        The Adaptive Card as a ``dict``.
    """
    body = [
        _text("🏴‍☠️ Cap'n Jokebeard says…", size="Medium", weight="Bolder"),
        _text(joke.setup),
        {
            "type": "Container",
            "id": "punchline",
            "isVisible": rating is not None,
            "items": [_text(joke.punchline, weight="Bolder", color="Accent")],
        },
    ]
    actions = [ANOTHER_JOKE]
    if rating is None:
        reveal = {"type": "Action.ToggleVisibility", "title": "Reveal punchline", "targetElements": ["punchline"]}
        actions.insert(0, reveal)
    return _card(body + _rating(joke, rating, rating_id), actions)


def text_card(text: str, rating_id: str | None = None) -> dict:
    """Build the fallback card used when the model did not return valid joke JSON.

    Args:
        text: The model's raw reply, shown verbatim in a ``TextBlock`` only.
        rating_id: Unique ID for this card, embedded in the rating buttons.

    Returns:
        The Adaptive Card as a ``dict``.
    """
    return _card([_text(text), *_rating(None, None, rating_id)], [ANOTHER_JOKE])


def thanks_card(rating: int) -> dict:
    """Build the rated card used when the original joke is not available.

    Args:
        rating: Accepted score from 1 to 5.

    Returns:
        The Adaptive Card as a ``dict``.
    """
    return _card(_rating(None, rating), [ANOTHER_JOKE])


def error_card(message: str) -> dict:
    """Build a friendly error card.

    Args:
        message: User-facing text. Never include exception details or internal identifiers.

    Returns:
        The Adaptive Card as a ``dict``.
    """
    return _card([_text("Shiver me timbers!", weight="Bolder", color="Attention"), _text(message)])


def to_activity(card: dict, activity_id: str | None = None) -> Activity:
    """Wrap a card in a message activity.

    Args:
        card: Adaptive Card ``dict``.
        activity_id: Existing message ID to target with ``update_activity``; ``None`` for a new message.

    Returns:
        A message :class:`~microsoft_agents.activity.Activity` with one Adaptive Card attachment.
    """
    return Activity(
        type=ActivityTypes.message,
        id=activity_id,
        attachments=[Attachment(content_type=CONTENT_TYPE, content=card)],
    )
