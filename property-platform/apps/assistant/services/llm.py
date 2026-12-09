"""Thin wrapper around the Claude API. Returns None whenever AI is unavailable so callers fall back."""

import logging
from pathlib import Path

from django.conf import settings

logger = logging.getLogger(__name__)
PROMPT_DIR = Path(__file__).resolve().parent.parent / "prompts"


def load_prompt(name):
    return (PROMPT_DIR / name).read_text(encoding="utf-8")


def ask_claude(system, user_text, max_tokens=400):
    if not settings.ANTHROPIC_API_KEY:
        return None
    try:
        import anthropic

        client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY, timeout=15.0)
        message = client.messages.create(
            model=settings.ANTHROPIC_MODEL,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": user_text}],
        )
        return "".join(block.text for block in message.content if getattr(block, "type", "") == "text")
    except Exception:  # network, auth, quota... never break the page because AI failed
        logger.exception("Claude API call failed; using fallback")
        return None
