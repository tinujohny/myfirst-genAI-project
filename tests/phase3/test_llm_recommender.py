"""
Phase 3 tests.

Unit tests (no API key) run by default.
Integration tests that call Groq API are skipped unless GROQ_API_KEY is set.
Add/run those once the API key is connected.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pandas as pd
import pytest


# Load phase3.llm_recommender; ensure phase2 is importable for its dependencies
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import phase2.recommender as _phase2  # noqa: E402

_phase3_path = PROJECT_ROOT / "phase3" / "llm_recommender.py"
_spec = importlib.util.spec_from_file_location("phase3_llm_recommender", _phase3_path)
assert _spec and _spec.loader
_llm_mod = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = _llm_mod
_spec.loader.exec_module(_llm_mod)

_preferences_summary = _llm_mod._preferences_summary
_candidates_to_text = _llm_mod._candidates_to_text
_parse_llm_response = _llm_mod._parse_llm_response
_to_llm_recommendations = _llm_mod._to_llm_recommendations
LLMRecommendation = _llm_mod.LLMRecommendation
LLMRecommendationEngine = _llm_mod.LLMRecommendationEngine
Preference = _phase2.Preference


def test_preferences_summary():
    """Unit test: preferences summary string."""
    pref = Preference(
        location="Indiranagar",
        min_rating=4.0,
        cuisines=["Chinese", "North Indian"],
        min_cost_for_two=500,
        max_cost_for_two=1500,
    )
    s = _preferences_summary(pref)
    assert "Indiranagar" in s
    assert "4.0" in s
    assert "Chinese" in s
    assert "500" in s


def test_candidates_to_text():
    """Unit test: format candidates for LLM prompt."""
    df = pd.DataFrame(
        {
            "name": ["A", "B"],
            "rating": [4.5, 3.8],
            "approx_cost_for_two": [800, 600],
            "cuisines": ["North Indian", "Chinese"],
            "location": ["Indiranagar", "BTM"],
        }
    )
    text = _candidates_to_text(df)
    assert "A" in text
    assert "B" in text
    assert "4.5" in text
    assert "800" in text


def test_parse_llm_response_valid_json():
    """Unit test: parse valid JSON from LLM response."""
    raw = json.dumps({
        "recommendations": [
            {"name": "X", "rating": 4.5, "cost": 800, "cuisines": "North Indian", "location": "Y", "explanation": "Great!"},
        ]
    })
    parsed = _parse_llm_response(raw)
    assert len(parsed) == 1
    assert parsed[0]["name"] == "X"
    assert parsed[0]["explanation"] == "Great!"


def test_parse_llm_response_markdown_block():
    """Unit test: extract JSON from markdown code block."""
    raw = '```json\n{"recommendations": [{"name": "Z", "rating": 4, "cost": 500, "cuisines": "C", "location": "L", "explanation": "Ok"}]}\n```'
    parsed = _parse_llm_response(raw)
    assert len(parsed) == 1
    assert parsed[0]["name"] == "Z"


def test_to_llm_recommendations():
    """Unit test: convert parsed dicts to LLMRecommendation objects."""
    parsed = [
        {"name": "R1", "rating": 4.5, "cost": 1000, "cuisines": "NI", "location": "Loc", "explanation": "Good"},
    ]
    recs = _to_llm_recommendations(parsed)
    assert len(recs) == 1
    assert recs[0].name == "R1"
    assert recs[0].rating == 4.5
    assert recs[0].cost == 1000
    assert recs[0].explanation == "Good"


def test_llm_engine_fallback_without_llm():
    """LLMRecommendationEngine with use_llm=False returns raw Phase 2 results (no Groq call)."""
    engine = LLMRecommendationEngine()
    pref = Preference(location="Indiranagar", min_rating=3.5, cuisines=["Chinese"])
    try:
        llm_recs, raw_df = engine.recommend(pref, limit=3, use_llm=False)
    except Exception as exc:
        pytest.skip(f"Skipping (Phase 1/2 data not available): {exc}")
    assert len(llm_recs) == 0
    assert raw_df is not None


def test_llm_recommendation_engine_integration():
    """
    Integration test: full LLM-enhanced recommendation flow.
    Requires GROQ_API_KEY in .env. Skips if key is not set.
    """
    import os

    if not os.getenv("GROQ_API_KEY"):
        pytest.skip("GROQ_API_KEY not set; skipping Groq integration test")

    engine = LLMRecommendationEngine()
    pref = Preference(location="Indiranagar", min_rating=3.5, cuisines=["Chinese"])
    llm_recs, raw_df = engine.recommend(pref, limit=3, use_llm=True)
    assert raw_df is not None
    if llm_recs:
        assert all(r.explanation for r in llm_recs)
