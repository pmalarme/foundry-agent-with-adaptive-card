# Contributing

Thanks for your interest in improving this sample. Contributions of all sizes are welcome: bug
reports, documentation fixes, tests and code.

> [!NOTE]
> This repository is a **sample**, not a supported product. Changes should keep it small, clear and
> easy to learn from.

## Ground rules

- Follow our [Code of Conduct](CODE_OF_CONDUCT.md), which adopts
  [Contributor Covenant 3.0](https://www.contributor-covenant.org/version/3/0/code_of_conduct/).
  Report conduct concerns privately using the channels listed there.
- Report security vulnerabilities privately as described in [SECURITY.md](SECURITY.md), never in a
  public issue or pull request.
- Apply the core principles in [AGENTS.md](AGENTS.md): KISS, SOLID, DRY, the Boy Scout rule, Clean
  Code, Security by Design and Security by Default.
- Never commit secrets, keys, connection strings, tenant or subscription IDs, IP addresses or real
  resource names. Use placeholders.

## Ways to contribute

- **Ask a question or suggest an idea:** see [SUPPORT.md](SUPPORT.md).
- **Report a bug:** use the [bug report template](.github/ISSUE_TEMPLATE/bug_report.yml) with the
  steps to reproduce, the expected and actual behavior, the host (Agents Playground, Teams,
  Microsoft 365 Copilot Chat) and package versions. Remove any identifiers from logs first.
- **Suggest a feature:** use the [feature request template](.github/ISSUE_TEMPLATE/feature_request.yml)
  to describe the problem or use case and the behavior you would like to see.
- **Fix something:** comment on the issue first for anything larger than a small fix, so we can agree
  on the approach before you invest time.

## Pull request workflow

1. Fork the repository and create a branch from `main` (for example `fix/rating-timeout`).
2. Set up your environment with [DEVELOPING.md](DEVELOPING.md).
3. Make a focused change:
   - add or update a test that fails without the change;
   - add Google-style docstrings to new public code;
   - update `NOTES.md`, [`docs/architecture.md`](docs/architecture.md) or
     [`docs/deploy-and-publish.md`](docs/deploy-and-publish.md) when APIs, behavior, architecture or
     deployment change. If an architecture or request-flow diagram needs updating, include a
     note in the pull request so a maintainer can update it.
4. Run the same checks as CI (see [DEVELOPING.md](DEVELOPING.md#quality-checks)):

   ```powershell
   .venv\Scripts\python -m ruff check .
   .venv\Scripts\python -m ruff format --check .
   .venv\Scripts\python -m ruff check --select S .
   .venv\Scripts\python -m bandit -c pyproject.toml -r src scripts
   .venv\Scripts\python -m pytest
   ```

5. Open a pull request with the [pull request template](.github/pull_request_template.md). Explain
   **what** changed and **why**, link the issue and list how you tested it. Keep unrelated changes
   out.
6. CI (lint, security, tests and PyDoc) and CodeQL must pass. A maintainer reviews the change;
   please respond to feedback in the same pull request.

Commit messages use the imperative mood (`Fix rating update timeout`) with an optional body that
explains the reason for the change.

## Dependencies

Versions are pinned. Dependabot proposes weekly updates for Python packages and GitHub Actions. If you
add a dependency, pin it, explain why it is needed, and prefer the standard library when it is enough.

## Using the repository agents

GitHub Copilot users can work with the custom agents in [`.github/agents/`](.github/agents/):
`developer` to implement, `reviewer` to review and `devops` to deploy. Their output is reviewed like
any other contribution.

## License

By contributing, you agree that your contributions are licensed under the [MIT License](LICENSE),
except changes to the [Code of Conduct](CODE_OF_CONDUCT.md), which remains under
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
