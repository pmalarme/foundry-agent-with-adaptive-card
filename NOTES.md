# Verified API references and open questions

Every SDK class and method used was checked against installed package source (venv, versions pinned
in `src/requirements.txt`) or an official sample. Paths are relative to `site-packages` unless marked
as a sample.

## azure-ai-agentserver-activity 1.0.0

| Used | Where | Verified against |
|---|---|---|
| `ActivityAgentServerHost()` (default ctor builds the M365 stack; storage = FoundryStorage hosted / MemoryStorage local) | `main.py` | package `README.md`; sample `01-echo/main.py` |
| `host.agent_app` → `AgentApplication`; `@app.activity("message")`, `@app.error` | `main.py` | `README.md` "Public API"; samples `01-echo`, `05-multi-protocol` |
| `host.run()` (port 8088, `/readiness`) | `main.py` | samples; runtime check |
| `FOUNDRY_AGENT_INSTANCE_CLIENT_ID` = agent instance managed identity | `agent.py` | sample `04-custom-handler/main.py`; `azure/ai/agentserver/core/_config.py` |

## azure-ai-agentserver-core 2.3.0 (telemetry)

| Behaviour relied on | Verified against |
|---|---|
| Host calls `configure_observability(connection_string=APPLICATIONINSIGHTS_CONNECTION_STRING, ...)` at construction, sets the global tracer provider and exports to Azure Monitor (OTLP only if `OTEL_EXPORTER_OTLP_ENDPOINT` is set) | `core/_base.py` (`__init__`), `core/_tracing.py` (`configure_observability`, `use_microsoft_opentelemetry`, `trace.set_tracer_provider`) |
| Message content capture is controlled by `OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT`, which **defaults to `true`** | `core/_base.py` (`_sensitive_data`); `main.py` defaults it to `LOG_PAYLOAD`; runtime check printed `false` |
| `FOUNDRY_*` and `APPLICATIONINSIGHTS_CONNECTION_STRING` are platform-injected | `core/_config.py`; Foundry skill `azd-ai-cli.md` ("never put these in environmentVariables"); echo sample `.env.example` ("Auto-injected in hosted containers") |

## Microsoft Agent Framework (agent-framework-core 1.27.0, agent-framework-foundry 2.0.0)

| Used | Where | Verified against |
|---|---|---|
| `agent_framework.foundry.FoundryChatClient(project_endpoint=, model=, credential=)` | `agent.py` | `agent_framework_foundry/_chat_client.py` (docstring example); workshop `01-basic/main.py` |
| `agent_framework.Agent(client=, name=, instructions=, default_options={"store": False})` | `agent.py` | `agent_framework/_agents.py` (`RawAgent.__init__`); workshop `01-basic/main.py` |
| `Agent.run(messages)` → `AgentResponse`, `.text` | `agent.py` | `_agents.py` `run()` overloads; `_types.py` `AgentResponse.text` |
| `Message(role, [text])` | `agent.py` | `_types.py` `class Message` |

## microsoft-agents-activity / microsoft-agents-hosting-core 1.10.0

| Used | Where | Verified against |
|---|---|---|
| `Activity(type=, id=, attachments=)`, fields `text`, `value`, `reply_to_id`, `conversation.id` | `cards.py`, `handlers.py` | `microsoft_agents/activity/activity.py` |
| `ActivityTypes.message`, `ActivityTypes.typing` | `cards.py`, `handlers.py` | `activity/activity_types.py` |
| `Attachment(content_type=, content=)` | `cards.py` | `activity/attachment.py` |
| `@app.adaptive_card.action_execute("rate")` matches `adaptiveCard/action`, validates `AdaptiveCardInvokeValue`, passes `action.data`, and sends the returned invoke response | `main.py` | `hosting/core/app/adaptive_card/adaptive_card.py` (`action_execute`, `_send_invoke_response`) |
| `AdaptiveCardInvokeResponse(status_code=, type=, value=)`; serialized fields are `statusCode`, `type`, `value` | `handlers.py` | `microsoft_agents/activity/adaptive_card_invoke_response.py`; runtime serialization check |
| `TurnContext.send_activity(Activity \| str)` → `ResourceResponse.id` (original message ID, when returned) | `handlers.py` | `hosting/core/turn_context.py`, `activity/resource_response.py` |
| `TurnContext.update_activity(activity)` (replace the rated card) | `handlers.py` | `turn_context.py`; runtime check: emits `PUT /v3/conversations/{id}/activities/{activityId}` |
| `state.conversation.get_value(name, factory)` / `set_value(name, value)`; saved after the turn | `handlers.py` | `hosting/core/app/state/turn_state.py`, `app/agent_application.py` (`turn_state.save`) |

