---
name: code-review
description: Checklist for reviewing changes to the pirate joke hosted agent for correctness, design principles, tests and documentation. Use when reviewing a diff, branch or pull request.
metadata:
  owner: reviewer
---

# Code review

Start from the diff, then read enough surrounding code to judge behavior. On trusted code, run
every [quality check](../../../DEVELOPING.md#quality-checks). Report failures or checks you could
not run instead of fixing them or assuming they pass.

## Correctness

- Does the change do what it claims, including edge cases (empty input, invalid JSON, unknown
  card action, repeated clicks, timeouts, missing message ID)?
- Are async calls awaited and bounded by timeouts? Are exceptions specific?
- Is conversation state read and saved consistently, and is it bounded?
- Are SDK APIs real and recorded in `NOTES.md`?

## Design principles

- **KISS:** is there a simpler way? Any abstraction without a second use?
- **SOLID:** does each module keep one responsibility? Are collaborators injected?
- **DRY:** duplicated literals, card fragments or logic?
- **Clean Code:** clear names, small functions, docstrings that explain intent, no dead code.
- **Boy Scout:** touched code left cleaner, without unrelated churn.

## Tests and docs

- A focused test fails without the change and passes with it; the model is stubbed.
- Tests check behavior, not implementation details or constants.
- Affected docs reflect changes in behavior, configuration, architecture or limits. If a diagram
  needs an update and isn't part of the change, ask the contributor to flag it for a maintainer.

Hand security-sensitive findings to the [`security-review`](../security-review/SKILL.md) skill.
