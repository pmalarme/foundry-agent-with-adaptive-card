"""Hosted agent entry point: Activity protocol for Teams and Microsoft 365 Copilot Chat on port 8088.

Creates :class:`~azure.ai.agentserver.activity.ActivityAgentServerHost` and registers the routes:

* ``message`` activities (text and ``Action.Submit`` clicks) -> :func:`handlers.on_message`
* ``adaptiveCard/action`` invokes with verb ``rate`` -> :func:`handlers.on_execute_rating`
* unhandled errors -> a generic apology; details are logged, never sent to the user

The host picks storage automatically: FoundryStorage when hosted, MemoryStorage locally.
"""

import os

# Security by default: prompts and replies are recorded in traces only when LOG_PAYLOAD=true.
# The host reads this variable while configuring OpenTelemetry, so set it before creating the host.
os.environ.setdefault("OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT", os.getenv("LOG_PAYLOAD", "false"))

from azure.ai.agentserver.activity import ActivityAgentServerHost

import handlers
from cards import RATE_VERB

host = ActivityAgentServerHost()
app = host.agent_app


@app.activity("message")
async def on_message(context, state):
    """Route a message activity (text or ``Action.Submit`` click) to the handlers."""
    await handlers.on_message(context, state)


@app.adaptive_card.action_execute(RATE_VERB)
async def on_rating_execute(context, state, data):
    """Handle an ``Action.Execute`` rating and return the replacement card as the invoke response."""
    return await handlers.on_execute_rating(context, state, data)


@app.error
async def on_error(context, error):
    """Log an unhandled error and send a generic reply without internal details."""
    handlers.logger.exception("Unhandled error", exc_info=error)
    await context.send_activity("Shiver me timbers, something went wrong.")


if __name__ == "__main__":
    host.run()
