---
name: create-pull-request
description: Open a focused pull request for this repository using the pull request template, recorded quality-check results and the environment's native pull request tool, without generating PR assessments. Use when asked to open a pull request.
metadata:
  owner: shared
---

# Create a pull request

Open a pull request only when the user has authorized it. Follow
[`.github/copilot-instructions.md`](../../copilot-instructions.md) and the
[pull request workflow](../../../CONTRIBUTING.md#pull-request-workflow).

## Preconditions

- The change is committed on a branch other than `main` with
  [`commit-changes`](../commit-changes/SKILL.md), and pushed when the tool requires it.
- Every check in [DEVELOPING.md](../../../DEVELOPING.md#quality-checks) passed. If a check fails or
  could not run, stop and report it, even for a draft.
- No review blocker remains unresolved. If review was unavailable, say so in the description.

## Steps

1. Read [`.github/pull_request_template.md`](../../pull_request_template.md) and keep all of its
   headings, checkboxes and comments.
   - **What changed and why:** the behavior change and its reason. Use `Fixes #<n>` only when the
     pull request resolves that issue; otherwise `Relates to #<n>`.
   - **Verification:** record passing checks and the outcome of any manual host testing for card
     changes. Say which hosts you could not test.
   - **Review notes:** call out dependency, permission, data handling or deployment changes.
2. Write an imperative title that matches the main commit subject.
3. Create the pull request with the environment's native pull request tool. Use `gh pr create` only
   when the user asks for it or the native tool tells you to.
4. Report the pull request URL and whether it is a draft.

## Never

- Generate, add or update a PR assessment. Leave any existing assessment block unchanged when you
  edit other parts of the description.
- Merge, approve, or enable auto-merge.
- Deploy or publish from the pull request. That is a separate, user-approved `devops` task.
- Include secrets, private logs or real resource identifiers in the title or description.
