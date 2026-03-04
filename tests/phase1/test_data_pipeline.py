from __future__ import annotations

import pandas as pd
import pytest

from phase1.data.loader import load_dataset_frame
from phase1.data.preprocessor import preprocess_frame
from phase1.data.repository import RestaurantRepository


def test_preprocess_frame_offline():
    """
    Pure unit test for preprocessing logic that does NOT depend on Hugging Face.
    """
    raw = pd.DataFrame(
        {
            "rate": ["4.5/5", "NEW", "-", ""],
            "approx_cost(for two people)": ["1,200", "800", None, ""],
            "cuisines": ["North Indian, Chinese", None, "Cafe", ""],
        }
    )

    processed = preprocess_frame(raw)

    # rating is derived and normalized
    assert processed.loc[0, "rating"] == pytest.approx(4.5)
    assert pd.isna(processed.loc[1, "rating"])

    # approx_cost_for_two is parsed as integer
    assert processed.loc[0, "approx_cost_for_two"] == 1200
    assert processed.loc[1, "approx_cost_for_two"] == 800

    # cuisines_list is a list of strings
    assert processed.loc[0, "cuisines_list"] == ["North Indian", "Chinese"]
    assert processed.loc[2, "cuisines_list"] == ["Cafe"]


def test_load_dataset_frame_basic():
    """
    Integration-style test: may be skipped if the dataset cannot be downloaded
    in this environment (e.g., CI without external network access).
    """
    try:
        df = load_dataset_frame()
    except Exception as exc:  # pragma: no cover - environment/network dependent
        pytest.skip(f"Skipping HF integration test due to download error: {exc}")

    # Dataset should not be empty
    assert not df.empty

    # Core expected columns from the Zomato dataset
    for col in ["name", "location", "cuisines"]:
        assert col in df.columns

    # Derived columns from preprocessing
    assert "rating" in df.columns
    assert "approx_cost_for_two" in df.columns
    assert "cuisines_list" in df.columns


def test_repository_load_and_sample():
    repo = RestaurantRepository()

    try:
        df = repo.load()
    except Exception as exc:  # pragma: no cover - environment/network dependent
        pytest.skip(f"Skipping HF integration test due to download error: {exc}")

    assert not df.empty

    sample = repo.get_sample(3)
    # Sample size should be exactly 3 unless dataset is smaller
    assert 0 < len(sample) <= 3
