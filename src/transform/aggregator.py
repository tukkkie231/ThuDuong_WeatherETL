"""Data aggregation — daily, weekly, and monthly statistical summaries."""

from __future__ import annotations

import logging
from typing import Any

import pandas as pd

logger = logging.getLogger("weather_etl.transform")

# Columns to aggregate (numeric weather metrics)
_METRIC_COLS = [
    "temperature_f",
    "humidity_pct",
    "wind_speed_mph",
    "precipitation_in",
    "pressure_hpa",
    "cloud_cover_pct",
    "comfort_index",
]


class DataAggregator:
    """Produce daily / weekly / monthly summaries of weather metrics.

    Parameters
    ----------
    config : dict
        ``transform.aggregation`` section from *config.yaml*.
    """

    _FREQ_MAP: dict[str, str] = {
        "daily": "D",
        "weekly": "W",
        "monthly": "ME",
    }

    def __init__(self, config: dict[str, Any]) -> None:
        self.periods: list[str] = config.get("periods", ["daily"])
        self.statistics: list[str] = config.get(
            "statistics", ["mean", "min", "max", "std", "count"]
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def aggregate(self, df: pd.DataFrame) -> dict[str, pd.DataFrame]:
        """Compute aggregations for every configured period.

        Returns
        -------
        dict[str, pd.DataFrame]
            Mapping of period label (``"daily"``, …) to its summary DataFrame.
        """
        results: dict[str, pd.DataFrame] = {}

        if "timestamp" not in df.columns:
            logger.warning("No 'timestamp' column — skipping aggregation")
            return results

        df = df.set_index("timestamp").sort_index()
        metric_cols = [c for c in _METRIC_COLS if c in df.columns]

        for period in self.periods:
            freq = self._FREQ_MAP.get(period)
            if freq is None:
                logger.warning("Unknown period '%s' — skipping", period)
                continue

            agg = df[metric_cols].resample(freq).agg(self.statistics)
            agg.columns = ["_".join(col).strip() for col in agg.columns]
            agg = agg.reset_index()
            agg.insert(1, "period", period)

            results[period] = agg
            logger.info(
                "Aggregated %s: %d periods × %d stats",
                period,
                len(agg),
                len(agg.columns) - 2,
            )

        return results
