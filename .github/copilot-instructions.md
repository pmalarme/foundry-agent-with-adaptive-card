# Copilot instructions

Follow [AGENTS.md](../AGENTS.md): project layout, commands, hard rules and the core principles
**KISS, SOLID, DRY, Boy Scout rule, Clean Code, Security by Design and Security by Default**.

- Keep changes small and focused; explain any trade-off you make.
- Before handing off, reviewing, committing, opening a PR or deploying a repository change, run the
  [quality checks](../DEVELOPING.md#quality-checks) from the repository root in the project virtual
  environment: `python -m ruff check .`, `python -m ruff format --check .`,
  `python -m ruff check --select S .`, `python -m bandit -c pyproject.toml -r src scripts` and `python -m pytest`.
  Fix findings in scope, report failures or checks you could not run, and do not claim a green
  gate or proceed with commit, PR creation or deployment while checks are failing or unverified.
  Do not disable checks or broaden suppressions to get a passing result.
- When reviewing untrusted code, do not run it locally. Use available CI results for the same
  revision as evidence and report which checks you did not run yourself.
- Never add secrets, real resource names, tenant or subscription IDs to code, docs or examples.
- Prefer the custom agents in `.github/agents/` for developer, reviewer and DevOps work.
