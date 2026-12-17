---
name: implement-change
description: Test-first workflow for implementing a feature or fix in the pirate joke hosted agent, including docstrings, lint and documentation updates. Use for any change under src/ or tests/.
metadata:
  owner: developer
---

# Implement a change

1. **Understand.** Read the affected module, its tests in `tests/test_app.py`, and the relevant
   section of [`docs/architecture.md`](../../../docs/architecture.md) and `NOTES.md`. Identify which module owns the behavior:
   - card JSON: `src/cards.py` (pure functions only)
   - routing, history, ratings, state: `src/handlers.py`
   - model call and instructions: `src/agent.py`
   - reply schema: `src/models.py`
   - spans: `src/telemetry.py`
   - host wiring and routes: `src/main.py`
2. **Verify APIs.** For any SDK call you have not used before, read its source under
   `.venv/Lib/site-packages/` and add the class, method and source file to `NOTES.md`. If the
   API is unclear, list it as an open question instead of guessing.
3. **Write the test first.** Add a focused test that fails without the change. Stub the model
   through the injected `ask=` argument; never call Azure from tests.
4. **Implement minimally (KISS, DRY).** Reuse existing helpers and constants. Put new limits and
   keys in named constants. Keep `cards.py` free of I/O.
5. **Document.** Google-style docstrings on every new public symbol; update
   [`docs/architecture.md`](../../../docs/architecture.md) when behavior or architecture change, and
   [`docs/deploy-and-publish.md`](../../../docs/deploy-and-publish.md) when configuration or limits
   change.
6. **Boy Scout pass.** Tidy only what you touched: names, docstrings, dead code.
7. **Validate.** Apply formatting with `.venv\Scripts\python -m ruff format .`, then run every
   [quality check](../../../DEVELOPING.md#quality-checks) and fix failures in scope.
8. **Hand over.** Summarize the change, the tests added, each check's result and anything the
   `devops` agent must deploy. Request review as described in
   [`agent-handoff`](../agent-handoff/SKILL.md).

## Security checklist

- Model output is never parsed into card JSON; it goes through `models.parse_joke` or a `TextBlock`.
- Card action data (`activity.value`) is validated before use; unknown types are ignored.
- New state is bounded (count and size).
- New external calls have timeouts and catch specific exceptions.
- No user text in logs or spans unless `LOG_PAYLOAD=true`.
