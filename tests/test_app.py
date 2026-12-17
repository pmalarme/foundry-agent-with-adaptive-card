import asyncio
import json
from types import SimpleNamespace

import pytest
from microsoft_agents.activity import ResourceResponse

import cards
import handlers
from models import Joke, parse_joke

JOKE = {"setup": "Why couldn't the pirate play cards?", "punchline": "He was sitting on the deck!"}


class FakeConversationState:
    def __init__(self):
        self.data = {}

    def get_value(self, key, factory=None):
        return self.data.get(key, factory() if factory else None)

    def set_value(self, key, value):
        self.data[key] = value


class FakeState:
    def __init__(self):
        self.conversation = FakeConversationState()
        self.data = self.conversation.data


class FakeContext:
    def __init__(self, text=None, value=None, reply_to_id=None, update_fails=False, sent_id=None):
        self.activity = SimpleNamespace(
            text=text, value=value, reply_to_id=reply_to_id, conversation=SimpleNamespace(id="conv-1")
        )
        self.sent, self.updated = [], []
        self.update_fails = update_fails
        self.sent_id = sent_id

    async def send_activity(self, activity):
        self.sent.append(activity)
        return ResourceResponse(id=self.sent_id) if self.sent_id else ResourceResponse()

    async def update_activity(self, activity):
        if self.update_fails:
            raise NotImplementedError
        self.updated.append(activity)


def cards_in(context):
    return [a.attachments[0].content for a in context.sent if not isinstance(a, str) and a.attachments]


def rating_buttons(card):
    return [a["data"] for b in card["body"] if b["type"] == "ActionSet" for a in b["actions"]]


# --- models ---------------------------------------------------------------


def test_parse_valid_and_fenced_json():
    assert parse_joke(json.dumps(JOKE)).punchline == "He was sitting on the deck!"
    assert parse_joke(f"```json\n{json.dumps(JOKE)}\n```").setup.startswith("Why")


@pytest.mark.parametrize("raw", ["Arr, just text", '{"setup": "no punchline"}', ""])
def test_parse_invalid_returns_none(raw):
    assert parse_joke(raw) is None


# --- cards ----------------------------------------------------------------


def test_joke_card_layout():
    card = cards.joke_card(Joke.model_validate(JOKE), rating_id="rating-1")
    assert card["version"] == "1.5"
    punchline = card["body"][2]
    assert punchline["id"] == "punchline" and punchline["isVisible"] is False
    toggle, another = card["actions"]
    assert toggle["type"] == "Action.ToggleVisibility" and toggle["targetElements"] == ["punchline"]
    assert another["data"] == {"type": "another"}
    assert [b["rating"] for b in rating_buttons(card)] == [1, 2, 3, 4, 5]
    assert rating_buttons(card)[0]["joke"] == JOKE
    rating_action = next(
        action for block in card["body"] if block["type"] == "ActionSet" for action in block["actions"]
    )
    assert rating_action["type"] == "Action.Execute"
    assert rating_action["verb"] == "rate"
    assert rating_action["data"]["rating_id"] == "rating-1"
    assert rating_action["fallback"]["type"] == "Action.Submit"
    assert rating_action["fallback"]["data"] == rating_action["data"]
    assert any(b.get("type") == "Input.Text" and b["id"] == "comment" for b in card["body"])


def test_rated_card_shows_punchline_and_thanks():
    card = cards.joke_card(Joke.model_validate(JOKE), rating=4)
    body = json.dumps(card["body"], ensure_ascii=False)
    assert card["body"][2]["isVisible"] is True
    assert "(4/5)" in body and "Input.Text" not in body and not rating_buttons(card)
    assert [a["data"]["type"] for a in card["actions"]] == ["another"]


def test_text_card_puts_raw_output_in_a_textblock_only():
    raw = '{"type": "AdaptiveCard", "body": []}'
    card = cards.text_card(raw)
    assert card["body"][0] == {"type": "TextBlock", "text": raw, "wrap": True}
    assert cards.to_activity(card).attachments[0].content_type == "application/vnd.microsoft.card.adaptive"


