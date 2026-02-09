"""Extract weather data from the Open-Meteo REST API (no key required)."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import pandas as pd
import requests

from src.extract.base_extractor import BaseExtractor

logger = logging.getLogger("weather_etl.extract")


class APIExtractor(BaseExtractor):
    """Pull hourly weather observations from the Open-Meteo API.

    The free Open-Meteo API provides hourly forecasts and recent history
    without authentication, making it ideal for portfolio demos.

    Parameters
    ----------
    config : dict
        ``extract.api`` section from *config.yaml*.
    """

    def __init__(self, config: dict[str, Any]) -> None:
        super().__init__(name="open_meteo_api")
        self.base_url: str = config["base_url"]
        self.params: dict[str, Any] = config["parameters"]
        self.timeout: int = config.get("timeout_seconds", 30)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def extract(self, **kwargs: Any) -> pd.DataFrame:
        """Fetch hourly weather data and normalise into a flat DataFrame.

        Returns
        -------
        pd.DataFrame
            Columns: ``timestamp``, ``temperature_f``, ``humidity_pct``,
            ``wind_speed_mph``, ``precipitation_in``, ``pressure_hpa``,
            ``cloud_cover_pct``.
        """
        logger.info("Extracting data from Open-Meteo API …")
        logger.debug("Request URL: %s | params: %s", self.base_url, self.params)

        try:
            response = requests.get(
                self.base_url,
                params=self.params,
                timeout=self.timeout,
            )
            response.raise_for_status()
            data = response.json()
        except requests.RequestException as exc:
            logger.warning("API request failed (%s) — falling back to sample file", exc)
            return self._load_sample_fallback()

        df = self._normalise(data)
        logger.info("Extracted %d rows from API", len(df))

        # Persist raw snapshot for auditability
        self._save_raw_snapshot(data)
        return df

    def validate_source(self) -> bool:
        """Ping the API root to verify reachability."""
        try:
            resp = requests.head(self.base_url, timeout=5)
            return resp.status_code < 500
        except requests.RequestException:
            return False

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _normalise(self, data: dict) -> pd.DataFrame:
        """Convert nested API JSON into a flat DataFrame."""
        hourly = data.get("hourly", {})
        df = pd.DataFrame(
            {
                "timestamp": pd.to_datetime(hourly.get("time", [])),
                "temperature_f": hourly.get("temperature_2m", []),
                "humidity_pct": hourly.get("relative_humidity_2m", []),
                "wind_speed_mph": hourly.get("wind_speed_10m", []),
                "precipitation_in": hourly.get("precipitation", []),
                "pressure_hpa": hourly.get("surface_pressure", []),
                "cloud_cover_pct": hourly.get("cloud_cover", []),
            }
        )
        df["source"] = "api"
        return df

    @staticmethod
    def _load_sample_fallback() -> pd.DataFrame:
        """Load the bundled sample JSON when the API is unreachable."""
        sample_path = Path("data/raw/weather_api_sample.json")
        if not sample_path.exists():
            logger.error("Sample fallback file not found at %s", sample_path)
            return pd.DataFrame()

        with open(sample_path, "r", encoding="utf-8") as fh:
            data = json.load(fh)

        hourly = data.get("hourly", {})
        df = pd.DataFrame(
            {
                "timestamp": pd.to_datetime(hourly.get("time", [])),
                "temperature_f": hourly.get("temperature_2m", []),
                "humidity_pct": hourly.get("relative_humidity_2m", []),
                "wind_speed_mph": hourly.get("wind_speed_10m", []),
                "precipitation_in": hourly.get("precipitation", []),
                "pressure_hpa": hourly.get("surface_pressure", []),
                "cloud_cover_pct": hourly.get("cloud_cover", []),
            }
        )
        df["source"] = "api_sample"
        logger.info("Loaded %d rows from sample fallback", len(df))
        return df

    @staticmethod
    def _save_raw_snapshot(data: dict) -> None:
        """Write the raw API response to ``data/raw/`` for auditing."""
        out = Path("data/raw/weather_api_sample.json")
        out.parent.mkdir(parents=True, exist_ok=True)
        with open(out, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2)
        logger.debug("Saved raw API snapshot → %s", out)
