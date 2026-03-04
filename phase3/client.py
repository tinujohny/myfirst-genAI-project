"""Phase 3: Groq API client wrapper."""

from __future__ import annotations

from typing import List, Optional

from phase3.config import groq_settings


def _get_client():
    """Lazy import to avoid requiring groq when not used."""
    from groq import Groq

    if not groq_settings.api_key:
        raise ValueError(
            "GROQ_API_KEY is not set. Set it in .env or environment."
        )
    return Groq(api_key=groq_settings.api_key)


def chat_completion(
    messages: List[dict],
    model: Optional[str] = None,
    temperature: Optional[float] = None,
    max_tokens: Optional[int] = None,
) -> str:
    """
    Call Groq chat completions API and return the assistant message content.
    """
    client = _get_client()
    resp = client.chat.completions.create(
        messages=messages,
        model=model or groq_settings.model,
        temperature=temperature if temperature is not None else groq_settings.temperature,
        max_tokens=max_tokens or groq_settings.max_tokens,
    )
    choice = resp.choices[0] if resp.choices else None
    if not choice or not choice.message:
        return ""
    return choice.message.content or ""
