"""Pipeline metrics tracking — rows, errors, runtime, quality."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from typing import Any

logger = logging.getLogger("weather_etl.pipeline")


@dataclass
class RunMetrics:
    """Metrics for a single pipeline run."""

    mode: str = ""
    start_time: float = 0.0
    end_time: float = 0.0
    rows_by_source: dict[str, int] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)
    quality_score: float | None = None

    @property
    def runtime_seconds(self) -> float:
        return round(self.end_time - self.start_time, 2)

    @property
    def total_rows(self) -> int:
        return sum(self.rows_by_source.values())


class MetricsTracker:
    """Collect and expose pipeline execution metrics.

    Designed to be attached to a pipeline run; call ``start_run`` /
    ``end_run`` around the execution and use the helper methods in
    between.

    Parameters
    ----------
    config : dict
        ``monitoring`` section from *config.yaml*.
    """

    def __init__(self, config: dict[str, Any]) -> None:
        self.config = config
        self._current: RunMetrics | None = None
        self._history: list[RunMetrics] = []

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def start_run(self, mode: str) -> None:
        """Begin tracking a new pipeline run."""
        self._current = RunMetrics(mode=mode, start_time=time.time())
        logger.debug("Metrics tracking started for mode=%s", mode)

    def end_run(self, result: dict[str, Any]) -> None:
        """Finalise the current run metrics."""
        if self._current is None:
            return
        self._current.end_time = time.time()
        self._history.append(self._current)

        logger.info(
            "Run metrics: %d rows | %.2f s | quality=%.2f | errors=%d",
            self._current.total_rows,
            self._current.runtime_seconds,
            self._current.quality_score or 0,
            len(self._current.errors),
        )
        self._current = None

    # ------------------------------------------------------------------
    # Recording helpers
    # ------------------------------------------------------------------

    def record_rows(self, source: str, count: int) -> None:
        """Record how many rows were extracted from a source."""
        if self._current:
            self._current.rows_by_source[source] = count

    def record_error(self, error: str) -> None:
        """Record an error that occurred during the run."""
        if self._current:
            self._current.errors.append(error)

    def record_quality_score(self, score: float) -> None:
        """Record the data quality score for the current run."""
        if self._current:
            self._current.quality_score = score

    # ------------------------------------------------------------------
    # Query
    # ------------------------------------------------------------------

    def get_current(self) -> RunMetrics | None:
        """Return the in-progress run metrics, or ``None``."""
        return self._current

    def get_history(self) -> list[RunMetrics]:
        """Return all completed run metrics."""
        return list(self._history)
