"""Pydantic schema for the joke the model must return, and safe parsing of model output.

The model is instructed to answer with a JSON object. Its output is untrusted: it is validated
against :class:`Joke` and never used directly as Adaptive Card JSON.
"""

from pydantic import BaseModel, ValidationError


class Joke(BaseModel):
    """A two-part joke returned by the model.

    Attributes:
        setup: The question or lead-in shown first on the card.
        punchline: The answer, hidden on the card until revealed or rated.
    """

    setup: str
    punchline: str


def parse_joke(raw: str) -> Joke | None:
    """Parse and validate the model's reply as a :class:`Joke`.

    Models often wrap JSON in a Markdown code fence, so a leading fence is stripped first.

    Args:
        raw: The model's raw text reply. ``None`` or an empty string is accepted.

    Returns:
        The validated joke, or ``None`` when the reply is not valid JSON for the schema.
        Callers must then fall back to a plain text card.
    """
    text = (raw or "").strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[-1].rsplit("```", 1)[0]
    try:
        return Joke.model_validate_json(text)
    except ValidationError:
        return None
