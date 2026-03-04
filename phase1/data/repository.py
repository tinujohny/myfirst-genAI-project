from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import pandas as pd
import sqlite3

from phase1.config import settings
from phase1.data.loader import load_dataset_frame
from phase1.data.preprocessor import preprocess_frame


@dataclass
class RestaurantRepository:
    """
    Repository that wraps the underlying restaurant dataset.

    - If a SQLite database exists at settings.db_path, data is loaded
      from the `restaurants` table.
    - Otherwise, data is loaded from Hugging Face (via load_dataset_frame)
      and then persisted into SQLite for future runs.
    """

    _df: Optional[pd.DataFrame] = field(default=None, init=False, repr=False)

    def _load_from_db(self, db_path: Path) -> Optional[pd.DataFrame]:
        if not db_path.exists():
            return None
        conn = sqlite3.connect(db_path.as_posix())
        try:
            df = pd.read_sql_query("SELECT * FROM restaurants", conn)
        finally:
            conn.close()
        if df.empty:
            return None
        # Ensure derived columns exist just like in the HF-preprocessed frame
        return preprocess_frame(df)

    def _persist_to_db(self, df: pd.DataFrame, db_path: Path) -> None:
        db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(db_path.as_posix())
        try:
            # Persist only the core raw columns we actually need; avoid
            # complex Python objects that SQLite can't serialize.
            base_columns = [
                "url",
                "address",
                "name",
                "online_order",
                "book_table",
                "rate",
                "votes",
                "phone",
                "location",
                "rest_type",
                "dish_liked",
                "cuisines",
                "approx_cost(for two people)",
                "listed_in(type)",
                "listed_in(city)",
            ]
            cols = [c for c in base_columns if c in df.columns]
            df_to_save = df[cols].copy()
            df_to_save.to_sql("restaurants", conn, if_exists="replace", index=False)
        finally:
            conn.close()

    def load(self, force_reload: bool = False) -> pd.DataFrame:
        """
        Load the dataset into memory and return the DataFrame.
        """
        if self._df is None or force_reload:
            # Prefer SQLite if present
            db_path = settings.db_path
            df = None
            if not force_reload:
                df = self._load_from_db(db_path)

            if df is None:
                # Fall back to Hugging Face dataset and persist to DB
                df = load_dataset_frame(split=settings.dataset_split)
                self._persist_to_db(df, db_path)

            self._df = df
        return self._df

    def get_all(self) -> pd.DataFrame:
        """
        Return the full dataset as a DataFrame.
        """
        return self.load()

    def get_sample(self, n: int = 5) -> pd.DataFrame:
        """
        Return the first `n` rows as a quick health check/sample.
        """
        df = self.load()
        return df.head(n)
