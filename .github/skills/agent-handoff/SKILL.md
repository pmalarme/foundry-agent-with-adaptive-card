---
name: agent-handoff
description: Delegation graph, loop guards and handoff packet for the developer, reviewer and devops repository agents. Use when one of these agents invokes, recommends or receives work from another agent.
metadata:
  owner: shared
---

# Agent handoff

The repository agents are [`developer`](../../agents/developer.agent.md),
[`reviewer`](../../agents/reviewer.agent.md) and [`devops`](../../agents/devops.agent.md). Repository
policy lives in [`.github/copilot-instructions.md`](../../copilot-instructions.md) and
[AGENTS.md](../../../AGENTS.md).

## Delegation graph

| Caller | May invoke | Recommend to the user only |
|---|---|---|
| `developer` | `reviewer` | `devops` |
| `devops` | `reviewer` | `developer` |
| `reviewer` | none | `developer`, `devops` |

Invoking needs the `agent` tool. When it is unavailable, write the handoff packet below as a
recommendation for the user instead.

## Loop guards

- **One hop.** A prompt that starts with `Caller: <agent>` means you were invoked as a subagent.
  Do not invoke any agent; finish your part and return to the caller.
- Never invoke yourself or the agent that invoked you.
- Do not re-delegate work you received. If it is outside your role, return it with a recommendation.
- At most **two** `reviewer` invocations per task: the first review and one re-review after fixes.
  If Blockers remain, stop and report to the user.
- No agent invokes `devops`. Deploying, publishing and user-affecting changes need the user's
  explicit approval in the conversation, so route them through the user.

## Handoff packet

Use this shape when invoking an agent or recommending one to the user:

```text
Caller: developer
Goal: Review the rating timeout fix before commit.
Scope: src/handlers.py, tests/test_app.py (working tree diff). Out of scope: deployment.
State: ruff check pass; ruff format --check pass; ruff check --select S pass; bandit pass; pytest pass.
Ask: Findings grouped as Blocker / Should fix / Nit with file:line, and a verdict.
Constraints: Read-only. Do not invoke other agents, edit, commit, push or deploy.
Open questions: Is a 5 s update timeout acceptable for Teams?
```

- **State** lists each quality check from [DEVELOPING.md](../../../DEVELOPING.md#quality-checks) as
  pass, fail or not run. Never report an unrun check as passing.
- **Ask** names the exact output you need back.
- Never include secrets, tokens, tenant or subscription IDs, or real resource names.

## When you receive a handoff

1. Confirm the scope and re-run the checks you rely on instead of trusting the packet.
2. Stay inside the **Constraints**.
3. Return the requested output, the evidence, and the next recommended agent (or `none`).