# --- handlers -------------------------------------------------------------


async def test_message_sends_joke_card_and_keeps_history():
    calls = []

    async def ask(history):
        calls.append(list(history))
        return f"```json\n{json.dumps(JOKE, indent=2)}\n```"

    state, context = FakeState(), FakeContext(text="sharks")
    await handlers.on_message(context, state, ask)

    assert calls[0] == [{"role": "user", "text": "sharks"}]
    assert context.sent[0].type == "typing"
    assert cards_in(context)[0]["body"][1]["text"] == JOKE["setup"]
    saved_reply = state.data[handlers.HISTORY_KEY][-1]
    assert saved_reply == {"role": "assistant", "text": json.dumps(JOKE, separators=(",", ":"))}


async def test_invalid_json_falls_back_to_text_card():
    async def ask(history):
        return "Arr, no joke today"

    context = FakeContext(text="hi")
    await handlers.on_message(context, FakeState(), ask)
    assert cards_in(context)[0]["body"][0]["text"] == "Arr, no joke today"


async def test_history_keeps_the_latest_60_complete_exchanges():
    calls = []

    async def ask(history):
        calls.append(history)
        return "ok"

    state = FakeState()
    for i in range(65):
        await handlers.on_message(FakeContext(text=f"q{i}"), state, ask)
    history = state.data[handlers.HISTORY_KEY]
    assert len(history) == 120 and history[0] == {"role": "user", "text": "q5"}
    assert calls[-1][0] == {"role": "user", "text": "q4"}
    assert calls[-1][-1] == {"role": "user", "text": "q64"}


async def test_history_drops_oldest_whole_exchange_to_fit_utf8_budget():
    reply = "\N{PARROT}" * 3000
    calls = []

    async def ask(history):
        calls.append(history)
        return reply

    state = FakeState()
    for text in ("first", "second", "third" * 150):
        await handlers.on_message(FakeContext(text=text), state, ask)

    assert [turn["text"] for turn in calls[-1]] == ["second", reply, "third" * 150]
    assert [turn["text"] for turn in state.data[handlers.HISTORY_KEY]] == ["third" * 150, reply]


async def test_oversized_exchange_leaves_prior_history_intact():
    text = "x" * (24 * 1024 + 1)

    async def ask(history):
        assert history == [{"role": "user", "text": text}]
        return "Arr!"

    state = FakeState()
    previous = [{"role": "user", "text": "sharks"}, {"role": "assistant", "text": "A shark joke"}]
    state.data[handlers.HISTORY_KEY] = previous
    context = FakeContext(text=text)
    await handlers.on_message(context, state, ask)

    assert cards_in(context)[0]["body"][0]["text"] == "Arr!"
    assert state.data[handlers.HISTORY_KEY] == previous


async def test_another_joke_click_asks_again():
    seen = []

    async def ask(history):
        seen.append(history[-1]["text"])
        return json.dumps(JOKE)

    await handlers.on_message(FakeContext(value={"type": "another"}), FakeState(), ask)
    assert seen == [handlers.ANOTHER_JOKE_PROMPT]


async def test_rating_updates_card_and_logs(monkeypatch):
    recorded = []
    monkeypatch.setattr(handlers.telemetry, "record_rating", lambda **kw: recorded.append(kw))

    async def ask(history):
        raise AssertionError("rating must not call the agent")

    value = {"type": "rating", "rating": 5, "rating_id": "rating-1", "comment": "ha!", "joke": JOKE}
    context = FakeContext(value=value, reply_to_id="card-1")
    state = FakeState()
    await handlers.on_message(context, state, ask)
    await handlers.on_message(context, state, ask)

    assert len(recorded) == 1
    assert recorded[0]["rating"] == 5 and recorded[0]["conversation_id"] == "conv-1"
    assert len(context.updated) == 2
    for updated in context.updated:
        assert updated.id == "card-1"
        assert "(5/5)" in json.dumps(updated.attachments[0].content, ensure_ascii=False)


