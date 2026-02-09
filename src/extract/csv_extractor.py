"""Extract weather data from local CSV files."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import pandas as pd

from src.extract.base_extractor import BaseExtractor

logger = logging.getLogger("weather_etl.extract")


class CSVExtractor(BaseExtractor):
    """Read historical weather data from a CSV file on disk.

    Parameters
    ----------
    config : dict
        ``extract.csv`` section from *config.yaml*.
    """

    COLUMN_MAP: dict[str, str] = {
        "date": "timestamp",
        "datetime": "timestamp",
        "temp": "temperature_f",
        "temperature": "temperature_f",
        "humidity": "humidity_pct",
        "wind_speed": "wind_speed_mph",
        "precipitation": "precipitation_in",
        "pressure": "pressure_hpa",
        "cloud_cover": "cloud_cover_pct",
    }

    def __init__(self, config: dict[str, Any]) -> None:
        super().__init__(name="csv_file")
        self.file_path = Path(config["input_path"])
        self.encoding: str = config.get("encoding", "utf-8")
        self.delimiter: str = config.get("delimiter", ",")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def extract(self, **kwargs: Any) -> pd.DataFrame:
        """Read the CSV file and standardise column names.

        Returns
        -------
        pd.DataFrame
            Columns aligned to the canonical schema used downstream.
        """
        logger.info("Extracting data from CSV → %s", self.file_path)

        if not self.file_path.exists():
            logger.error("CSV file not found: %s", self.file_path)
            return pd.DataFrame()

        df = pd.read_csv(
            self.file_path,
            encoding=self.encoding,
            delimiter=self.delimiter,
            parse_dates=["date"],
        )

        df = self._standardise_columns(df)
        df["source"] = "csv"

        logger.info("Extracted %d rows from CSV", len(df))
        return df

    def validate_source(self) -> bool:
        """Return ``True`` if the CSV file exists and is non-empty."""
        if not self.file_path.exists():
            return False
        return self.file_path.stat().st_size > 0

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _standardise_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Rename columns to the canonical schema."""
        rename = {}
        for col in df.columns:
            normalised = col.strip().lower().replace(" ", "_")
            if normalised in self.COLUMN_MAP:
                rename[col] = self.COLUMN_MAP[normalised]
        df = df.rename(columns=rename)

        # Ensure timestamp is datetime
        if "timestamp" in df.columns:
            df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")

        return df
