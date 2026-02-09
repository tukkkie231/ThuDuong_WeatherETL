"""Tests for the DataEnricher transform module."""

import numpy as np
import pandas as pd
import pytest

from src.transform.enricher import DataEnricher

DEFAULT_CONFIG = {
    "compute_heat_index": True,
    "compute_wind_chill": True,
    "compute_comfort_index": True,
    "classify_season": True,
    "classify_conditions": True,
}


@pytest.fixture
def enricher() -> DataEnricher:
    return DataEnricher(DEFAULT_CONFIG)


@pytest.fixture
def sample_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "timestamp": pd.to_datetime(
                ["2025-01-15 12:00", "2025-07-15 14:00", "2025-04-10 08:00", "2025-10-20 18:00"]
            ),
            "temperature_f": [28.0, 95.0, 65.0, 50.0],
            "humidity_pct": [75.0, 70.0, 55.0, 60.0],
            "wind_speed_mph": [15.0, 5.0, 8.0, 12.0],
            "precipitation_in": [0.0, 0.0, 0.15, 0.0],
            "cloud_cover_pct": [30, 10, 85, 50],
        }
    )


class TestHeatIndex:
    def test_applies_when_hot_and_humid(self, enricher: DataEnricher) -> None:
        df = pd.DataFrame(
            {
                "temperature_f": [95.0],
                "humidity_pct": [70.0],
                "wind_speed_mph": [5.0],
                "precipitation_in": [0.0],
                "cloud_cover_pct": [10],
                "timestamp": pd.to_datetime(["2025-07-15"]),
            }
        )
        result = enricher._add_heat_index(df)
        assert not pd.isna(result["heat_index_f"].iloc[0])
        assert result["heat_index_f"].iloc[0] > 95  # heat index > actual temp

    def test_nan_when_cool(self, enricher: DataEnricher) -> None:
        df = pd.DataFrame(
            {
                "temperature_f": [60.0],
                "humidity_pct": [50.0],
            }
        )
        result = enricher._add_heat_index(df)
        assert pd.isna(result["heat_index_f"].iloc[0])


class TestWindChill:
    def test_applies_when_cold_and_windy(self, enricher: DataEnricher) -> None:
        df = pd.DataFrame(
            {
                "temperature_f": [28.0],
                "wind_speed_mph": [15.0],
            }
        )
        result = enricher._add_wind_chill(df)
        assert not pd.isna(result["wind_chill_f"].iloc[0])
        assert result["wind_chill_f"].iloc[0] < 28  # wind chill < actual temp

    def test_nan_when_warm(self, enricher: DataEnricher) -> None:
        df = pd.DataFrame(
            {
                "temperature_f": [70.0],
                "wind_speed_mph": [10.0],
            }
        )
        result = enricher._add_wind_chill(df)
        assert pd.isna(result["wind_chill_f"].iloc[0])


class TestSeason:
    def test_winter_classification(self, enricher: DataEnricher) -> None:
        df = pd.DataFrame({"timestamp": pd.to_datetime(["2025-01-15"])})
        result = enricher._add_season(df)
        assert result["season"].iloc[0] == "winter"

    def test_summer_classification(self, enricher: DataEnricher) -> None:
        df = pd.DataFrame({"timestamp": pd.to_datetime(["2025-07-15"])})
        result = enricher._add_season(df)
        assert result["season"].iloc[0] == "summer"

    def test_all_seasons(self, enricher: DataEnricher, sample_df: pd.DataFrame) -> None:
        result = enricher._add_season(sample_df)
        seasons = set(result["season"].unique())
        assert "winter" in seasons
        assert "summer" in seasons
        assert "spring" in seasons
        assert "autumn" in seasons


class TestConditionLabel:
    def test_rainy_when_precipitation(self, enricher: DataEnricher) -> None:
        df = pd.DataFrame({"precipitation_in": [0.5], "cloud_cover_pct": [90]})
        result = enricher._add_condition_label(df)
        assert result["condition"].iloc[0] == "rainy"

    def test_clear_when_low_cloud(self, enricher: DataEnricher) -> None:
        df = pd.DataFrame({"precipitation_in": [0.0], "cloud_cover_pct": [10]})
        result = enricher._add_condition_label(df)
        assert result["condition"].iloc[0] == "clear"


class TestFullEnrichment:
    def test_adds_all_columns(self, enricher: DataEnricher, sample_df: pd.DataFrame) -> None:
        result = enricher.enrich(sample_df)
        expected_cols = {"heat_index_f", "wind_chill_f", "comfort_index", "season", "condition"}
        assert expected_cols.issubset(set(result.columns))

    def test_comfort_index_in_range(self, enricher: DataEnricher, sample_df: pd.DataFrame) -> None:
        result = enricher.enrich(sample_df)
        assert (result["comfort_index"] >= 0).all()
        assert (result["comfort_index"] <= 100).all()
