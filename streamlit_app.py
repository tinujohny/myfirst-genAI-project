from __future__ import annotations

import pandas as pd
import streamlit as st

from phase1.data.repository import RestaurantRepository
from phase2.recommender import Preference, RecommendationEngine
from phase3.llm_recommender import LLMRecommendationEngine


@st.cache_resource
def get_repository() -> RestaurantRepository:
    return RestaurantRepository()


@st.cache_data
def load_base_frame() -> pd.DataFrame:
    repo = get_repository()
    return repo.get_all()


@st.cache_resource
def get_engines():
    repo = get_repository()
    base_engine = RecommendationEngine(repository=repo)
    llm_engine = LLMRecommendationEngine(engine=base_engine)
    return base_engine, llm_engine


def main() -> None:
    st.set_page_config(
        page_title="AI Restaurant Recommendation",
        page_icon="🍽️",
        layout="wide",
    )

    st.markdown(
        "<h1 style='text-align: center;'>AI Restaurant Recommendation</h1>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<p style='text-align: center; color: #8fb6d9;'>"
        "Enter your preferences and get smart, AI-ranked suggestions."
        "</p>",
        unsafe_allow_html=True,
    )

    df = load_base_frame()
    base_engine, llm_engine = get_engines()

    col_left, col_right = st.columns([1.1, 1.9], gap="large")

    with col_left:
        st.subheader("Filters")

        # Location dropdown
        locations = sorted(
            {
                str(x).strip()
                for x in df["location"].dropna().unique().tolist()
                if str(x).strip()
            }
        )
        location = st.selectbox(
            "Location / Area",
            options=["Any"] + locations,
            index=0,
        )

        min_rating = st.slider(
            "Minimum Rating",
            min_value=0.0,
            max_value=5.0,
            value=4.0,
            step=0.1,
        )

        cuisines_input = st.text_input(
            "Cuisines (comma separated, optional)",
            placeholder="e.g. Chinese, North Indian",
        )

        col_cost_min, col_cost_max = st.columns(2)
        with col_cost_min:
            min_cost = st.number_input(
                "Min Cost for Two",
                min_value=0,
                value=0,
                step=50,
            )
        with col_cost_max:
            max_cost = st.number_input(
                "Max Cost for Two",
                min_value=0,
                value=1500,
                step=50,
            )
            if max_cost == 0:
                max_cost = None

        use_llm = st.checkbox("Use AI (Groq) for explanations", value=True)
        limit = st.number_input(
            "Limit",
            min_value=1,
            max_value=20,
            value=5,
            step=1,
        )

        run = st.button("Get Recommendations", type="primary", use_container_width=True)

    with col_right:
        st.subheader("Results")
        status_placeholder = st.empty()

        if run:
            status_placeholder.info("Fetching recommendations...")

            cuisines = (
                [
                    c.strip()
                    for c in cuisines_input.split(",")
                    if c.strip()
                ]
                if cuisines_input.strip()
                else None
            )

            pref = Preference(
                location=None if location == "Any" else location,
                min_rating=min_rating,
                cuisines=cuisines,
                min_cost_for_two=min_cost or None,
                max_cost_for_two=max_cost,
            )

            llm_recs, raw_df = llm_engine.recommend(
                pref,
                limit=int(limit),
                use_llm=use_llm,
            )

            if raw_df is None or raw_df.empty:
                status_placeholder.warning(
                    "No recommendations found for your criteria. "
                    "Try relaxing filters (lower rating, wider location, or cost range)."
                )
                return

            status_placeholder.success("Recommendations ready.")

            # Show LLM-enhanced explanations if available
            if use_llm and llm_recs:
                st.markdown("#### Top picks (AI-enhanced)")
                for rec in llm_recs:
                    with st.container():
                        st.markdown(
                            f"**{rec.name}**  "
                            f"_(rating: {rec.rating or 'n/a'}, cost for two: ₹{rec.cost or 'n/a'})_"
                        )
                        meta_parts = []
                        if rec.cuisines:
                            meta_parts.append(rec.cuisines)
                        if rec.location:
                            meta_parts.append(rec.location)
                        if meta_parts:
                            st.caption(" | ".join(meta_parts))
                        if rec.explanation:
                            st.write(rec.explanation)
                        st.markdown("---")

            # Show raw table
            with st.expander("See detailed table", expanded=not (use_llm and llm_recs)):
                display_cols = [
                    col
                    for col in ["name", "location", "rating", "approx_cost_for_two", "cuisines"]
                    if col in raw_df.columns
                ]
                st.dataframe(
                    raw_df[display_cols].reset_index(drop=True),
                    use_container_width=True,
                )


if __name__ == "__main__":
    main()

