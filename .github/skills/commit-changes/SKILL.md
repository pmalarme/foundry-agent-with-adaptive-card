---
name: commit-changes
description: Prepare and create a focused git commit for this repository with passing quality checks, a reviewed staged diff, an imperative commit message and the trailer the environment requires. Use when asked to commit changes.
metadata:
  owner: shared
---

# Commit changes

Commit only when the user has authorized it. Follow the gates in
[`.github/copilot-instructions.md`](../../copilot-instructions.md) and the conventions in
[CONTRIBUTING.md](../../../CONTRIBUTING.md#pull-request-workflow).

## Preconditions

- Every check in [DEVELOPING.md](../../../DEVELOPING.md#quality-checks) passes on the change. If a
  check fails or could not run, stop and report it; do not commit.
- The `reviewer` agent found no open Blockers, or the user accepted the change without review.

## Steps

1. Inspect the working tree:

   ```powershell
   git --no-pager status --short
   git --no-pager diff
   ```

2. Stage only the files that belong to the change, by path. Do not use `git add -A` or `git add .`.
   Never stage `.env`, `.venv/`, caches, `docs/api/`, local logs or other generated output.
3. Review exactly what will be committed:

   ```powershell
   git --no-pager diff --staged
   ```

   Stop if it contains secrets, tokens, connection strings, IP addresses, tenant or subscription
   IDs, or real resource names.
4. Write the message: an imperative subject of about 50 characters (`Fix rating update timeout`), a
   blank line, then a body that explains why when the subject is not enough.
5. Add the `Co-authored-by` trailer that your environment's instructions require, as the last
   lines of the message, unless the user asked you not to. Do not invent a trailer, and do not add
   one twice when the tool adds it for you.
6. Commit with `git commit`. Never use `--no-verify`, never amend or rewrite commits that were
   already pushed, and never force-push without the user's approval.
7. Push only when asked. Report the commit SHA, subject and files.

Open a pull request with [`create-pull-request`](../create-pull-request/SKILL.md).
