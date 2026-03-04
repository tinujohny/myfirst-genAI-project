from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pandas as pd
import pytest


PROJECT_ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = PROJECT_ROOT / "phase2" / "recommender.py"

spec = importlib.util.spec_from_file_location(
    "phase2_recommender_test", MODULE_PATH
)
assert spec and spec.loader
recommender = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = recommender
spec.loader.exec_module(recommender)

Preference = recommender.Preference
RecommendationEngine = recommender.RecommendationEngine
filter_restaurants = recommender.filter_restaurants
rank_restaurants = recommender.rank_restaurants


def test_filter_and_rank_offline():
    """
    Pure unit test using an in-memory DataFrame (no Hugging Face dependency).
    """
    df = pd.DataFrame(
        {
            "name": ["A", "B", "C"],
            "location": ["Indiranagar", "BTM", "Indiranagar"],
            "rating": [4.5, 3.2, 4.5],
            "approx_cost_for_two": [1000, 500, 1500],
            "votes": [100, 50, 200],
            "cuisines_list": [
                ["North Indian", "Chinese"],
                ["South Indian"],
                ["Chinese"],
            ],
        }
    )

    pref = Preference(
        location="Indiranagar",
        min_rating=4.0,
        cuisines=["Chinese"],
        min_cost_for_two=800,
        max_cost_for_two=2000,
    )

    filtered = filter_restaurants(df, pref)
    # Only restaurants A and C are in Indiranagar with rating >= 4 and Chinese
    assert set(filtered["name"]) == {"A", "C"}

    ranked = rank_restaurants(filtered, pref)
    # C has more votes than A, so should come first given equal rating
    assert list(ranked["name"]) == ["C", "A"]


def test_recommendation_engine_integration():
    """
    Integration-style test: uses the Phase 1 repository and may be skipped
    if the Hugging Face dataset is not reachable in the current environment.
    """
    engine = RecommendationEngine()
    pref = Preference(
        location="Indiranagar",
        min_rating=3.5,
        cuisines=["Chinese"],
    )

    try:
        recs = engine.recommend(pref, limit=5)
    except Exception as exc:  # pragma: no cover - environment/network dependent
        pytest.skip(f"Skipping HF-backed recommendation test: {exc}")

    # Should return at most 5 recommendations
    assert len(recs) <= 5
    # If we did get results, ensure basic expected columns are present
    if not recs.empty:
        for col in ["name", "location", "rating"]:
            assert col in recs.columns

