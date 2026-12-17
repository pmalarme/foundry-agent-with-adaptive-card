---
name: publish-to-m365
description: Publish the hosted agent to Microsoft Teams and Microsoft 365 Copilot Chat, choose the scope and authorization scheme, pin the tested version, and handle private-network projects with the REST API. Use when asked to publish, share or roll out to users.
metadata:
  owner: devops
---

# Publish to Teams and Microsoft 365 Copilot

Publishing exposes the agent to users. Confirm the scope, version and authorization scheme with
the user before each step.

## 1. Pin the tested version

Before production, set the endpoint to the specific tested version instead of **Always use latest**.

## 2. Choose scope and authorization

| Scope | `publishScope` | Bot Service scheme | Notes |
|---|---|---|---|
| Just you or a pilot | `Shared` | `BotServiceRbac` | Grant **Foundry Agent Consumer** at agent scope to a pilot group |
| Organization | `Tenant` | `BotServiceTenant` | Needs Microsoft 365 admin approval in the admin center |

Keep `AzureRbac` alongside the Bot Service scheme.

## 3. Publish

- **Public network access enabled:** Foundry portal, **Publish > Teams and Microsoft Copilot >
  Direct publish**.
- **Public network access disabled:** the portal is unsupported. From a machine inside the private
  network, follow the REST guide linked in `docs/deploy-and-publish.md` and review
  [`scripts/enable-m365-endpoint.http`](../../../scripts/enable-m365-endpoint.http):
  1. PATCH the agent endpoint with `enable_m365_public_endpoint: true`, the protocols and the
     authorization schemes. This opens only the Activity route to Microsoft 365 sources, with
     authentication still required.
  2. Submit the Microsoft 365 publish request with the chosen `publishScope`.

Never create an Azure Bot Service resource; Foundry registers the channel.

## 4. Verify and hand over

- In Teams and Copilot Chat: send a topic, reveal, rate, request another joke, and confirm the
  previous card stays rated.
- For `Tenant` scope, tell the user that an admin must approve the request in the Microsoft 365 admin center.
- Remind the user of the known limits in `docs/deploy-and-publish.md` (session idle timeout, data processed by
  Microsoft 365 once published).
