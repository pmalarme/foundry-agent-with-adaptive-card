---
name: deploy-hosted-agent
description: Deploy the pirate joke agent from source as a new Foundry hosted agent version with scripts/deploy.py, without azd deploy or Azure Bot Service, and verify it. Use when asked to deploy, redeploy or roll out a version.
metadata:
  owner: devops
---

# Deploy the hosted agent

## Preconditions

- The user explicitly approved this deployment, its target and version in the conversation.
- Every [quality check](../../../DEVELOPING.md#quality-checks) passes on the code being deployed
  (CI green).
- The user is signed in with `az login` and has **Foundry Project Manager** on the project.
  Never sign in for them.
- The machine can reach the project endpoint (inside the private network when public access is off).

## Steps

1. Set the project endpoint and model deployment in the shell only. Never write them to a tracked file.

   ```powershell
   $env:FOUNDRY_PROJECT_ENDPOINT = "https://<resource>.services.ai.azure.com/api/projects/<project>"
   $env:AZURE_AI_MODEL_DEPLOYMENT_NAME = "<model-deployment-name>"
   ```

2. From the repository root, install the pinned [deployment tools](../../../scripts/requirements.txt)
   into the virtual environment from [DEVELOPING.md](../../../DEVELOPING.md#set-up):

   ```powershell
   uv pip install --python .venv -r scripts/requirements.txt
   ```

3. Deploy:

   ```powershell
   .\.venv\Scripts\python.exe .\scripts\deploy.py
   ```

   The script reads `azure.yaml`, packages the listed modules with `requirements.txt`, uploads
   the ZIP and polls until the version is active.
4. Record the version number. If polling times out, check the version in Foundry before retrying;
   do not submit duplicates.
5. Verify: test the card, reveal, rating and **Another joke** in the Foundry playground or the
   Microsoft 365 Agents Playground, then check `joke_rating` spans in Application Insights.

## Never

- Run `azd deploy` or `azd up` (they can provision an Azure Bot Service).
- Change network settings, authorization schemes or version routing without the user's approval.
- Print tokens or paste resource IDs into chat, commits or docs.

Publishing is a separate step: see [`publish-to-m365`](../publish-to-m365/SKILL.md).
