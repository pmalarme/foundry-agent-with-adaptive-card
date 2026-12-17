"""Deploy the agent as a new Foundry hosted agent version from source, without Azure Bot Service.

Reads the ``pirate-joke-agent`` service from ``azure.yaml``, zips the listed source files, uploads
them with :meth:`AIProjectClient.agents.create_version_from_code`, and polls until the version is
active. It does not publish, change network settings or create channel resources.

Environment variables:
    FOUNDRY_PROJECT_ENDPOINT: Target Foundry project endpoint.
    AZURE_AI_MODEL_DEPLOYMENT_NAME: Model deployment the agent will call.

Usage:
    python scripts/deploy.py
"""

import os
import time
from pathlib import Path
from string import Template
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

import yaml
from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import CodeConfiguration, HostedAgentDefinition, ProtocolVersionRecord
from azure.identity import DefaultAzureCredential

ROOT = Path(__file__).resolve().parents[1]
"""Repository root."""
FILES = ("agent.py", "cards.py", "handlers.py", "main.py", "models.py", "telemetry.py", "requirements.txt")
"""Allow-list of files packaged from ``src/``. Nothing else (such as ``.env``) is uploaded."""
POLL_ATTEMPTS = 60
"""Number of status checks before giving up."""
POLL_SECONDS = 10
"""Delay between status checks."""


def build_definition(service: dict) -> HostedAgentDefinition:
    """Build the hosted agent definition from an ``azure.yaml`` service block.

    ``${VAR}`` placeholders in ``env`` are substituted from the current environment.

    Args:
        service: The ``services.pirate-joke-agent`` mapping from ``azure.yaml``.

    Returns:
        The definition to submit with the source package.

    Raises:
        KeyError: If a referenced environment variable is not set.
    """
    config = service["codeConfiguration"]
    return HostedAgentDefinition(
        **service["container"]["resources"],
        code_configuration=CodeConfiguration(
            runtime=config["runtime"],
            entry_point=["python", config["entryPoint"]],
            dependency_resolution=config["dependencyResolution"],
        ),
        environment_variables={key: Template(value).substitute(os.environ) for key, value in service["env"].items()},
        protocol_versions=[ProtocolVersionRecord(**record) for record in service["protocols"]],
    )


def package_source(source_dir: Path, archive: Path) -> None:
    """Write the allow-listed files from ``source_dir`` to a ZIP at ``archive`` (flat layout)."""
    with ZipFile(archive, "w", ZIP_DEFLATED) as package:
        for filename in FILES:
            package.write(source_dir / filename, filename)


def wait_until_active(client: AIProjectClient, name: str, version: str) -> None:
    """Poll a hosted agent version until it is active.

    Args:
        client: Authenticated project client.
        name: Agent name.
        version: Version returned by the upload.

    Raises:
        RuntimeError: If the build fails.
        TimeoutError: If the version is not active after ``POLL_ATTEMPTS`` checks.
    """
    details = {"status": "unknown"}
    for _ in range(POLL_ATTEMPTS):
        details = client.agents.get_version(name, version)
        if details["status"] == "active":
            print(f"Active: {details['definition']['protocol_versions']}")
            return
        if details["status"] == "failed":
            raise RuntimeError(f"Build failed: {details.get('error') or details.get('status_details')}")
        time.sleep(POLL_SECONDS)
    raise TimeoutError(f"Check version {version} before resubmitting. Last status: {details['status']}")


def main() -> None:
    """Upload a new hosted agent version and wait for it to become active."""
    service = yaml.safe_load((ROOT / "azure.yaml").read_text(encoding="utf-8"))["services"]["pirate-joke-agent"]
    name = service["name"]
    definition = build_definition(service)
    with (
        DefaultAzureCredential() as credential,
        AIProjectClient(os.environ["FOUNDRY_PROJECT_ENDPOINT"], credential, allow_preview=True) as client,
        TemporaryDirectory() as folder,
    ):
        archive = Path(folder) / "agent.zip"
        package_source(ROOT / service["project"], archive)
        with archive.open("rb") as code:
            version = client.agents.create_version_from_code(
                agent_name=name, definition=definition, description=service["description"], code=code, retry_total=0
            ).version
        print(f"Submitted {name} version {version}", flush=True)
        wait_until_active(client, name, version)


if __name__ == "__main__":
    main()