async def test_rating_falls_back_to_text_when_update_unsupported(monkeypatch):
    recorded = []
    monkeypatch.setattr(handlers.telemetry, "record_rating", lambda **kw: recorded.append(kw))
    context = FakeContext(
        value={"type": "rating", "rating": 2, "rating_id": "rating-2"},
        reply_to_id="card-1",
        update_fails=True,
    )
    state = FakeState()
    await handlers.on_message(context, state)
    await handlers.on_message(context, state)
    assert context.sent == ["Arr, ye gave it 2/5. Thank ye, matey!"]
    assert len(recorded) == 1


async def test_action_execute_returns_rated_card_and_is_idempotent(monkeypatch):
    recorded = []
    monkeypatch.setattr(handlers.telemetry, "record_rating", lambda **kw: recorded.append(kw))
    context, state = FakeContext(), FakeState()
    data = {"rating": 4, "rating_id": "rating-3", "joke": JOKE}

    response = await handlers.on_execute_rating(context, state, data)
    duplicate = await handlers.on_execute_rating(context, state, {**data, "rating": 1})

    assert response.status_code == 200
    assert response.type == cards.CONTENT_TYPE
    assert "(4/5)" in json.dumps(response.value, ensure_ascii=False)
    assert "(4/5)" in json.dumps(duplicate.value, ensure_ascii=False)
    assert response.model_dump(mode="json", by_alias=True, exclude_none=True)["statusCode"] == 200
    assert len(recorded) == 1


async def test_action_execute_updates_original_card_without_reply_to_id(monkeypatch):
    monkeypatch.setattr(handlers.telemetry, "record_rating", lambda **kw: None)

    async def ask(history):
        return json.dumps(JOKE)

    state = FakeState()
    original = FakeContext(text="Tell me a joke", sent_id="original-card")
    await handlers.on_message(original, state, ask)
    data = rating_buttons(cards_in(original)[0])[2]

    click = FakeContext()
    response = await handlers.on_execute_rating(click, state, data)

    assert len(click.updated) == 1
    assert click.updated[0].id == "original-card"
    assert click.updated[0].attachments[0].content == response.value
    assert "(3/5)" in json.dumps(response.value, ensure_ascii=False)
    assert not click.sent


@pytest.mark.parametrize("slow", [False, True])
async def test_action_execute_still_returns_card_when_update_fails(monkeypatch, slow):
    monkeypatch.setattr(handlers.telemetry, "record_rating", lambda **kw: None)
    click = FakeContext(reply_to_id="older-card", update_fails=True)
    if slow:

        async def slow_update(activity):
            await asyncio.sleep(10)

        monkeypatch.setattr(click, "update_activity", slow_update)
        monkeypatch.setattr(handlers, "EXECUTE_UPDATE_TIMEOUT", 0.01)
    response = await handlers.on_execute_rating(click, FakeState(), {"rating": 3, "joke": JOKE})

    assert response.status_code == 200
    assert "(3/5)" in json.dumps(response.value, ensure_ascii=False)
    assert not click.sent


async def test_invalid_rating_is_ignored(monkeypatch):
    recorded = []
    monkeypatch.setattr(handlers.telemetry, "record_rating", lambda **kw: recorded.append(kw))
    context = FakeContext(value={"type": "rating", "rating": "lots"})
    await handlers.on_message(context, FakeState())
    assert not recorded and not context.sent


async def test_timeout_and_error_send_error_card(monkeypatch):
    monkeypatch.setenv("AGENT_TIMEOUT_SECONDS", "0.01")

    async def slow(history):
        import asyncio

        await asyncio.sleep(1)

    async def broken(history):
        raise RuntimeError("boom")

    for ask in (slow, broken):
        context = FakeContext(text="hi")
        await handlers.on_message(context, FakeState(), ask)
        assert cards_in(context)[0]["body"][0]["text"] == "Shiver me timbers!"
