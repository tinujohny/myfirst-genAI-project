from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os


@dataclass(frozen=True)
class Settings:
    """
    Central configuration for the data pipeline.
    """

    # Hugging Face dataset identifier
    dataset_name: str = "ManikaSaini/zomato-restaurant-recommendation"
    dataset_config: str = "default"
    dataset_split: str = "train"

    # Local cache directory for Hugging Face / processed data
    cache_dir: Path = Path(os.getenv("DATA_CACHE_DIR", ".cache/datasets"))

    # SQLite database path for persisted restaurant data
    db_path: Path = Path(os.getenv("DB_PATH", "zomato.db"))


settings = Settings()
