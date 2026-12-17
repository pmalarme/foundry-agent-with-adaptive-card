---
applyTo: "**/*.py"
---

# Python instructions

- Target Python 3.12 locally and 3.13 in the Foundry runtime. Use modern syntax (`X | None`,
  built-in generics).
- Write Google-style PyDoc docstrings for every public module, class, function and module-level
  constant that is part of the contract. Document `Args`, `Returns` and `Raises` when relevant.
  Ruff's `D` rules enforce this outside `tests/`.
- Type-hint public functions. Keep functions small and side-effect free where possible;
  `cards.py` must stay pure.
- Use named constants instead of magic numbers or repeated strings.
- Catch specific exceptions. Log with `%s` placeholders and never log user text, tokens or
  comments unless `LOG_PAYLOAD=true` is explicitly checked.
- Validate untrusted input (model output, card action data) with Pydantic or explicit checks.
- Tests use pytest with `asyncio_mode = "auto"`. Stub the model with an injected `ask` function;
  never call Azure from tests.
- Run the [repository quality checks](../../DEVELOPING.md#quality-checks) before handoff, including
  Ruff lint, Ruff security rules and standalone Bandit.