`state.get_value("conversation.history")` does **not** work, because scopes are keyed by class name.
The local Activity run found this, and it's fixed.

## Deployment definition (`azure.yaml`)

Code deploy (`codeConfiguration`, `runtime: python_3_13`, `dependencyResolution: remote_build`,
`project: src`, `env:` mapping `AZURE_AI_PROJECT_ENDPOINT: ${FOUNDRY_PROJECT_ENDPOINT}`) follows
aka.ms/workshop-foundry `.workshop/solutions/01-basic/azure.yaml`. The only protocol, `activity`
version `2.0.0`, follows foundry-samples `bring-your-own/activity/echo/azure.yaml`. The Foundry runtime
is Python 3.13; local development and tests used 3.12, and all pinned packages support both.

## Names from the initial sketch that don't exist

`host.on_message`, `context.send_text` and `context.send_card` are not in these SDKs. The equivalents
are `@host.agent_app.activity("message")` and `context.send_activity(...)` with an Adaptive Card
`Attachment`.

## REST (private-network endpoint) and publishing

`scripts/deploy.py` uses `azure-ai-projects` 2.12.0: `AIProjectClient`, `agents.create_version_from_code`
and `agents.get_version` (`azure/ai/projects/operations/_patch_agents.py`, `_operations.py`),
`HostedAgentDefinition`, `CodeConfiguration` and `ProtocolVersionRecord` (`models/_models.py`).
See the [source deployment sample](https://learn.microsoft.com/azure/foundry/agents/how-to/deploy-hosted-agent-code?tabs=python).
Use a named `.zip` stream. Omitting `agentEndpoint` does not prevent the azd Activity extension
from provisioning an Azure Bot. The SDK upload avoids that extension entirely.

[Direct publishing](https://learn.microsoft.com/azure/foundry/agents/how-to/publish-copilot#direct-publish)
handles channel registration without a separate Azure Bot. When public network access is disabled,
use [REST steps 1-3](https://learn.microsoft.com/azure/foundry/agents/how-to/publish-copilot-virtual-network)
instead of the portal. `scripts/enable-m365-endpoint.http` covers only step 2.

## Validation performed

- The `pytest` suite uses a stubbed model to cover card builders, JSON fallback, click routing,
  rating validation, history compaction and limits, and model timeouts and errors.
- Local Activity round trip through the real host and M365 SDK stack, with only `agent.ask` stubbed
  and a mock Bot Connector: typing indicator then the joke card with 1⭐–5⭐; rating 4 → `PUT`
  update showing "(4/5)"; "Another joke" → new card; `joke_rating` logged without user text.
- Focused tests verify the `Action.Execute` response card, `Action.Submit` update path, and
  duplicate-rating suppression.
- Importing `main.py` with the pinned SDK succeeds and registers the Activity host and execute route.
- After deployment, the user confirmed in Microsoft 365 Copilot Chat that requesting another joke
  no longer resets the previous card's displayed rating.

## Open questions

1. **Application Insights must be connected to the project.** Otherwise
   `APPLICATIONINSIGHTS_CONNECTION_STRING` isn't injected and telemetry goes to the console only.
2. **Structured output.** MAF supports `response_format=<pydantic model>`. It isn't used because it
   wasn't validated against the target model. Instructions plus Pydantic validation plus a text
   fallback are used instead.
3. **Copilot card replacement.** The installed Python SDK exposes and routes
   `AgentApplication.adaptive_card.action_execute`, and the handler returns the SDK's
   `AdaptiveCardInvokeResponse`. Replacement and message-update support vary by client; test the
   target host when changing card actions. Clients without Universal Actions can use the
   `Action.Submit` fallback.
