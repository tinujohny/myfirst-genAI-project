from __future__ import annotations

import pandas as pd
from fastapi.testclient import TestClient

from phase3.llm_recommender import LLMRecommendation
from phase4.app import app, get_llm_engine


class FakeLLMEngine:
    """
    Test double for LLMRecommendationEngine that avoids external calls
    to Hugging Face or Groq. Returns deterministic data.
    """

    def recommend(self, pref, limit=10, use_llm: bool = True):
        # Simulated LLM recommendations
        llm_recs = [
            LLMRecommendation(
                name="Test Restaurant",
                rating=4.5,
                cost=900,
                cuisines="North Indian, Chinese",
                location="Indiranagar",
                explanation="Great fit for your cuisine and location.",
            )
        ] if use_llm else []

        # Simulated raw Phase 2 DataFrame
        raw_df = pd.DataFrame(
            [
                {
                    "name": "Test Restaurant",
                    "rating": 4.5,
                    "approx_cost_for_two": 900,
                    "cuisines": "North Indian, Chinese",
                    "location": "Indiranagar",
                },
                {
                    "name": "Backup Restaurant",
                    "rating": 4.2,
                    "approx_cost_for_two": 800,
                    "cuisines": "Chinese",
                    "location": "Indiranagar",
                },
            ]
        )

        return llm_recs, raw_df


client = TestClient(app)


def override_llm_engine():
    return FakeLLMEngine()


app.dependency_overrides[get_llm_engine] = override_llm_engine


def test_recommend_endpoint_with_llm():
    payload = {
        "location": "Indiranagar",
        "min_rating": 4.0,
        "cuisines": ["Chinese"],
        "use_llm": True,
        "limit": 5,
    }

    resp = client.post("/recommend", json=payload)
    assert resp.status_code == 200
    body = resp.json()

    assert body["used_llm"] is True
    assert len(body["llm_recommendations"]) == 1
    assert body["llm_recommendations"][0]["name"] == "Test Restaurant"
    assert "explanation" in body["llm_recommendations"][0]

    # Raw recommendations should mirror the fake DataFrame
    assert len(body["raw_recommendations"]) == 2
    names = [r["name"] for r in body["raw_recommendations"]]
    assert "Test Restaurant" in names
    assert "Backup Restaurant" in names


def test_recommend_endpoint_without_llm():
    payload = {
        "location": "Indiranagar",
        "min_rating": 4.0,
        "cuisines": ["Chinese"],
        "use_llm": False,
        "limit": 5,
    }

    resp = client.post("/recommend", json=payload)
    assert resp.status_code == 200
    body = resp.json()

    assert body["used_llm"] is False
    assert body["llm_recommendations"] == []
    assert len(body["raw_recommendations"]) == 2

