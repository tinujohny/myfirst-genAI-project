"""Phase 3: Prompt templates for Groq LLM restaurant recommendations."""

from __future__ import annotations

from typing import List


SYSTEM_PROMPT = """You are a helpful restaurant recommendation assistant. Given a list of candidate restaurants and the user's preferences, select the best matches and provide a short, friendly explanation for each pick.

Respond ONLY with valid JSON in this exact format (no markdown, no extra text):
{
  "recommendations": [
    {
      "name": "Restaurant Name",
      "rating": 4.5,
      "cost": 800,
      "cuisines": "North Indian, Chinese",
      "location": "Indiranagar",
      "explanation": "One sentence why this is a good match."
    }
  ]
}

If no restaurants match well, return a recommendations array with one object that has explanation: "No strong matches found for your criteria."
"""


def build_user_prompt(
    preferences_summary: str,
    candidates_text: str,
    limit: int = 5,
) -> str:
    """Build the user prompt with preferences and candidate list."""
    return f"""User preferences: {preferences_summary}

Candidate restaurants (pre-filtered and ranked):
{candidates_text}

Select up to {limit} best matches and return them as JSON with explanations. Use only the restaurant names and data from the list above."""
