"""Data cleaning — nulls, type casting, outlier removal, deduplication."""

from __future__ import annotations

import logging
from typing import Any

import numpy as np
import pandas as pd

logger = logging.getLogger("weather_etl.transform")


class DataCleaner:
    """Apply a sequence of cleaning steps to raw weather data.

    Parameters
    ----------
    config : dict
        ``transform.cleaning`` section from *config.yaml*.
    """

    def __init__(self, config: dict[str, Any]) -> None:
        self.drop_dupes: bool = config.get("drop_full_duplicates", True)
        self.temp_range: list[float] = config.get("temperature_range", [-60, 135])
        self.humidity_range: list[float] = config.get("humidity_range", [0, 100])
        self.wind_range: list[float] = config.get("wind_speed_range", [0, 250])
        self.precip_range: list[float] = config.get("precipitation_range", [0, 30])
        self.null_threshold: float = config.get("null_threshold", 0.5)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def clean(self, df: pd.DataFrame) -> pd.DataFrame:
        """Run the full cleaning pipeline and return the scrubbed DataFrame.

        Steps
        -----
        1. Drop full-row duplicates
        2. Cast dtypes
        3. Remove rows exceeding the null threshold
        4. Clip / remove outliers
        5. Forward-fill small gaps
        """
        initial_rows = len(df)
        logger.info("Cleaning started — %d rows", initial_rows)

        df = self._drop_duplicates(df)
        df = self._cast_types(df)
        df = self._drop_mostly_null_rows(df)
        df = self._remove_outliers(df)
        df = self._fill_gaps(df)

        removed = initial_rows - len(df)
        logger.info("Cleaning done — kept %d / %d rows (removed %d)", len(df), initial_rows, removed)
        return df.reset_index(drop=True)

    # ------------------------------------------------------------------
    # Individual steps (also useful in isolation for testing)
    # ------------------------------------------------------------------

    def _drop_duplicates(self, df: pd.DataFrame) -> pd.DataFrame:
        if self.drop_dupes:
            before = len(df)
            df = df.drop_duplicates()
            logger.debug("Deduplication: %d → %d", before, len(df))
        return df

    @staticmethod
    def _cast_types(df: pd.DataFrame) -> pd.DataFrame:
        """Ensure numeric columns are float and timestamp is datetime."""
        numeric_cols = [
            "temperature_f",
            "humidity_pct",
            "wind_speed_mph",
            "precipitation_in",
            "pressure_hpa",
            "cloud_cover_pct",
        ]
        for col in numeric_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")

        if "timestamp" in df.columns:
            df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
        return df

    def _drop_mostly_null_rows(self, df: pd.DataFrame) -> pd.DataFrame:
        """Drop rows where more than ``null_threshold`` fraction of values are null."""
        threshold_count = int(len(df.columns) * self.null_threshold)
        before = len(df)
        df = df.dropna(thresh=len(df.columns) - threshold_count)
        logger.debug("Null-threshold filter: %d → %d", before, len(df))
        return df

    def _remove_outliers(self, df: pd.DataFrame) -> pd.DataFrame:
        """Replace values outside configured ranges with ``NaN``."""
        range_map: dict[str, list[float]] = {
            "temperature_f": self.temp_range,
            "humidity_pct": self.humidity_range,
            "wind_speed_mph": self.wind_range,
            "precipitation_in": self.precip_range,
        }
        for col, (lo, hi) in range_map.items():
            if col in df.columns:
                outliers = ~df[col].between(lo, hi)
                n_outliers = outliers.sum()
                if n_outliers:
                    logger.debug("Outliers in %s: %d values replaced with NaN", col, n_outliers)
                    df.loc[outliers, col] = np.nan
        return df

    @staticmethod
    def _fill_gaps(df: pd.DataFrame) -> pd.DataFrame:
        """Forward-fill numeric gaps (max 3 consecutive NaNs)."""
        numeric = df.select_dtypes(include="number")
        df[numeric.columns] = numeric.ffill(limit=3)
        return df
