"""Phase 3: Groq LLM configuration."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class GroqSettings:
    """Groq API and model configuration."""

    api_key: str
    model: str
    temperature: float
    max_tokens: int

    @classmethod
    def from_env(cls) -> "GroqSettings":
        """Build settings from environment variables."""
        return cls(
            api_key=os.getenv("GROQ_API_KEY", ""),
            model=os.getenv("GROQ_MODEL", "llama-3.1-8b-instant"),
            temperature=float(os.getenv("GROQ_TEMPERATURE", "0.3")),
            max_tokens=int(os.getenv("GROQ_MAX_TOKENS", "1024")),
        )


groq_settings = GroqSettings.from_env()
