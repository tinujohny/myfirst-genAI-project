"""Phase 3: LLM-enhanced recommendation orchestration with Groq."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import pandas as pd

from phase2.recommender import Preference, RecommendationEngine
from phase3.client import chat_completion
from phase3.prompts import SYSTEM_PROMPT, build_user_prompt


@dataclass
class LLMRecommendation:
    """Single recommendation with LLM explanation."""

    name: str
    rating: Optional[float]
    cost: Optional[int]
    cuisines: Optional[str]
    location: Optional[str]
    explanation: str


def _preferences_summary(pref: Preference) -> str:
    """Build a short summary of user preferences for the prompt."""
    parts = []
    if pref.location:
        parts.append(f"place: {pref.location}")
    if pref.min_rating is not None:
        parts.append(f"min rating: {pref.min_rating}")
    if pref.cuisines:
        parts.append(f"cuisines: {', '.join(pref.cuisines)}")
    if pref.min_cost_for_two is not None or pref.max_cost_for_two is not None:
        lo = pref.min_cost_for_two or 0
        hi = pref.max_cost_for_two or "any"
        parts.append(f"cost for two: ₹{lo}-{hi}")
    return "; ".join(parts) if parts else "no specific preferences"


def _candidates_to_text(df: pd.DataFrame, max_rows: int = 15) -> str:
    """Format candidate restaurants as text for the LLM prompt."""
    if df.empty:
        return "(no candidates)"
    subset = df.head(max_rows)
    lines = []
    for _, row in subset.iterrows():
        name = row.get("name", "?")
        rating = row.get("rating", row.get("rate", "?"))
        cost = row.get("approx_cost_for_two", row.get("approx_cost(for two people)", "?"))
        cuisines = row.get("cuisines", "?")
        location = row.get("location", "?")
        lines.append(f"- {name} | rating: {rating} | cost: ₹{cost} | cuisines: {cuisines} | location: {location}")
    return "\n".join(lines)


def _parse_llm_response(text: str) -> List[Dict[str, Any]]:
    """Parse LLM JSON response into a list of recommendation dicts."""
    if not text or not text.strip():
        return []
    # Try to extract JSON from markdown code blocks if present
    stripped = text.strip()
    match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", stripped)
    if match:
        stripped = match.group(1).strip()
    try:
        data = json.loads(stripped)
        recs = data.get("recommendations", [])
        return recs if isinstance(recs, list) else []
    except json.JSONDecodeError:
        return []


def _to_llm_recommendations(parsed: List[Dict[str, Any]]) -> List[LLMRecommendation]:
    """Convert parsed JSON to LLMRecommendation objects."""
    result = []
    for r in parsed:
        result.append(
            LLMRecommendation(
                name=str(r.get("name", "")),
                rating=float(r["rating"]) if r.get("rating") is not None else None,
                cost=int(r["cost"]) if r.get("cost") is not None else None,
                cuisines=str(r["cuisines"]) if r.get("cuisines") else None,
                location=str(r["location"]) if r.get("location") else None,
                explanation=str(r.get("explanation", "")),
            )
        )
    return result


class LLMRecommendationEngine:
    """
    Orchestrates Phase 2 filtering/ranking and Groq LLM to produce
    recommendations with explanations. Falls back to raw Phase 2 results
    if the LLM call fails.
    """

    def __init__(
        self,
        engine: Optional[RecommendationEngine] = None,
        max_candidates_for_llm: int = 15,
        limit: int = 5,
    ) -> None:
        self._engine = engine or RecommendationEngine()
        self._max_candidates_for_llm = max_candidates_for_llm
        self._limit = limit

    def recommend(
        self,
        pref: Preference,
        limit: Optional[int] = None,
        use_llm: bool = True,
    ) -> tuple[List[LLMRecommendation], pd.DataFrame]:
        """
        Get recommendations. When use_llm=True and Groq is configured,
        returns LLM-enhanced results with explanations. Otherwise returns
        raw Phase 2 results.

        Returns:
            (llm_recommendations, raw_dataframe)
            - llm_recommendations: list of LLMRecommendation (may be empty if fallback)
            - raw_dataframe: always populated with Phase 2 ranked results
        """
        effective_limit = limit or self._limit
        df = self._engine.recommend(pref, limit=self._max_candidates_for_llm)
        raw_result = self._engine.recommend(pref, limit=effective_limit)

        if not use_llm or df.empty:
            return [], raw_result

        prefs_summary = _preferences_summary(pref)
        candidates_text = _candidates_to_text(df)
        user_prompt = build_user_prompt(prefs_summary, candidates_text, limit=effective_limit)

        try:
            content = chat_completion(
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
            )
            parsed = _parse_llm_response(content)
            llm_recs = _to_llm_recommendations(parsed)
            if llm_recs:
                return llm_recs[:effective_limit], raw_result
        except (ValueError, Exception):
            pass  # Fallback to raw

        return [], raw_result
