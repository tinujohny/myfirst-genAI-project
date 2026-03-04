from __future__ import annotations

from typing import Any, Dict

from phase4.models import (
    LLMRecommendationOut,
    RecommendationResponse,
    RestaurantOut,
)
from phase5.cli import build_preference_request, fetch_recommendations, format_recommendations


class FakeResponse:
    def __init__(self, status_code: int, data: Dict[str, Any]) -> None:
        self.status_code = status_code
        self._data = data

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP error: {self.status_code}")

    def json(self) -> Dict[str, Any]:
        return self._data


class FakeHttpClient:
    def __init__(self, data: Dict[str, Any]) -> None:
        self.data = data
        self.last_url = None
        self.last_json = None

    def post(self, url: str, json: Dict[str, Any]):
        self.last_url = url
        self.last_json = json
        return FakeResponse(200, self.data)


def test_build_preference_request_basic():
    pref = build_preference_request(
        location="Indiranagar",
        min_rating=4.0,
        cuisines=["Chinese", "North Indian"],
        min_cost_for_two=500,
        max_cost_for_two=1500,
        use_llm=True,
        limit=5,
    )
    assert pref.location == "Indiranagar"
    assert pref.min_rating == 4.0
    assert pref.cuisines == ["Chinese", "North Indian"]
    assert pref.min_cost_for_two == 500
    assert pref.max_cost_for_two == 1500
    assert pref.use_llm is True
    assert pref.limit == 5


def test_fetch_recommendations_uses_client_and_parses_response():
    # Build a fake RecommendationResponse payload
    raw = RecommendationResponse(
        used_llm=True,
        llm_recommendations=[
            LLMRecommendationOut(
                name="Test R",
                rating=4.5,
                cost_for_two=900,
                cuisines="Chinese",
                location="Indiranagar",
                explanation="Nice place.",
            )
        ],
        raw_recommendations=[
            RestaurantOut(
                name="Test R",
                rating=4.5,
                cost_for_two=900,
                cuisines="Chinese",
                location="Indiranagar",
            )
        ],
    )

    fake_client = FakeHttpClient(raw.model_dump())
    pref = build_preference_request(
        location="Indiranagar",
        min_rating=4.0,
        cuisines=["Chinese"],
        min_cost_for_two=None,
        max_cost_for_two=None,
        use_llm=True,
        limit=3,
    )

    resp = fetch_recommendations(pref, base_url="http://fake-server", client=fake_client)

    assert isinstance(resp, RecommendationResponse)
    assert resp.used_llm is True
    assert len(resp.llm_recommendations) == 1
    assert fake_client.last_url.endswith("/recommend")


def test_format_recommendations_includes_llm_and_raw():
    resp = RecommendationResponse(
        used_llm=True,
        llm_recommendations=[
            LLMRecommendationOut(
                name="LLM R",
                rating=4.7,
                cost_for_two=1000,
                cuisines="North Indian",
                location="Indiranagar",
                explanation="Great for your preferences.",
            )
        ],
        raw_recommendations=[
            RestaurantOut(
                name="Raw R",
                rating=4.2,
                cost_for_two=800,
                cuisines="Chinese",
                location="Indiranagar",
            )
        ],
    )

    text = format_recommendations(resp)
    # Check key pieces of information appear
    assert "LLM R" in text
    assert "Raw R" in text
    assert "why:" in text
    assert "Top picks" in text
    assert "Other matches" in text

