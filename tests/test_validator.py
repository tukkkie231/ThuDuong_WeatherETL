"""Tests for the DataValidator transform module."""

import pandas as pd
import pytest

from src.transform.validator import DataValidator, ValidationResult

DEFAULT_CONFIG = {
    "completeness_threshold": 0.95,
    "freshness_max_hours": 48,
    "rules": [
        {"name": "temperature_range", "column": "temperature_f", "min": -60, "max": 135},
        {"name": "humidity_range", "column": "humidity_pct", "min": 0, "max": 100},
    ],
}


@pytest.fixture
def validator() -> DataValidator:
    return DataValidator(DEFAULT_CONFIG)


@pytest.fixture
def clean_df() -> pd.DataFrame:
    """A DataFrame that should pass all checks."""
    return pd.DataFrame(
        {
            "timestamp": pd.date_range("2025-02-08", periods=24, freq="h"),
            "temperature_f": [35.0 + i * 0.5 for i in range(24)],
            "humidity_pct": [70.0 - i * 0.5 for i in range(24)],
            "wind_speed_mph": [10.0] * 24,
            "precipitation_in": [0.0] * 24,
        }
    )


@pytest.fixture
def dirty_df() -> pd.DataFrame:
    """A DataFrame with quality issues."""
    df = pd.DataFrame(
        {
            "timestamp": pd.date_range("2025-01-01", periods=10, freq="h"),
            "temperature_f": [32.0, 34.5, None, None, None, None, None, None, 200.0, -100.0],
            "humidity_pct": [80, None, None, None, None, None, None, None, 150, -10],
        }
    )
    return df


class TestCompleteness:
    def test_passes_when_complete(self, validator: DataValidator, clean_df: pd.DataFrame) -> None:
        result = validator._check_completeness(clean_df)
        assert result.passed == True

    def test_fails_when_many_nulls(self, validator: DataValidator, dirty_df: pd.DataFrame) -> None:
        result = validator._check_completeness(dirty_df)
        assert result.passed == False


class TestFreshness:
    def test_passes_when_recent(self, validator: DataValidator) -> None:
        df = pd.DataFrame({"timestamp": [pd.Timestamp.now()]})
        result = validator._check_freshness(df)
        assert result.passed is True

    def test_fails_when_old(self, validator: DataValidator) -> None:
        df = pd.DataFrame({"timestamp": [pd.Timestamp("2020-01-01")]})
        result = validator._check_freshness(df)
        assert result.passed is False

    def test_fails_without_timestamp(self, validator: DataValidator) -> None:
        df = pd.DataFrame({"value": [1, 2, 3]})
        result = validator._check_freshness(df)
        assert result.passed is False


class TestUniqueness:
    def test_passes_with_unique_timestamps(self, validator: DataValidator) -> None:
        df = pd.DataFrame({"timestamp": pd.date_range("2025-01-01", periods=5, freq="h")})
        result = validator._check_uniqueness(df)
        assert result.passed == True

    def test_fails_with_duplicates(self, validator: DataValidator) -> None:
        df = pd.DataFrame(
            {"timestamp": ["2025-01-01", "2025-01-01", "2025-01-02"]}
        )
        result = validator._check_uniqueness(df)
        assert result.passed == False
        assert result.details["duplicates"] == 1


class TestRangeCheck:
    def test_passes_within_range(self, validator: DataValidator) -> None:
        df = pd.DataFrame({"temperature_f": [32.0, 72.0, 100.0]})
        rule = {"name": "temp", "column": "temperature_f", "min": -60, "max": 135}
        result = validator._check_range(df, rule)
        assert result.passed is True

    def test_fails_outside_range(self, validator: DataValidator) -> None:
        df = pd.DataFrame({"temperature_f": [32.0, 200.0]})
        rule = {"name": "temp", "column": "temperature_f", "min": -60, "max": 135}
        result = validator._check_range(df, rule)
        assert result.passed is False
        assert result.details["violations"] == 1


class TestFullValidation:
    def test_returns_score_and_results(
        self, validator: DataValidator, clean_df: pd.DataFrame
    ) -> None:
        results, score = validator.validate(clean_df)
        assert isinstance(results, list)
        assert all(isinstance(r, ValidationResult) for r in results)
        assert 0.0 <= score <= 1.0

    def test_clean_data_high_score(
        self, validator: DataValidator, clean_df: pd.DataFrame
    ) -> None:
        _, score = validator.validate(clean_df)
        assert score >= 0.8
