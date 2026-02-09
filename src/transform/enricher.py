"""Data enrichment — derive new columns from cleaned weather data."""

from __future__ import annotations

import logging
from typing import Any

import numpy as np
import pandas as pd

logger = logging.getLogger("weather_etl.transform")


class DataEnricher:
    """Compute derived weather metrics and categorical labels.

    Derived columns
    ---------------
    * **heat_index_f** — Rothfusz regression (when T ≥ 80 °F & RH ≥ 40 %)
    * **wind_chill_f** — NWS formula (when T ≤ 50 °F & wind ≥ 3 mph)
    * **comfort_index** — Simple 0-100 composite score
    * **season** — Meteorological season (spring / summer / autumn / winter)
    * **condition** — Human-readable condition label

    Parameters
    ----------
    config : dict
        ``transform.enrichment`` section from *config.yaml*.
    """

    def __init__(self, config: dict[str, Any]) -> None:
        self.do_heat_index: bool = config.get("compute_heat_index", True)
        self.do_wind_chill: bool = config.get("compute_wind_chill", True)
        self.do_comfort: bool = config.get("compute_comfort_index", True)
        self.do_season: bool = config.get("classify_season", True)
        self.do_conditions: bool = config.get("classify_conditions", True)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def enrich(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add all configured derived columns to *df*."""
        logger.info("Enrichment started — %d rows", len(df))

        if self.do_heat_index:
            df = self._add_heat_index(df)
        if self.do_wind_chill:
            df = self._add_wind_chill(df)
        if self.do_comfort:
            df = self._add_comfort_index(df)
        if self.do_season:
            df = self._add_season(df)
        if self.do_conditions:
            df = self._add_condition_label(df)

        logger.info("Enrichment done — %d columns", len(df.columns))
        return df

    # ------------------------------------------------------------------
    # Heat index (Rothfusz regression, NWS)
    # ------------------------------------------------------------------

    @staticmethod
    def _add_heat_index(df: pd.DataFrame) -> pd.DataFrame:
        """Compute heat index using the Rothfusz regression equation.

        Applied only where temperature ≥ 80 °F and humidity ≥ 40 %.
        """
        T = df["temperature_f"]
        RH = df["humidity_pct"]

        # Rothfusz regression coefficients
        hi = (
            -42.379
            + 2.04901523 * T
            + 10.14333127 * RH
            - 0.22475541 * T * RH
            - 0.00683783 * T**2
            - 0.05481717 * RH**2
            + 0.00122874 * T**2 * RH
            + 0.00085282 * T * RH**2
            - 0.00000199 * T**2 * RH**2
        )

        mask = (T >= 80) & (RH >= 40)
        df["heat_index_f"] = np.where(mask, hi.round(1), np.nan)
        return df

    # ------------------------------------------------------------------
    # Wind chill (NWS formula)
    # ------------------------------------------------------------------

    @staticmethod
    def _add_wind_chill(df: pd.DataFrame) -> pd.DataFrame:
        """Compute wind chill (NWS formula, valid for T ≤ 50 °F & V ≥ 3 mph)."""
        T = df["temperature_f"]
        V = df["wind_speed_mph"]

        wc = 35.74 + 0.6215 * T - 35.75 * V**0.16 + 0.4275 * T * V**0.16
        mask = (T <= 50) & (V >= 3)
        df["wind_chill_f"] = np.where(mask, wc.round(1), np.nan)
        return df

    # ------------------------------------------------------------------
    # Comfort index (custom 0-100 scale)
    # ------------------------------------------------------------------

    @staticmethod
    def _add_comfort_index(df: pd.DataFrame) -> pd.DataFrame:
        """Simple comfort score: 100 = ideal, 0 = extreme discomfort.

        Factors: temperature deviation from 72 °F, humidity from 45 %,
        wind speed, precipitation.
        """
        temp_score = 100 - np.abs(df["temperature_f"] - 72) * 1.5
        hum_score = 100 - np.abs(df["humidity_pct"] - 45) * 1.0
        wind_penalty = df["wind_speed_mph"] * 0.5
        precip_penalty = df["precipitation_in"] * 20

        comfort = (temp_score + hum_score) / 2 - wind_penalty - precip_penalty
        df["comfort_index"] = comfort.clip(0, 100).round(1)
        return df

    # ------------------------------------------------------------------
    # Season classification
    # ------------------------------------------------------------------

    @staticmethod
    def _add_season(df: pd.DataFrame) -> pd.DataFrame:
        """Classify by meteorological season based on month."""
        month = df["timestamp"].dt.month
        conditions = [
            month.isin([3, 4, 5]),
            month.isin([6, 7, 8]),
            month.isin([9, 10, 11]),
            month.isin([12, 1, 2]),
        ]
        choices = ["spring", "summer", "autumn", "winter"]
        df["season"] = np.select(conditions, choices, default="unknown")
        return df

    # ------------------------------------------------------------------
    # Condition label
    # ------------------------------------------------------------------

    @staticmethod
    def _add_condition_label(df: pd.DataFrame) -> pd.DataFrame:
        """Derive a human-readable weather condition label."""
        conditions: list[pd.Series] = [
            df["precipitation_in"] > 0.1,
            df["cloud_cover_pct"] > 80,
            df["cloud_cover_pct"] > 40,
            df["cloud_cover_pct"] <= 40,
        ]
        choices = ["rainy", "overcast", "partly_cloudy", "clear"]
        df["condition"] = np.select(conditions, choices, default="unknown")
        return df
