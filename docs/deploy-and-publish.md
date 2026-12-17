# Deploy and publish

How to configure the pirate joke agent, deploy it as a Foundry hosted agent version without
Azure Bot Service, and publish it to Microsoft Teams and Microsoft 365 Copilot Chat. For local
setup and testing, see [DEVELOPING.md](../DEVELOPING.md). For how the code works, see
[Software architecture](architecture.md).

## Contents

[Configuration](#configuration) ·
[Deploy](#deploy-from-source-without-azure-bot-service) ·
[Publish](#direct-publish-to-teams-and-microsoft-copilot) ·
[Known limits](#known-limits)

## Configuration

Copy `.env.example` to `.env` for local runs. No secrets are needed: authentication uses
`DefaultAzureCredential` (your `az login` locally, the agent's managed identity when hosted).

| Variable | Purpose |
|---|---|
| `AZURE_AI_PROJECT_ENDPOINT` | `https://<resource>.services.ai.azure.com/api/projects/<project>` |
| `AZURE_AI_MODEL_DEPLOYMENT_NAME` | Name of the model deployment in your project |
| `AGENT_TIMEOUT_SECONDS` | Model call timeout |
| `LOG_PAYLOAD` | `true` records prompts, replies and rating comments in traces (debug only) |

For local model calls, use an identity with **Foundry User** on the project. The hosted agent runs
under a separate platform-assigned identity with project model inference access by default.

## Deploy from source without Azure Bot Service

**Deployment creates a hosted version. Publishing makes the agent available in Teams and Microsoft
Copilot.** Run these steps separately. Neither requires a separate Azure Bot Service resource.

> [!CAUTION]
> Do **not** use `azd deploy` or `azd up` for this agent; they can create an Azure Bot Service resource.

The `azure.ai.agents` extension
([1.2.0](https://github.com/Azure/azure-dev/blob/azd-ext-azure-ai-agents_1.2.0/cli/azd/extensions/azure.ai.agents/internal/project/service_target_agent.go)
and [1.3.1](https://github.com/Azure/azure-dev/blob/azd-ext-azure-ai-agents_1.3.1/cli/azd/extensions/azure.ai.agents/internal/project/service_target_agent.go))
can provision or reuse an Azure Bot during native Activity deployment, even without an
`agentEndpoint` block or a publish request. `azd ai agent run` is still useful for local testing.

Use [Foundry source deployment](https://learn.microsoft.com/azure/foundry/agents/how-to/deploy-hosted-agent-code?tabs=rest#deploy-using-the-rest-api)
instead. [`scripts/deploy.py`](../scripts/deploy.py) calls that REST API through the Python SDK
(`create_version_from_code`). You need an existing project and model deployment, **Foundry Project
Manager** on the project, and network access to its endpoint. For a private project, run from a
connected machine. From the repository root in PowerShell, using the virtual environment from
[DEVELOPING.md](../DEVELOPING.md#set-up). Install the deployment tools from
[`scripts/requirements.txt`](../scripts/requirements.txt):

```powershell
az login
uv pip install --python .venv -r scripts/requirements.txt
$env:FOUNDRY_PROJECT_ENDPOINT = "https://<resource>.services.ai.azure.com/api/projects/<project>"
$env:AZURE_AI_MODEL_DEPLOYMENT_NAME = "<model-deployment-name>"
.\.venv\Scripts\python.exe .\scripts\deploy.py
```

The script reads `azure.yaml`, packages only the six listed Python modules and `requirements.txt`
at the ZIP root, and uploads the ZIP with the hosted definition to `POST /agents/{name}/versions`.
Foundry installs dependencies using `remote_build` and runs `python main.py` on Python 3.13.
No Docker or registry is needed. The container keeps its native `activity` 2.0.0 handlers for
Adaptive Card clicks. The script does not configure channels, change network settings or publish.

Record the submitted version and wait for `Active:`. If polling times out, check that version in
Foundry before retrying. **Active** means the build is ready, not that the stable endpoint serves
that version.

> [!IMPORTANT]
> Before production, pin the tested version rather than **Always use latest**.

## Direct publish to Teams and Microsoft Copilot

With **Foundry User** access, test the joke card, rating and another-joke action before publishing.
Foundry handles channel registration, authorization and app package submission. You don't need
to create an Azure Bot or sideload a manifest.

### Public network access enabled: Foundry portal

1. In [Foundry](https://ai.azure.com/), open the project and `pirate-joke-agent`. Under **Details >
   Agent configuration > Active version > Edit**, select the specific tested version and save.
2. Select **Publish > Teams and Microsoft Copilot**. Enter the name, short and long descriptions,
   developer and **Publish version** (for example `1.0.0`). This is the Microsoft 365 app package
   version, not the hosted agent version.
3. Select **Next: Publish options > Direct publish**. Choose a scope below, then select **Publish**.
4. After installation, send a topic in Teams, reveal the punchline, rate the joke and request another.

| Scope | Authorization | Where to find it |
|---|---|---|
| **Just you** (`Shared`) | `BotServiceRbac` | **Your agents**, without admin approval |
| **People in your organization** (`Tenant`) | `BotServiceTenant` | **Built by your org** after a Microsoft 365 admin approves the [request](https://admin.cloud.microsoft/?#/agents/all/requested) |

See [Foundry direct publishing](https://learn.microsoft.com/azure/foundry/agents/how-to/publish-copilot#direct-publish).

### Restrict access to selected users

**Recommended for a restricted pilot:** Keep **Just you** (`Shared`) and `BotServiceRbac`. Share
the app link with the pilot group and assign **Foundry Agent Consumer** at **agent scope** to that
Microsoft Entra security group. The link doesn't grant invoke permission. Review inherited Azure
role assignments too: users who already have invoke permission can still call the endpoint.

**Both `BotServiceRbac` and `BotServiceTenant` can prompt users to sign in.** Deploying a separate
Azure Bot Service won't remove the prompt or change Foundry's access checks. These are endpoint
authorization schemes, not resources you need to create. The hosted agent calls the model with
its own managed identity; users don't need model access.

If you want to avoid **per-user Azure role assignments** rather than the sign-in itself, publish
with `Tenant` scope, obtain Microsoft 365 admin approval, and use `BotServiceTenant`. Have the admin
restrict app availability to **Specific users or groups** in Teams and Microsoft 365. That controls
who can use the app on those surfaces, but Foundry's endpoint rule is still tenant-wide, not a
group allowlist. Keep `BotServiceRbac` if Foundry itself must enforce the restriction.

See [Foundry endpoint authorization](https://learn.microsoft.com/azure/foundry/agents/concepts/agent-endpoint-authorization#bot-service-channel-authorization),
[grant selected users access](https://learn.microsoft.com/azure/foundry/agents/how-to/troubleshoot-publish-copilot-authorization#grant-selected-users-access-to-the-agent),
and [Teams app availability](https://learn.microsoft.com/microsoftteams/app-centric-management).

### Public network access disabled: Foundry REST API

> [!IMPORTANT]
> **Portal publishing is unsupported** for private projects, even from inside the private network.

From a machine that
can reach the private endpoint, follow the [REST publishing guide](https://learn.microsoft.com/azure/foundry/agents/how-to/publish-copilot-virtual-network):

1. Sign in and obtain a token for `https://ai.azure.com` (step 1). Keep it out of source control.
2. Review [the endpoint PATCH](../scripts/enable-m365-endpoint.http) before running it (step 2).
   It replaces the protocol and authorization settings. Keep `AzureRbac` and choose the Bot Service
   scheme matching the scope above. Publishing preserves an existing scheme.
3. Submit the Microsoft 365 publish request (step 3) with `publishScope` set to `Shared` or `Tenant`.
   The PATCH alone does not publish the agent.

`enable_m365_public_endpoint: true` makes **only the Activity route** publicly reachable from
Microsoft 365 and Azure Bot Service source ranges, with authentication still required. It does not
enable project-wide public access or add ingress to your VNet. If this scoped public route is
not permitted, stop before the PATCH and leave the agent unpublished.

## Known limits

- **Session idle timeout:** hosted-agent sessions end after inactivity (15 minutes by default).
- **Sessions are not memory:** a session is a runtime sandbox. History lives in `ConversationState`
  (FoundryStorage when hosted) and is separate from the Teams or Copilot transcript.
- **Data processing:** once the agent is published, Microsoft 365 and Teams process and store data
  related to the agent and its responses, under Microsoft 365 terms, compliance and data-residency
  commitments.
- Adaptive Card `Action.Execute` and message updates are host-dependent. If another client redraws
  the original rating buttons, clicking again restores the saved score without recording a second
  rating while the card ID is still retained in conversation state.
