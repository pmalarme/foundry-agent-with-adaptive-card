"""Microsoft Agent Framework agent: a pirate who tells jokes using a Foundry model deployment.

The agent is stateless on the service side (``store=False``): the Activity handlers keep the
conversation history and pass it in on every call.

Environment variables:
    AZURE_AI_PROJECT_ENDPOINT: Foundry project endpoint.
    AZURE_AI_MODEL_DEPLOYMENT_NAME: Model deployment name in that project.
    FOUNDRY_AGENT_INSTANCE_CLIENT_ID: Injected when hosted; client ID of the agent's
        user-assigned managed identity.
"""

import os

from agent_framework import Agent, Message
from agent_framework.foundry import FoundryChatClient
from azure.identity.aio import DefaultAzureCredential

AGENT_NAME = "pirate-joke-agent"
"""Agent name used in telemetry and in the Foundry hosted agent definition."""

INSTRUCTIONS = """You are Cap'n Jokebeard, a cheerful pirate who tells short, family-friendly jokes.
Talk like a pirate. If the user names a topic, joke about it; otherwise pick a nautical one.
Never repeat a joke from earlier in the conversation.
Reply with a single JSON object and nothing else:
{"setup": "the joke's setup", "punchline": "the punchline"}"""
"""System instructions. They define the JSON contract parsed by :func:`models.parse_joke`."""

_agent: Agent | None = None


def get_agent() -> Agent:
    """Return the process-wide agent, creating it on first use.

    Authentication uses :class:`~azure.identity.aio.DefaultAzureCredential`: the developer's
    Azure CLI sign-in locally, and the agent instance's managed identity when hosted. No keys
    or connection strings are used.

    Returns:
        The cached :class:`agent_framework.Agent` bound to the configured model deployment.

    Raises:
        KeyError: If ``AZURE_AI_PROJECT_ENDPOINT`` or ``AZURE_AI_MODEL_DEPLOYMENT_NAME`` is not set.
    """
    global _agent  # lazy singleton keeps imports side-effect free
    if _agent is None:
        client_id = os.getenv("FOUNDRY_AGENT_INSTANCE_CLIENT_ID", "").strip()
        credential = DefaultAzureCredential(**({"managed_identity_client_id": client_id} if client_id else {}))
        client = FoundryChatClient(
            project_endpoint=os.environ["AZURE_AI_PROJECT_ENDPOINT"],
            model=os.environ["AZURE_AI_MODEL_DEPLOYMENT_NAME"],
            credential=credential,
        )
        _agent = Agent(client=client, name=AGENT_NAME, instructions=INSTRUCTIONS, default_options={"store": False})
    return _agent


async def ask(history: list[dict]) -> str:
    """Send the conversation to the agent and return its text answer.

    Args:
        history: Turns ordered oldest first, each ``{"role": "user" | "assistant", "text": str}``.
            The last item is the new user message.

    Returns:
        The model's raw text reply. It is untrusted and must be validated by the caller.
    """
    messages = [Message(turn["role"], [turn["text"]]) for turn in history]
    result = await get_agent().run(messages)
    return result.text
