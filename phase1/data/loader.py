from __future__ import annotations

from typing import Optional

import pandas as pd
from datasets import load_dataset

from phase1.config import settings
from phase1.data.preprocessor import preprocess_frame


def load_raw_dataset(split: Optional[str] = None):
    """
    Load the raw Hugging Face dataset for the given split.
    """
    effective_split = split or settings.dataset_split
    dataset = load_dataset(
        settings.dataset_name,
        settings.dataset_config,
        split=effective_split,
        cache_dir=str(settings.cache_dir),
    )
    return dataset


def load_dataset_frame(split: Optional[str] = None) -> pd.DataFrame:
    """
    Load the dataset as a preprocessed pandas DataFrame.
    """
    raw = load_raw_dataset(split=split)
    df = raw.to_pandas()
    return preprocess_frame(df)
