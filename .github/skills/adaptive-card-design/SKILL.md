---
name: adaptive-card-design
description: Rules for building and changing Adaptive Cards, card actions and rating handling for Teams and Microsoft 365 Copilot Chat in this agent. Use when editing src/cards.py or card-click handling.
metadata:
  owner: developer
---

# Adaptive Card design

## Rules

- Build cards only in `src/cards.py` with pure functions that return `dict` payloads
  (`joke_card`, `text_card`, `thanks_card`, `error_card`). Wrap them with `to_activity` before sending.
- Target **schema 1.5**. Teams and Copilot Chat render 1.5 reliably; check host support before
  using newer elements.
- Never embed raw model output as card JSON. Put untrusted text in `TextBlock.text` only.
- Keep cards small: one setup, a hidden punchline, ratings, an optional comment and one follow-up button.

## Actions

| Action | Use | Arrives as |
|---|---|---|
| `Action.Submit` (`type: another`) | **Another joke** | Message activity with `activity.value`, no text |
| `Action.Execute` (verb `rate`, `type: rating`) | Ratings | `adaptiveCard/action` invoke, handled by `handlers.on_execute_rating` |
| `Action.Submit` (`type: rating`) | Rating fallback for hosts without Execute | Message activity, handled by `handlers.on_rating` |
| `Action.ToggleVisibility` | Reveal punchline | Client-side only |

- Every action `data` carries a `type` so `handlers.on_card_click` can route it; unknown types are ignored.
- Ratings carry a `rating_id` that is unique per card. The first score wins; later clicks re-render
  the saved score and do not record telemetry again.
- The Execute route must return an `AdaptiveCardInvokeResponse` with the replacement card. Updating
  the original message is best effort, with a short timeout.

## Testing

- Assert on the card structure (element types, action `data`), not on exact JSON strings.
- Cover the fallback text card and the Submit path, not only Execute.
- Check the card in the Microsoft 365 Agents Playground locally, then in Teams and Copilot Chat after
  deployment, because action support is host-dependent.
