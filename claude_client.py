"""
Thin wrapper around the Anthropic Messages API so the rest of the
codebase never talks to the SDK directly (easy to swap providers).
"""
from anthropic import Anthropic

from app.config import settings

_client = Anthropic(api_key=settings.ANTHROPIC_API_KEY) if settings.ANTHROPIC_API_KEY else None


def complete(system: str, user_prompt: str, max_tokens: int = 800, temperature: float = 0.2) -> str:
    """
    Single-turn completion helper. Raises RuntimeError if no API key is configured,
    so callers can fall back gracefully (e.g. in local/dev/demo mode).
    """
    if _client is None:
        raise RuntimeError(
            "ANTHROPIC_API_KEY is not configured. Set it in your .env to enable the AI features."
        )
    response = _client.messages.create(
        model=settings.CLAUDE_MODEL,
        max_tokens=max_tokens,
        temperature=temperature,
        system=system,
        messages=[{"role": "user", "content": user_prompt}],
    )
    parts = [block.text for block in response.content if block.type == "text"]
    return "\n".join(parts).strip()
