"""Data quality validation — rule-based checks with scoring."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any

import pandas as pd

logger = logging.getLogger("weather_etl.transform")


@dataclass
class ValidationResult:
    """Container for the outcome of a single validation rule."""

    rule_name: str
    passed: bool
    message: str
    details: dict[str, Any] = field(default_factory=dict)


class DataValidator:
    """Run data quality checks and compute an overall quality score.

    Checks performed
    ----------------
    * **Completeness** — fraction of non-null values per column.
    * **Range** — values within configured min/max bounds.
    * **Freshness** — most recent timestamp within an acceptable window.
    * **Uniqueness** — no duplicate timestamps.

    Parameters
    ----------
    config : dict
        ``validation`` section from *config.yaml*.
    """

    def __init__(self, config: dict[str, Any]) -> None:
        self.completeness_threshold: float = config.get("completeness_threshold", 0.95)
        self.freshness_max_hours: int = config.get("freshness_max_hours", 48)
        self.rules: list[dict[str, Any]] = config.get("rules", [])

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def validate(self, df: pd.DataFrame) -> tuple[list[ValidationResult], float]:
        """Run all validation checks.

        Returns
        -------
        results : list[ValidationResult]
            Individual pass / fail results for each rule.
        quality_score : float
            0.0 – 1.0 overall data quality score.
        """
        results: list[ValidationResult] = []

        results.append(self._check_completeness(df))
        results.append(self._check_freshness(df))
        results.append(self._check_uniqueness(df))

        for rule in self.rules:
            results.append(self._check_range(df, rule))

        passed = sum(1 for r in results if r.passed)
        quality_score = round(passed / len(results), 4) if results else 0.0

        for r in results:
            status = "✓" if r.passed else "✗"
            logger.info("  %s %s — %s", status, r.rule_name, r.message)

        logger.info("Quality score: %.1f %% (%d / %d checks passed)",
                     quality_score * 100, passed, len(results))
        return results, quality_score

    # ------------------------------------------------------------------
    # Individual checks
    # ------------------------------------------------------------------

    def _check_completeness(self, df: pd.DataFrame) -> ValidationResult:
        """Verify that non-null ratio exceeds the threshold."""
        ratio = df.notna().mean().mean()
        passed = ratio >= self.completeness_threshold
        return ValidationResult(
            rule_name="completeness",
            passed=passed,
            message=f"Non-null ratio {ratio:.2%} (threshold {self.completeness_threshold:.0%})",
            details={"ratio": round(ratio, 4), "threshold": self.completeness_threshold},
        )

    def _check_freshness(self, df: pd.DataFrame) -> ValidationResult:
        """Check that the newest record is within the freshness window."""
        if "timestamp" not in df.columns or df["timestamp"].dropna().empty:
            return ValidationResult(
                rule_name="freshness",
                passed=False,
                message="No timestamp column or all timestamps null",
            )

        latest = pd.Timestamp(df["timestamp"].max())
        now = pd.Timestamp(datetime.now(tz=timezone.utc)).tz_localize(None)
        age_hours = (now - latest).total_seconds() / 3600
        passed = age_hours <= self.freshness_max_hours
        return ValidationResult(
            rule_name="freshness",
            passed=passed,
            message=f"Latest record {age_hours:.1f} h old (max {self.freshness_max_hours} h)",
            details={"age_hours": round(age_hours, 1), "max_hours": self.freshness_max_hours},
        )

    @staticmethod
    def _check_uniqueness(df: pd.DataFrame) -> ValidationResult:
        """Ensure no duplicate timestamps exist."""
        if "timestamp" not in df.columns:
            return ValidationResult(
                rule_name="uniqueness",
                passed=True,
                message="No timestamp column — skipped",
            )
        n_dupes = df["timestamp"].duplicated().sum()
        passed = n_dupes == 0
        return ValidationResult(
            rule_name="uniqueness",
            passed=passed,
            message=f"{n_dupes} duplicate timestamps found",
            details={"duplicates": int(n_dupes)},
        )

    @staticmethod
    def _check_range(df: pd.DataFrame, rule: dict[str, Any]) -> ValidationResult:
        """Validate that a column's values fall within [min, max]."""
        col = rule["column"]
        lo, hi = rule.get("min", float("-inf")), rule.get("max", float("inf"))
        name = rule.get("name", f"range_{col}")

        if col not in df.columns:
            return ValidationResult(
                rule_name=name,
                passed=False,
                message=f"Column '{col}' not found",
            )

        series = df[col].dropna()
        out_of_range = ~series.between(lo, hi)
        n_violations = int(out_of_range.sum())
        passed = n_violations == 0
        return ValidationResult(
            rule_name=name,
            passed=passed,
            message=f"{n_violations} values outside [{lo}, {hi}]",
            details={"violations": n_violations, "min": lo, "max": hi},
        )
