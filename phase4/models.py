from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field


class PreferenceRequest(BaseModel):
    location: Optional[str] = Field(
        default=None, description="Desired area or locality (e.g., Indiranagar)."
    )
    min_rating: Optional[float] = Field(
        default=None, ge=0, le=5, description="Minimum rating (0–5)."
    )
    cuisines: Optional[List[str]] = Field(
        default=None, description="Preferred cuisines (e.g., ['Chinese', 'North Indian'])."
    )
    min_cost_for_two: Optional[int] = Field(
        default=None, ge=0, description="Minimum approximate cost for two."
    )
    max_cost_for_two: Optional[int] = Field(
        default=None, ge=0, description="Maximum approximate cost for two."
    )
    use_llm: bool = Field(
        default=True,
        description="Whether to use the Groq LLM for explanations.",
    )
    limit: int = Field(
        default=10,
        ge=1,
        le=50,
        description="Maximum number of recommendations to return.",
    )


class RestaurantOut(BaseModel):
    name: str
    rating: Optional[float] = None
    cost_for_two: Optional[int] = None
    cuisines: Optional[str] = None
    location: Optional[str] = None


class LLMRecommendationOut(RestaurantOut):
    explanation: str


class RecommendationResponse(BaseModel):
    used_llm: bool
    llm_recommendations: List[LLMRecommendationOut]
    raw_recommendations: List[RestaurantOut]

