"""Export cleaned / enriched weather data to CSV files."""

from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

from src.load.base_loader import BaseLoader

logger = logging.getLogger("weather_etl.load")


class CSVExporter(BaseLoader):
    """Write DataFrames to timestamped CSV files.

    Parameters
    ----------
    config : dict
        ``load.csv_export`` section from *config.yaml*.
    """

    def __init__(self, config: dict[str, Any]) -> None:
        super().__init__(name="csv_export")
        self.output_dir = Path(config["output_dir"])
        self.template: str = config.get(
            "filename_template", "weather_cleaned_{date}.csv"
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def load(self, df: pd.DataFrame, **kwargs: Any) -> int:
        """Write *df* to a CSV in the configured output directory.

        Returns
        -------
        int
            Number of rows written.
        """
        self.output_dir.mkdir(parents=True, exist_ok=True)

        filename = self.template.format(date=datetime.now().strftime("%Y%m%d_%H%M%S"))
        filepath = self.output_dir / filename

        df.to_csv(filepath, index=False, encoding="utf-8")
        logger.info("Exported %d rows → %s", len(df), filepath)
        return len(df)

    def validate_target(self) -> bool:
        """Ensure the output directory exists or can be created."""
        try:
            self.output_dir.mkdir(parents=True, exist_ok=True)
            return True
        except OSError:
            return False
