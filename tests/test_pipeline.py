"""Integration tests for the ETL pipeline orchestrator."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Any

import pandas as pd
import pytest
import yaml

from src.pipeline.etl_pipeline import ETLPipeline


@pytest.fixture
def pipeline_config(tmp_path: Path) -> dict[str, Any]:
    """Build a config dict pointing to temp directories."""
    db_path = str(tmp_path / "test.db")
    output_dir = str(tmp_path / "processed")
    schema_path = str(Path("data/schema/create_tables.sql").resolve())

    return {
        "pipeline": {"name": "test", "version": "1.0.0", "retry_attempts": 1},
        "extract": {
            "api": {
                "base_url": "https://api.open-meteo.com/v1/forecast",
                "parameters": {
                    "latitude": 38.25,
                    "longitude": -85.75,
                    "hourly": "temperature_2m,relative_humidity_2m,wind_speed_10m,precipitation,surface_pressure,cloud_cover",
                    "temperature_unit": "fahrenheit",
                    "wind_speed_unit": "mph",
                    "precipitation_unit": "inch",
                    "past_days": 1,
                    "forecast_days": 1,
                },
                "timeout_seconds": 10,
            },
            "csv": {
                "input_path": "data/raw/historical_weather.csv",
                "encoding": "utf-8",
                "delimiter": ",",
            },
        },
        "transform": {
            "cleaning": {
                "drop_full_duplicates": True,
                "temperature_range": [-60, 135],
                "humidity_range": [0, 100],
                "wind_speed_range": [0, 250],
                "precipitation_range": [0, 30],
                "null_threshold": 0.5,
            },
            "enrichment": {
                "compute_heat_index": True,
                "compute_wind_chill": True,
                "compute_comfort_index": True,
                "classify_season": True,
                "classify_conditions": True,
            },
            "aggregation": {
                "periods": ["daily"],
                "statistics": ["mean", "min", "max"],
            },
        },
        "validation": {
            "completeness_threshold": 0.8,
            "freshness_max_hours": 8760,  # 1 year — generous for tests
            "rules": [
                {"name": "temp", "column": "temperature_f", "min": -60, "max": 135},
            ],
        },
        "load": {
            "sqlite": {
                "database_path": db_path,
                "batch_size": 100,
                "create_schema": True,
                "schema_path": schema_path,
            },
            "csv_export": {
                "output_dir": output_dir,
                "filename_template": "test_{date}.csv",
            },
        },
        "monitoring": {
            "metrics_file": str(tmp_path / "metrics.json"),
        },
    }


@pytest.fixture
def pipeline(pipeline_config: dict[str, Any]) -> ETLPipeline:
    return ETLPipeline(pipeline_config)


class TestPipelineInit:
    def test_creates_pipeline(self, pipeline: ETLPipeline) -> None:
        assert pipeline is not None
        assert pipeline.api_extractor is not None
        assert pipeline.csv_extractor is not None

    def test_invalid_mode_raises(self, pipeline: ETLPipeline) -> None:
        with pytest.raises(ValueError, match="Unknown mode"):
            pipeline.run(mode="invalid")


class TestExtractOnly:
    def test_extract_only_returns_rows(self, pipeline: ETLPipeline) -> None:
        result = pipeline.run(mode="extract-only")
        assert result["status"] == "success"
        assert result["rows_extracted"] > 0


class TestFullPipeline:
    def test_full_run_success(self, pipeline: ETLPipeline) -> None:
        result = pipeline.run(mode="full")
        assert result["status"] == "success"
        assert "quality_score" in result
        assert result["rows_loaded_sqlite"] > 0

    def test_full_run_creates_db(
        self, pipeline: ETLPipeline, pipeline_config: dict[str, Any]
    ) -> None:
        pipeline.run(mode="full")
        db_path = Path(pipeline_config["load"]["sqlite"]["database_path"])
        assert db_path.exists()
