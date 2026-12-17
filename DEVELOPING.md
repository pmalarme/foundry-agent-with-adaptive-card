# Developing

How to set up, run, test, document and change this sample. Read [AGENTS.md](AGENTS.md) for the
project layout and core principles, and [CONTRIBUTING.md](CONTRIBUTING.md) for the pull request flow.

## Prerequisites

| Tool | Why |
|---|---|
| Python 3.12 | Local development (the Foundry hosted runtime uses Python 3.13; CI tests both) |
| [uv](https://docs.astral.sh/uv/) or `pip` | Virtual environment and dependencies |
| Azure CLI | `az login` for local model calls and deployment |
| [Microsoft 365 Agents Playground](https://learn.microsoft.com/microsoft-365/agents-sdk/test-with-toolkit-project) | Local Activity testing |

## Set up

```powershell
uv venv --python 3.12 .venv
uv pip install --python .venv -r src/requirements.txt -r requirements-dev.txt
Copy-Item .env.example .env   # then fill in placeholders; .env is git-ignored
```

Without uv: `py -3.12 -m venv .venv` and `.venv\Scripts\python -m pip install -r src/requirements.txt -r requirements-dev.txt`.

## Quality checks

CI runs the same checks on pushes to `main` and on pull requests ([`ci.yml`](.github/workflows/ci.yml)).

```powershell
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
.venv\Scripts\python -m ruff check --select S .
.venv\Scripts\python -m bandit -c pyproject.toml -r src scripts
.venv\Scripts\python -m pytest
```

Ruff's security rules (`S`) already run in full lint. CI repeats them in a dedicated step so
security results are visible even when lint or formatting fails. Standalone Bandit scans runtime
and deployment code in `src/` and `scripts/`. Ruff configuration lives in
[`pyproject.toml`](pyproject.toml); tests are exempt from docstring rules and the assertion check.
Tests stub the model and do not call Azure.

[CodeQL](.github/workflows/codeql.yml) scans Python and the workflows on pushes, pull requests and
weekly. [Dependabot](.github/dependabot.yml) proposes weekly updates for runtime, development and
deployment dependencies, plus the workflow actions pinned to full commit SHAs. The root `dev-tools`
group lists the dependencies in `requirements-dev.txt` explicitly; update that list when they change
so runtime dependencies are not grouped with them.

## API documentation (PyDoc)

Every module, public class and function has a Google-style docstring. Browse them with the standard
library `pydoc`:

```powershell
$env:PYTHONPATH = "$PWD\src"
.venv\Scripts\python -m pydoc handlers                # in the terminal
.venv\Scripts\python -m pydoc -b                      # local browser server
New-Item -ItemType Directory -Force docs\api | Out-Null
Push-Location docs\api
..\..\.venv\Scripts\python -m pydoc -w agent cards handlers models telemetry main
Pop-Location
```

`docs/api/` is git-ignored. CI builds the same HTML and publishes it as the `pydoc-html` artifact.

## Run locally

Set `AZURE_AI_PROJECT_ENDPOINT` and `AZURE_AI_MODEL_DEPLOYMENT_NAME` in `.env` (see
[Configuration](docs/deploy-and-publish.md#configuration)), sign in with `az login` (an identity
with **Foundry User** on the project), then either:

```powershell
azd ai agent run                                 # omit --no-client so Agents Playground opens
```

or:

```powershell
cd src; ..\.venv\Scripts\python main.py          # then point Agents Playground at
                                                 # http://localhost:8088/activity/messages
```

> [!NOTE]
> `azd ai agent run` is fine for local testing, but never use `azd deploy` or `azd up` for this
> agent. See [Deploy](docs/deploy-and-publish.md#deploy-from-source-without-azure-bot-service).

For a private project, run from a machine that can reach the project's private endpoint. Locally
the host uses `MemoryStorage` and anonymous outbound auth, which works only with local test
channels such as the Playground.

## Making a change

1. Find the owning module: `cards.py` (card JSON, pure), `handlers.py` (routing, history, ratings),
   `agent.py` (model call), `models.py` (schema), `telemetry.py` (spans), `main.py` (host wiring).
2. Before using a new SDK API, read its source in `.venv\Lib\site-packages\` and record it in
   [NOTES.md](NOTES.md).
3. Write a failing test in `tests/test_app.py`. Inject a fake `ask` instead of calling the model.
4. Implement, add docstrings, run the quality checks.
5. Update [`docs/architecture.md`](docs/architecture.md) when behavior, modules, state or request
   flows change, and [`docs/deploy-and-publish.md`](docs/deploy-and-publish.md) when configuration
   or deployment changes.

## Deploy and publish

Deployment and publishing are covered in [Deploy and publish](docs/deploy-and-publish.md) and in the skills linked by the [`devops` agent](.github/agents/devops.agent.md).
