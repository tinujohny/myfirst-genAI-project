from __future__ import annotations

from typing import Any, Optional

import pandas as pd


def _clean_rate(value: Any) -> Optional[float]:
    """
    Normalize the `rate` column into a float 0-5 or None.
    Examples of input formats: "4.1/5", "NEW", "-", "", NaN.
    """
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None

    if isinstance(value, (int, float)):
        return float(value)

    text = str(value).strip()
    if text in {"", "NEW", "-"}:
        return None

    # Most values are like "4.1/5"
    head = text.split("/")[0]
    try:
        return float(head)
    except ValueError:
        return None


def _clean_cost(value: Any) -> Optional[int]:
    """
    Normalize the `approx_cost(for two people)` column into an integer or None.
    Handles commas and missing values.
    """
    if isinstance(value, float) and pd.isna(value):
        return None

    text = str(value).replace(",", "").strip()
    if not text:
        return None

    try:
        return int(float(text))
    except ValueError:
        return None


def preprocess_frame(df: pd.DataFrame) -> pd.DataFrame:
    """
    Apply light preprocessing to the raw dataset:
    - derive `rating` from `rate`
    - derive `approx_cost_for_two` from `approx_cost(for two people)`
    - derive `cuisines_list` from `cuisines`
    """
    processed = df.copy()

    if "rate" in processed.columns:
        processed["rating"] = processed["rate"].apply(_clean_rate)

    if "approx_cost(for two people)" in processed.columns:
        processed["approx_cost_for_two"] = processed[
            "approx_cost(for two people)"
        ].apply(_clean_cost)

    if "cuisines" in processed.columns:
        processed["cuisines_list"] = (
            processed["cuisines"]
            .fillna("")
            .apply(
                lambda x: [
                    c.strip()
                    for c in str(x).split(",")
                    if c.strip()
                ]
            )
        )

    return processed
