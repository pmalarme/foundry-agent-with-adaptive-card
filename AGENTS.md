# AGENTS.md

Guidance for AI coding agents and humans working in this repository. GitHub Copilot also reads
[`.github/copilot-instructions.md`](.github/copilot-instructions.md) and the path-specific files in
[`.github/instructions/`](.github/instructions/).

This project was built with the microsoft-foundry skill. Before working on or answering questions
about Foundry agents, read the microsoft-foundry skill first.

## Project

A sample Python **Foundry hosted agent** that speaks the **Activity** protocol and replies in
Microsoft Teams and Microsoft 365 Copilot Chat with Adaptive Cards (pirate jokes with 1-5 star
ratings). It is a sample, not a production service.

| Path | Purpose |
|---|---|
| `src/` | Agent code deployed to Foundry: `main.py` (host and routes), `handlers.py` (routing, history, ratings), `agent.py` (Microsoft Agent Framework client), `cards.py` (pure card builders), `models.py` (Pydantic schema), `telemetry.py` (OpenTelemetry) |
| `tests/` | pytest suite; the model is always stubbed |
| `scripts/deploy.py` | Source ZIP deployment to Foundry without Azure Bot Service |
| `scripts/enable-m365-endpoint.http` | Private-network Activity endpoint configuration |
| `docs/architecture.md` | Software architecture: modules, state and request flows |
| `docs/diagrams/` | Architecture and request diagrams (only PNGs are tracked) |
| `NOTES.md` | Verified SDK APIs and open questions |

## Setup and checks

Follow the [development setup](DEVELOPING.md#set-up) and run all
[quality checks](DEVELOPING.md#quality-checks) before handing work back. See the
[Copilot policy](.github/copilot-instructions.md) for the gates on commits, pull requests and
deployments.

## Core principles

Apply these to every change, in code, scripts, docs and pipelines.

| Principle | In this repository |
|---|---|
| **KISS** | Prefer the simplest design that works. The wrapper stays thin; no frameworks or abstractions without a second use. |
| **SOLID** | One responsibility per module (`cards.py` builds cards, `handlers.py` routes, `agent.py` calls the model). Inject collaborators (`ask=`) instead of hard-wiring them. |
| **DRY** | One source of truth: card actions in `cards.py`, state keys and limits as named constants in `handlers.py`, deployment settings in `azure.yaml`. |
| **Boy Scout rule** | Leave touched code a little cleaner: fix nearby naming, docstrings or dead code, but don't widen the change's scope. |
| **Clean Code** | Intention-revealing names, small functions, Google-style docstrings on every public module, class and function, no commented-out code, tests that read as specifications. |
| **Security by Design** | Treat model output and card data as untrusted: validate with Pydantic, never use model output as card JSON, bound history and IDs, timeouts on external calls, least-privilege identities. |
| **Security by Default** | No secrets or real resource names in the repository; `DefaultAzureCredential` only; `LOG_PAYLOAD=false` by default; read-only workflow tokens; actions pinned to commit SHAs; no public ingress or Azure Bot Service. |

## Hard rules

- Never commit secrets, keys, connection strings, IP addresses, tenant or subscription IDs, or real
  resource names. Use placeholders in docs and `.env.example`.
- Do not use `azd deploy` or `azd up` for this agent: the Activity extension can provision an Azure
  Bot Service. Use `scripts/deploy.py`.
- Verify every SDK API against the installed package source before using it, and record it in
  `NOTES.md`.
- Pin dependency versions. Dependabot proposes updates.
- Every behavior change needs a focused test and updated documentation.

## Agents and skills

Custom agents live in [`.github/agents/`](.github/agents/). Each profile lists its workflow, skills
and allowed peer handoffs. Skills use Copilot's `.github/skills/<name>/SKILL.md` layout, with
`metadata.owner` grouping them by agent or `shared`.

| Agent | Use for | Skills |
|---|---|---|
| [`developer`](.github/agents/developer.agent.md) | Implementing features and fixes | `implement-change`, `adaptive-card-design` |
| [`reviewer`](.github/agents/reviewer.agent.md) | Reviewing changes before merge | `code-review`, `security-review` |
| [`devops`](.github/agents/devops.agent.md) | Deploying, publishing and pipelines | `deploy-hosted-agent`, `publish-to-m365` |

**Shared:** [`agent-handoff`](.github/skills/agent-handoff/SKILL.md),
[`commit-changes`](.github/skills/commit-changes/SKILL.md), and
[`create-pull-request`](.github/skills/create-pull-request/SKILL.md).
