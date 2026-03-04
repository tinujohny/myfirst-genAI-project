from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

import pandas as pd

from phase1.data.repository import RestaurantRepository


@dataclass
class Preference:
    """
    User preference model used by the core recommendation engine.
    """

    location: Optional[str] = None
    min_rating: Optional[float] = None
    cuisines: Optional[List[str]] = None
    min_cost_for_two: Optional[int] = None
    max_cost_for_two: Optional[int] = None


def _normalize_cuisines(values: Optional[List[str]]) -> List[str]:
    if not values:
        return []
    return [v.strip().lower() for v in values if v and v.strip()]


def filter_restaurants(df: pd.DataFrame, pref: Preference) -> pd.DataFrame:
    """
    Apply preference-based filtering on the restaurants DataFrame.
    """
    filtered = df.copy()

    # Location / place
    if pref.location and "location" in filtered.columns:
        needle = pref.location.strip().lower()
        if needle:
            filtered = filtered[
    filtered["location"]
    .fillna("")
    .str.lower()
    == needle
]
            

    # Rating
    if pref.min_rating is not None and "rating" in filtered.columns:
        filtered = filtered[
            filtered["rating"].fillna(0) >= float(pref.min_rating)
        ]

    # Price range
    if "approx_cost_for_two" in filtered.columns:
        if pref.min_cost_for_two is not None:
            filtered = filtered[
                filtered["approx_cost_for_two"].fillna(0)
                >= int(pref.min_cost_for_two)
            ]
        if pref.max_cost_for_two is not None:
            filtered = filtered[
                filtered["approx_cost_for_two"].fillna(0)
                <= int(pref.max_cost_for_two)
            ]

    # Cuisines
    desired_cuisines = _normalize_cuisines(pref.cuisines)
    if desired_cuisines:
        # Use precomputed cuisines_list when available
        if "cuisines_list" in filtered.columns:
            target = set(desired_cuisines)

            def has_cuisine(row_cuisines: List[str]) -> bool:
                return any(
                    c.strip().lower() in target
                    for c in (row_cuisines or [])
                )

            filtered = filtered[
                filtered["cuisines_list"].apply(has_cuisine)
            ]
        elif "cuisines" in filtered.columns:
            # Fallback to string contains
            joined = "|".join(desired_cuisines)
            filtered = filtered[
                filtered["cuisines"]
                .fillna("")
                .str.lower()
                .str.contains(joined)
            ]

    return filtered


def rank_restaurants(df: pd.DataFrame, pref: Optional[Preference] = None) -> pd.DataFrame:
    """
    Rank restaurants based on rating, votes, and price (if available).
    Also removes duplicates by (name, location) so the user doesn't see
    the same place repeated multiple times when it appears more than once
    in the source dataset.
    """
    if df.empty:
        return df

    ranked = df.copy()

    # Ensure required columns exist
    if "rating" not in ranked.columns:
        ranked["rating"] = None
    if "votes" not in ranked.columns:
        ranked["votes"] = 0

    # Basic sort: higher rating first, then more votes, then lower cost
    sort_columns = ["rating", "votes"]
    ascending = [False, False]

    if "approx_cost_for_two" in ranked.columns:
        sort_columns.append("approx_cost_for_two")
        ascending.append(True)

    ranked = ranked.sort_values(
        by=sort_columns,
        ascending=ascending,
        kind="mergesort",  # stable sort
    )

    # Drop duplicates by (name, location) keeping the best-ranked entry
    if "name" in ranked.columns and "location" in ranked.columns:
        ranked = ranked.drop_duplicates(subset=["name", "location"], keep="first")

    return ranked


class RecommendationEngine:
    """
    Core recommendation engine that uses Phase 1 data as input.
    """

    def __init__(self, repository: Optional[RestaurantRepository] = None) -> None:
        self._repository = repository or RestaurantRepository()

    def recommend(self, pref: Preference, limit: int = 10) -> pd.DataFrame:
        """
        High-level API: load data, filter by preferences, rank, and return top N.
        """
        df = self._repository.get_all()
        filtered = filter_restaurants(df, pref)
        ranked = rank_restaurants(filtered, pref)
        return ranked.head(limit)

