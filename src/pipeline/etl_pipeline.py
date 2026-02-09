"""Main ETL pipeline orchestrator — wires extract → transform → load."""

from __future__ import annotations

import logging
import time
from typing import Any

import pandas as pd

from src.extract.api_extractor import APIExtractor
from src.extract.csv_extractor import CSVExtractor
from src.transform.cleaner import DataCleaner
from src.transform.enricher import DataEnricher
from src.transform.aggregator import DataAggregator
from src.transform.validator import DataValidator
from src.load.sqlite_loader import SQLiteLoader
from src.load.csv_exporter import CSVExporter
from src.utils.metrics import MetricsTracker

logger = logging.getLogger("weather_etl.pipeline")


class ETLPipeline:
    """Orchestrate the full Extract → Transform → Load workflow.

    Supports four run modes:

    * ``full`` — extract, transform, validate, aggregate, and load.
    * ``extract-only`` — pull raw data, save snapshot, then stop.
    * ``transform-only`` — clean + enrich a previously-extracted file.
    * ``load-only`` — load pre-processed CSV into SQLite.

    Parameters
    ----------
    config : dict
        Full parsed config dict (from *config.yaml*).
    """

    VALID_MODES = {"full", "extract-only", "transform-only", "load-only"}

    def __init__(self, config: dict[str, Any]) -> None:
        self.config = config
        self.metrics = MetricsTracker(config.get("monitoring", {}))

        # --- Extractors ---
        self.api_extractor = APIExtractor(config["extract"]["api"])
        self.csv_extractor = CSVExtractor(config["extract"]["csv"])

        # --- Transformers ---
        self.cleaner = DataCleaner(config["transform"]["cleaning"])
        self.enricher = DataEnricher(config["transform"]["enrichment"])
        self.aggregator = DataAggregator(config["transform"]["aggregation"])
        self.validator = DataValidator(config["validation"])

        # --- Loaders ---
        self.sqlite_loader = SQLiteLoader(config["load"]["sqlite"])
        self.csv_exporter = CSVExporter(config["load"]["csv_export"])

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def run(self, mode: str = "full") -> dict[str, Any]:
        """Execute the pipeline in the specified *mode*.

        Returns
        -------
        dict
            Summary with keys: ``status``, ``rows_processed``,
            ``quality_score``, ``runtime_seconds``, ``errors``.
        """
        if mode not in self.VALID_MODES:
            raise ValueError(f"Unknown mode '{mode}'. Choose from {self.VALID_MODES}")

        logger.info("=" * 60)
        logger.info("Pipeline started — mode=%s", mode)
        logger.info("=" * 60)

        start = time.time()
        self.metrics.start_run(mode)

        try:
            if mode == "full":
                result = self._run_full()
            elif mode == "extract-only":
                result = self._run_extract_only()
            elif mode == "transform-only":
                result = self._run_transform_only()
            elif mode == "load-only":
                result = self._run_load_only()
            else:
                result = {}

            result["status"] = "success"
        except Exception as exc:
            logger.exception("Pipeline failed: %s", exc)
            result = {"status": "failed", "error": str(exc)}
            self.metrics.record_error(str(exc))

        elapsed = round(time.time() - start, 2)
        result["runtime_seconds"] = elapsed
        self.metrics.end_run(result)

        logger.info("Pipeline finished — %s in %.2f s", result["status"], elapsed)
        logger.info("=" * 60)
        return result

    # ------------------------------------------------------------------
    # Mode implementations
    # ------------------------------------------------------------------

    def _run_full(self) -> dict[str, Any]:
        """Full ETL: extract → clean → enrich → validate → aggregate → load."""
        # ---- Extract ----
        df = self._extract()

        # ---- Transform ----
        df = self.cleaner.clean(df)
        df = self.enricher.enrich(df)

        # ---- Validate ----
        results, quality_score = self.validator.validate(df)
        self.metrics.record_quality_score(quality_score)

        # ---- Aggregate ----
        aggregations = self.aggregator.aggregate(df)

        # ---- Load ----
        rows_sqlite = self.sqlite_loader.load(df)
        self.sqlite_loader.load_aggregations(aggregations)
        rows_csv = self.csv_exporter.load(df)

        return {
            "rows_extracted": len(df),
            "rows_loaded_sqlite": rows_sqlite,
            "rows_exported_csv": rows_csv,
            "quality_score": quality_score,
            "validation_checks": len(results),
            "validation_passed": sum(1 for r in results if r.passed),
            "aggregation_periods": list(aggregations.keys()),
        }

    def _run_extract_only(self) -> dict[str, Any]:
        df = self._extract()
        self.csv_exporter.load(df)
        return {"rows_extracted": len(df)}

    def _run_transform_only(self) -> dict[str, Any]:
        df = self.csv_extractor.extract()
        df = self.cleaner.clean(df)
        df = self.enricher.enrich(df)
        results, quality_score = self.validator.validate(df)
        self.csv_exporter.load(df)
        return {"rows_transformed": len(df), "quality_score": quality_score}

    def _run_load_only(self) -> dict[str, Any]:
        df = self.csv_extractor.extract()
        rows = self.sqlite_loader.load(df)
        return {"rows_loaded": rows}

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _extract(self) -> pd.DataFrame:
        """Pull from both sources and concatenate."""
        frames: list[pd.DataFrame] = []

        # API source
        if self.api_extractor.validate_source():
            api_df = self.api_extractor.extract()
            frames.append(api_df)
            self.metrics.record_rows("api", len(api_df))
        else:
            logger.warning("API source unavailable — skipping")

        # CSV source
        if self.csv_extractor.validate_source():
            csv_df = self.csv_extractor.extract()
            frames.append(csv_df)
            self.metrics.record_rows("csv", len(csv_df))
        else:
            logger.warning("CSV source unavailable — skipping")

        if not frames:
            logger.error("No data extracted from any source")
            return pd.DataFrame()

        combined = pd.concat(frames, ignore_index=True)
        logger.info("Combined extraction: %d total rows", len(combined))
        return combined
