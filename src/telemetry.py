"""OpenTelemetry instrumentation for joke ratings.

No exporter is configured here. The agentserver host sets up OpenTelemetry and exports to
Application Insights using ``APPLICATIONINSIGHTS_CONNECTION_STRING``, which Foundry injects into
hosted containers.

Privacy by default: user-supplied comments are recorded only when ``LOG_PAYLOAD=true``.
"""

import logging
import os

from opentelemetry import trace

tracer = trace.get_tracer("pirate-joke-agent")
logger = logging.getLogger("pirate-joke-agent")


def log_payload() -> bool:
    """Report whether user-supplied text may be recorded in telemetry.

    Returns:
        ``True`` only when the ``LOG_PAYLOAD`` environment variable is ``"true"``
        (case-insensitive). Defaults to ``False``.
    """
    return os.getenv("LOG_PAYLOAD", "false").lower() == "true"


def record_rating(agent_name: str, conversation_id: str, rating: int, comment: str | None) -> None:
    """Record a ``joke_rating`` span and a matching log entry.

    Args:
        agent_name: Name of the agent that told the joke.
        conversation_id: Channel conversation identifier, used to correlate ratings.
        rating: Accepted score from 1 to 5.
        comment: Optional free-text comment. Added to the span only when :func:`log_payload`
            is ``True``; never written to the log line.
    """
    with tracer.start_as_current_span("joke_rating") as span:
        span.set_attribute("gen_ai.agent.name", agent_name)
        span.set_attribute("gen_ai.conversation.id", conversation_id)
        span.set_attribute("joke.rating", rating)
        if comment and log_payload():
            span.set_attribute("joke.comment", comment)
    logger.info("joke rated agent=%s conversation=%s rating=%s", agent_name, conversation_id, rating)
