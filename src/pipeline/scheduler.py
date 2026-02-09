"""Lightweight scheduler for recurring pipeline runs."""

from __future__ import annotations

import logging
import time
from typing import Any, Callable

import schedule

logger = logging.getLogger("weather_etl.pipeline")


class PipelineScheduler:
    """Schedule periodic ETL pipeline executions.

    Wraps the ``schedule`` library to provide simple interval-based
    scheduling with configurable run-on-start behaviour.

    Parameters
    ----------
    config : dict
        ``scheduler`` section from *config.yaml*.
    """

    def __init__(self, config: dict[str, Any]) -> None:
        self.enabled: bool = config.get("enabled", False)
        self.interval_minutes: int = config.get("interval_minutes", 60)
        self.run_on_start: bool = config.get("run_on_start", True)
        self._job_fn: Callable[[], Any] | None = None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def register(self, job_fn: Callable[[], Any]) -> None:
        """Register the callable to be invoked on each tick."""
        self._job_fn = job_fn
        schedule.every(self.interval_minutes).minutes.do(self._run_job)
        logger.info(
            "Scheduled pipeline every %d min (run_on_start=%s)",
            self.interval_minutes,
            self.run_on_start,
        )

    def start(self) -> None:
        """Enter the scheduling loop (blocking).

        Call ``stop()`` from another thread or use Ctrl-C to exit.
        """
        if not self.enabled:
            logger.info("Scheduler is disabled — exiting")
            return

        if self._job_fn is None:
            raise RuntimeError("No job registered — call register() first")

        if self.run_on_start:
            logger.info("Running initial job …")
            self._run_job()

        logger.info("Scheduler loop started")
        try:
            while True:
                schedule.run_pending()
                time.sleep(1)
        except KeyboardInterrupt:
            logger.info("Scheduler stopped by user")

    @staticmethod
    def stop() -> None:
        """Clear all scheduled jobs."""
        schedule.clear()
        logger.info("All scheduled jobs cleared")

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _run_job(self) -> None:
        """Execute the registered job with error handling."""
        if self._job_fn is None:
            return
        try:
            logger.info("Scheduler triggering job …")
            self._job_fn()
        except Exception as exc:
            logger.exception("Scheduled job failed: %s", exc)
