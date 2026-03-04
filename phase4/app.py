from __future__ import annotations

from typing import List

import pandas as pd
from fastapi import Depends, FastAPI
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from phase1.data.repository import RestaurantRepository
from phase2.recommender import Preference
from phase3.llm_recommender import LLMRecommendation, LLMRecommendationEngine
from phase4.models import (
    LLMRecommendationOut,
    PreferenceRequest,
    RecommendationResponse,
    RestaurantOut,
)


app = FastAPI(title="AI Restaurant Recommendation Service", version="0.1.0")

repo = RestaurantRepository()


@app.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    """
    Redirect the bare root URL to the UI.
    """
    return RedirectResponse(url="/ui/")


app.mount(
    "/ui",
    StaticFiles(directory="frontend", html=True),
    name="frontend",
)


@app.get("/locations", response_model=List[str])
def list_locations() -> List[str]:
    """
    Return the distinct list of locations from the dataset for a dropdown.
    """
    df = repo.get_all()
    if "location" not in df.columns:
        return []
    values = (
        str(x).strip()
        for x in df["location"].dropna().unique().tolist()
        if str(x).strip()
    )
    return sorted(set(values))


def get_llm_engine() -> LLMRecommendationEngine:
    """
    Dependency factory for the LLM recommendation engine.
    Separated for easier testing/overrides.
    """
    return LLMRecommendationEngine()


def _to_restaurant_out(row: pd.Series) -> RestaurantOut:
    """
    Convert a pandas row from the Phase 2 engine into RestaurantOut.
    """
    name = row.get("name", "")
    rating = row.get("rating", row.get("rate"))
    cost = row.get("approx_cost_for_two", row.get("approx_cost(for two people)"))
    cuisines = row.get("cuisines")
    location = row.get("location")
    return RestaurantOut(
        name=str(name),
        rating=float(rating) if rating not in (None, "") else None,
        cost_for_two=int(cost) if cost not in (None, "") else None,
        cuisines=str(cuisines) if cuisines not in (None, "") else None,
        location=str(location) if location not in (None, "") else None,
    )


def _to_llm_out(rec: LLMRecommendation) -> LLMRecommendationOut:
    """
    Convert LLMRecommendation dataclass into API model.
    """
    return LLMRecommendationOut(
        name=rec.name,
        rating=rec.rating,
        cost_for_two=rec.cost,
        cuisines=rec.cuisines,
        location=rec.location,
        explanation=rec.explanation,
    )


@app.post("/recommend", response_model=RecommendationResponse)
def recommend(
    payload: PreferenceRequest,
    engine: LLMRecommendationEngine = Depends(get_llm_engine),
) -> RecommendationResponse:
    """
    Recommend restaurants based on user preferences.

    - When use_llm=True and Groq is configured, returns LLM-enhanced
      recommendations with explanations.
    - When use_llm=False or LLM fails, falls back to raw Phase 2 results.
    """
    pref = Preference(
        location=payload.location,
        min_rating=payload.min_rating,
        cuisines=payload.cuisines,
        min_cost_for_two=payload.min_cost_for_two,
        max_cost_for_two=payload.max_cost_for_two,
    )

    llm_recs, raw_df = engine.recommend(
        pref, limit=payload.limit, use_llm=payload.use_llm
    )

    used_llm = bool(payload.use_llm and llm_recs)

    llm_out: List[LLMRecommendationOut] = [
        _to_llm_out(r) for r in (llm_recs or [])
    ]

    if isinstance(raw_df, pd.DataFrame):
        raw_out: List[RestaurantOut] = [
            _to_restaurant_out(row) for _, row in raw_df.iterrows()
        ]
    else:
        raw_out = []

    return RecommendationResponse(
        used_llm=used_llm,
        llm_recommendations=llm_out,
        raw_recommendations=raw_out,
    )

