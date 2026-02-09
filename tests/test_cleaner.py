"""Tests for the DataCleaner transform module."""

import numpy as np
import pandas as pd
import pytest

from src.transform.cleaner import DataCleaner

# Default cleaning config matching config.yaml
DEFAULT_CONFIG = {
    "drop_full_duplicates": True,
    "temperature_range": [-60, 135],
    "humidity_range": [0, 100],
    "wind_speed_range": [0, 250],
    "precipitation_range": [0, 30],
    "null_threshold": 0.5,
}


@pytest.fixture
def cleaner() -> DataCleaner:
    return DataCleaner(DEFAULT_CONFIG)


@pytest.fixture
def sample_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "timestamp": pd.date_range("2025-01-01", periods=10, freq="h"),
            "temperature_f": [32.0, 34.5, 36.1, 38.0, 40.2, 42.5, 44.0, 45.8, 43.2, 41.0],
            "humidity_pct": [80, 78, 75, 72, 68, 65, 62, 60, 63, 67],
            "wind_speed_mph": [5.0, 6.2, 7.5, 8.1, 9.0, 10.2, 11.5, 12.0, 10.8, 9.5],
            "precipitation_in": [0.0, 0.0, 0.01, 0.02, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
            "pressure_hpa": [1015.2] * 10,
            "cloud_cover_pct": [50, 45, 40, 35, 30, 25, 20, 25, 30, 35],
            "source": ["test"] * 10,
        }
    )


class TestDropDuplicates:
    def test_removes_exact_duplicates(self, cleaner: DataCleaner) -> None:
        df = pd.DataFrame({"a": [1, 1, 2], "b": [10, 10, 20]})
        result = cleaner._drop_duplicates(df)
        assert len(result) == 2

    def test_keeps_all_when_no_dupes(self, cleaner: DataCleaner, sample_df: pd.DataFrame) -> None:
        result = cleaner._drop_duplicates(sample_df)
        assert len(result) == len(sample_df)


class TestCastTypes:
    def test_converts_strings_to_numeric(self) -> None:
        df = pd.DataFrame(
            {
                "temperature_f": ["32.0", "34.5", "bad"],
                "humidity_pct": ["80", "78", "75"],
            }
        )
        result = DataCleaner._cast_types(df)
        assert result["temperature_f"].dtype == float
        assert pd.isna(result["temperature_f"].iloc[2])

    def test_timestamp_parsing(self) -> None:
        df = pd.DataFrame({"timestamp": ["2025-01-01", "2025-01-02"]})
        result = DataCleaner._cast_types(df)
        assert pd.api.types.is_datetime64_any_dtype(result["timestamp"])


class TestRemoveOutliers:
    def test_replaces_outliers_with_nan(self, cleaner: DataCleaner) -> None:
        df = pd.DataFrame({"temperature_f": [32.0, 150.0, -80.0, 72.0]})
        result = cleaner._remove_outliers(df)
        assert pd.isna(result["temperature_f"].iloc[1])
        assert pd.isna(result["temperature_f"].iloc[2])
        assert result["temperature_f"].iloc[0] == 32.0

    def test_keeps_valid_values(self, cleaner: DataCleaner, sample_df: pd.DataFrame) -> None:
        result = cleaner._remove_outliers(sample_df)
        assert result["temperature_f"].notna().all()


class TestCleanPipeline:
    def test_full_clean_returns_dataframe(
        self, cleaner: DataCleaner, sample_df: pd.DataFrame
    ) -> None:
        result = cleaner.clean(sample_df)
        assert isinstance(result, pd.DataFrame)
        assert len(result) > 0

    def test_clean_resets_index(self, cleaner: DataCleaner, sample_df: pd.DataFrame) -> None:
        result = cleaner.clean(sample_df)
        assert list(result.index) == list(range(len(result)))
