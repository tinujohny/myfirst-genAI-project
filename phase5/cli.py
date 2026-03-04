from __future__ import annotations

import argparse
import os
from typing import Iterable, List, Optional

from phase4.models import (
    LLMRecommendationOut,
    PreferenceRequest,
    RecommendationResponse,
    RestaurantOut,
)


DEFAULT_API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")


def build_preference_request(
    location: Optional[str],
    min_rating: Optional[float],
    cuisines: Optional[Iterable[str]],
    min_cost_for_two: Optional[int],
    max_cost_for_two: Optional[int],
    use_llm: bool,
    limit: int,
) -> PreferenceRequest:
    cuisines_list: Optional[List[str]] = list(cuisines) if cuisines else None
    return PreferenceRequest(
        location=location or None,
        min_rating=min_rating,
        cuisines=cuisines_list,
        min_cost_for_two=min_cost_for_two,
        max_cost_for_two=max_cost_for_two,
        use_llm=use_llm,
        limit=limit,
    )


def get_http_client():
    """
    Import requests lazily so that tests can inject a fake client and
    environments that don't need the CLI don't have to import it.
    """
    import requests

    return requests


def fetch_recommendations(
    payload: PreferenceRequest,
    base_url: str = DEFAULT_API_BASE_URL,
    client=None,
) -> RecommendationResponse:
    """
    Call the Phase 4 API and return a parsed RecommendationResponse.

    The client parameter is primarily for tests and can be any object
    exposing a .post(url, json=...) method that returns a response-like
    object with .status_code and .json().
    """
    client = client or get_http_client()
    url = base_url.rstrip("/") + "/recommend"
    resp = client.post(url, json=payload.model_dump())
    resp.raise_for_status()
    data = resp.json()
    return RecommendationResponse.model_validate(data)


def format_recommendations(resp: RecommendationResponse) -> str:
    """
    Turn RecommendationResponse into a human-friendly multiline string.
    """
    lines: List[str] = []

    if resp.used_llm and resp.llm_recommendations:
        lines.append("Top picks (LLM-enhanced):")
        for idx, r in enumerate(resp.llm_recommendations, start=1):
            lines.extend(_format_single(idx, r))
        lines.append("")

    if resp.raw_recommendations:
        lines.append("Other matches:")
        for idx, r in enumerate(resp.raw_recommendations, start=1):
            lines.extend(_format_single(idx, r, include_explanation=False))

    if not lines:
        return "No recommendations found for your criteria."

    return "\n".join(lines)


def _format_single(
    idx: int,
    r: RestaurantOut | LLMRecommendationOut,
    include_explanation: bool = True,
) -> List[str]:
    parts = [f"{idx}. {r.name}"]
    meta: List[str] = []
    if r.rating is not None:
        meta.append(f"rating {r.rating:.1f}")
    if r.cost_for_two is not None:
        meta.append(f"cost for two ₹{r.cost_for_two}")
    if r.cuisines:
        meta.append(str(r.cuisines))
    if r.location:
        meta.append(str(r.location))
    if meta:
        parts.append("   " + " | ".join(meta))
    if include_explanation and isinstance(r, LLMRecommendationOut):
        parts.append(f"   why: {r.explanation}")
    return parts


def main(argv: Optional[Iterable[str]] = None) -> int:
    """
    CLI entry point. Example:

        python -m phase5.cli --location "Indiranagar" --min-rating 4 --cuisine Chinese
    """
    parser = argparse.ArgumentParser(
        description="AI Restaurant Recommendation CLI (Phase 5).",
    )
    parser.add_argument("--location", type=str, help="Location / area (e.g., Indiranagar).")
    parser.add_argument("--min-rating", type=float, help="Minimum rating (0-5).")
    parser.add_argument(
        "--cuisine",
        action="append",
        dest="cuisines",
        help="Preferred cuisine (can be used multiple times).",
    )
    parser.add_argument("--min-cost", type=int, help="Minimum approx cost for two.")
    parser.add_argument("--max-cost", type=int, help="Maximum approx cost for two.")
    parser.add_argument(
        "--no-llm",
        action="store_true",
        help="Disable LLM explanations and use raw recommendations only.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=10,
        help="Maximum number of recommendations to return (default: 10).",
    )
    parser.add_argument(
        "--api-base-url",
        type=str,
        default=DEFAULT_API_BASE_URL,
        help=f"Base URL for the API (default: {DEFAULT_API_BASE_URL}).",
    )

    args = parser.parse_args(list(argv) if argv is not None else None)

    payload = build_preference_request(
        location=args.location,
        min_rating=args.min_rating,
        cuisines=args.cuisines,
        min_cost_for_two=args.min_cost,
        max_cost_for_two=args.max_cost,
        use_llm=not args.no_llm,
        limit=args.limit,
    )

    try:
        resp = fetch_recommendations(payload, base_url=args.api_base_url)
    except Exception as exc:
        print(f"Error calling API: {exc}")
        return 1

    print(format_recommendations(resp))
    return 0


if __name__ == "__main__":  # pragma: no cover - manual CLI usage
    raise SystemExit(main())

