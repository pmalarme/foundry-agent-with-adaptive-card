# Software architecture

This document describes how the pirate joke agent is built: its modules, how they depend on each
other, the state it keeps and how each request flows through the code. For what the solution does
see the [README](../README.md). To configure, deploy and publish it, see
[Deploy and publish](deploy-and-publish.md).

## Contents

[Design goals](#design-goals) ·
[Modules](#modules) ·
[Dependencies between modules](#dependencies-between-modules) ·
[Conversation state](#conversation-state) ·
[Request flows](#request-flows) ·
[Behavior](#behavior) ·
[Telemetry](#telemetry) ·
[Error handling](#error-handling) ·
[Security by design](#security-by-design) ·
[Testing](#testing)

## Design goals

- **Thin wrapper.** The model does the creative work. The code only routes activities, keeps a
  bounded history, renders cards and records ratings.
- **One responsibility per module.** Routing, model access, card rendering, schema validation and
  telemetry live in separate files.
- **Pure where possible.** `cards.py` and `models.py` have no I/O, so they are easy to test and to
  reason about.
- **Untrusted input everywhere.** Model output and card action data are validated before use, and
  model output is never used as card JSON.
- **Host-agnostic cards.** Ratings use `Action.Execute` with an `Action.Submit` fallback, so the
  same card works in Teams, Microsoft 365 Copilot Chat and the Agents Playground.

## Modules

![Software architecture: main.py, handlers.py, agent.py, cards.py, models.py and telemetry.py with Foundry Models, ConversationState and Application Insights](diagrams/pirate-joke-agent/software-architecture.png)

| Module | Responsibility | Key symbols |
|---|---|---|
| [`src/main.py`](../src/main.py) | Host setup and route registration. Sets the telemetry payload default before the host starts. | `host`, `app`, `on_message`, `on_rating_execute`, `on_error` |
| [`src/handlers.py`](../src/handlers.py) | Orchestration: message and card-click routing, typing indicator, timeouts, history, rating deduplication and card updates. | `on_message`, `on_card_click`, `tell_joke`, `on_rating`, `on_execute_rating` |
| [`src/agent.py`](../src/agent.py) | Microsoft Agent Framework `Agent` on `FoundryChatClient`. Holds the pirate instructions and the JSON joke contract. Creates the client lazily with `DefaultAzureCredential`. | `AGENT_NAME`, `get_agent`, `ask` |
| [`src/cards.py`](../src/cards.py) | Pure Adaptive Card 1.5 builders and the Activity attachment wrapper. | `joke_card`, `text_card`, `thanks_card`, `error_card`, `to_activity`, `RATE_VERB` |
| [`src/models.py`](../src/models.py) | Pydantic joke schema and safe parsing of model output. | `Joke`, `parse_joke` |
| [`src/telemetry.py`](../src/telemetry.py) | OpenTelemetry `joke_rating` span. Comments are recorded only when `LOG_PAYLOAD=true`. | `record_rating`, `log_payload` |

### Routes

| Incoming activity | Route in `main.py` | Handler |
|---|---|---|
| `message` with text | `@app.activity("message")` | `handlers.on_message` → `tell_joke` |
| `message` with `value.type == "another"` (`Action.Submit`) | `@app.activity("message")` | `handlers.on_card_click` → `tell_joke` |
| `message` with `value.type == "rating"` (`Action.Submit` fallback) | `@app.activity("message")` | `handlers.on_card_click` → `on_rating` |
| `invoke` `adaptiveCard/action` with verb `rate` (`Action.Execute`) | `@app.adaptive_card.action_execute(RATE_VERB)` | `handlers.on_execute_rating` |
| Unhandled exception | `@app.error` | Logs the error and sends a generic reply |

## Dependencies between modules

```text
main.py ──► handlers.py ──► agent.py      ──► Foundry Models (DefaultAzureCredential)
                  │    ──► cards.py      ──► models.py
                  │    ──► models.py
                  │    ──► telemetry.py  ──► OpenTelemetry → Application Insights
                  └──► ConversationState (FoundryStorage hosted, MemoryStorage locally)
```

- Dependencies point one way. `cards.py`, `models.py` and `telemetry.py` never import `handlers.py`.
- `handlers.py` receives the model call as an injectable `ask` parameter (default `agent.ask`), so
  tests replace it with a stub and never call Azure.
- The Activity host owns storage, authentication and the OpenTelemetry exporter. The code adds no
  storage, auth or exporter configuration of its own.

## Conversation state

All state lives in the SDK's `ConversationState`, keyed by the conversation ID. The host chooses
`FoundryStorage` when hosted and `MemoryStorage` locally.

| Key | Content | Bound |
|---|---|---|
| `history` | User and assistant messages sent to the model. Valid jokes are stored as compact JSON. | `MAX_TURNS` (60) complete exchanges and `MAX_HISTORY_BYTES` (24 KiB of UTF-8 text) |
| `ratings` | First score per card `rating_id` | `MAX_RATING_IDS` (256) most recent cards |
| `card_activities` | Sent message ID per card `rating_id`, used to update the original card | `MAX_RATING_IDS` (256) most recent cards |

The newest message always has priority over history and is never cut off. An exchange too large to
store on its own is skipped without clearing earlier history.

## Request flows

### New joke

A user message or the **Another joke** button (`Action.Submit`, which arrives as a message with
`activity.value` and no text).

![Sequence for a new joke: typing indicator, history, model call, card rendering, history save and card send, with the timeout path](diagrams/pirate-joke-agent/request-new-joke.png)

1. `on_message` routes text, or `on_card_click` routes `another`, to `tell_joke`.
2. `tell_joke` sends a typing indicator and keeps it alive while the model works.
3. It trims history to the byte budget and calls `agent.ask` with `AGENT_TIMEOUT_SECONDS`
   (default 60).
4. `parse_joke` validates the reply. A valid joke renders with `joke_card`; anything else is placed
   in a `TextBlock` by `text_card`.
5. The exchange is saved to `history`, the card gets a new `rating_id`, and the sent message ID is
   stored in `card_activities` when the channel returns one.

### Rating with `Action.Execute`

Used by Teams and Microsoft 365 Copilot Chat.

![Sequence for an Action.Execute rating: validation, deduplication, telemetry, best-effort update of the original card and the invoke response](diagrams/pirate-joke-agent/request-rating-execute.png)

1. The host routes the `adaptiveCard/action` invoke with verb `rate` to `on_execute_rating`.
2. `_process_rating` clamps the score to 1-5, keeps the first score for the `rating_id`, and calls
   `telemetry.record_rating` only for a new rating.
3. The handler looks up the original message ID in `card_activities` (or uses `reply_to_id`) and
   tries `update_activity` with a one-second timeout (`EXECUTE_UPDATE_TIMEOUT`). This keeps the
   rating visible when the host redraws the transcript.
4. It returns an `AdaptiveCardInvokeResponse` whose value is the rated card, even if the update
   failed. The model is not called.

### Rating with the `Action.Submit` fallback

Used by hosts without Universal Actions.

![Sequence for an Action.Submit rating: validation, deduplication, telemetry, card update or text reply](diagrams/pirate-joke-agent/request-rating-submit.png)

1. `on_card_click` routes `value.type == "rating"` to `on_rating`.
2. `_process_rating` validates, deduplicates and records the rating as above.
3. The handler tries to replace the original message (`reply_to_id`) with the rated card. If the
   channel does not support updates, it sends a short text reply for a new rating and nothing for a
   repeated click.

## Behavior

- **Message** (for example "sharks"): typing indicator, then the agent call with recent history
  to help avoid repeating jokes. Then a card with the setup, a hidden punchline,
  **Reveal punchline** (`Action.ToggleVisibility`), **1⭐ to 5⭐** rating buttons, an optional comment
  and **🦜 Another joke, Cap'n!**
- **Invalid JSON from the model:** a plain text card, still with rating buttons. Model output is only
  placed in a `TextBlock`, never used as card JSON.
- **Another joke** uses `Action.Submit`, which arrives as a message with `activity.value` and no text.
- **Rating** uses `Action.Execute` (an `adaptiveCard/action` invoke) with an `Action.Submit` fallback.
  The Execute route returns a replacement card and also attempts a time-limited update of the
  original message. In Microsoft 365 Copilot Chat, the rated card stays rated after requesting
  another joke, and the new card can be rated separately. The Submit route updates the original
  message when supported, otherwise it sends a short text reply. The agent keeps the first score
  for each of the last 256 rated card IDs per conversation. Only the first rating records a
  `joke_rating` span (agent name, conversation ID, score, and the comment only if `LOG_PAYLOAD=true`).
- **History:** SDK `ConversationState`, keyed by the Teams conversation id. The host uses
  `FoundryStorage` when hosted and `MemoryStorage` locally. The agent stores up to 60 complete
  exchanges or 24 KiB of UTF-8 message text, whichever limit is reached first. Valid joke replies
  are saved as compact JSON. The new message gets priority over history and is never cut off;
  an exchange too large to save on its own is skipped without clearing earlier history.
- **Errors and timeouts** (`AGENT_TIMEOUT_SECONDS`, default 60) show a pirate-flavoured error card.

## Telemetry

When hosted, the agentserver host sets up OpenTelemetry itself and exports to **Application Insights**
using `APPLICATIONINSIGHTS_CONNECTION_STRING`, which Foundry injects into the container. The project
needs an Application Insights resource connected. MAF agent and model spans and the custom
`joke_rating` span all go there, so you don't set `OTEL_EXPORTER_OTLP_ENDPOINT`. That variable is only
an optional extra exporter, for example a local collector.

Find ratings in Application Insights, for example:

```kusto
dependencies | where name == "joke_rating"
| summarize avg(toint(customDimensions["joke.rating"])), count() by bin(timestamp, 1d)
```

> [!NOTE]
> **Privacy:** the host records prompt and response text by default. `main.py` turns this off unless
> `LOG_PAYLOAD=true`, through `OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT`.

## Error handling

| Situation | Behavior |
|---|---|
| Model call exceeds `AGENT_TIMEOUT_SECONDS` | Error card; history unchanged |
| Model call raises | Exception logged; error card; history unchanged |
| Model reply is not a valid joke | Reply shown as plain text in a `TextBlock`, still with rating buttons |
| Rating missing or not a number | Ignored (`Action.Submit`) or an error card (`Action.Execute`) |
| Card update fails or times out | Logged by exception type only; the flow continues |
| Any other unhandled exception | `@app.error` logs it and sends a generic reply without details |

## Security by design

- **Identity:** `DefaultAzureCredential` only; no keys or connection strings in code.
- **Untrusted model output:** validated with Pydantic; never used as card JSON.
- **Untrusted card data:** rating clamped to 1-5, `rating_id` length-checked, embedded joke
  re-validated.
- **Bounded resources:** history, ratings and stored message IDs are capped; external calls have
  timeouts.
- **Privacy by default:** prompts, replies and comments are not recorded in telemetry unless
  `LOG_PAYLOAD=true`. Update failures log only the exception type.

## Testing

[`tests/test_app.py`](../tests/test_app.py) covers card rendering, message and click routing, the
invalid-JSON fallback, history bounds, rating deduplication and both card update paths. The model is
always replaced by a stub. The SDK contracts behind the code are recorded in
[`NOTES.md`](../NOTES.md).
