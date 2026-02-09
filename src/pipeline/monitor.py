"""Pipeline health monitoring and alerting."""

from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any

logger = logging.getLogger("weather_etl.pipeline")


class PipelineMonitor:
    """Track pipeline health, emit alerts, and persist run history.

    Parameters
    ----------
    config : dict
        ``monitoring`` section from *config.yaml*.
    """

    def __init__(self, config: dict[str, Any]) -> None:
        self.metrics_file = Path(config.get("metrics_file", "data/pipeline_metrics.json"))
        self.alert_on_failure: bool = config.get("alert_on_failure", True)
        self.quality_threshold: float = config.get("quality_score_threshold", 0.8)
        self._history: list[dict[str, Any]] = self._load_history()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def record_run(self, result: dict[str, Any]) -> None:
        """Append a pipeline run result to the history file."""
        entry = {
            "timestamp": datetime.now().isoformat(),
            **result,
        }
        self._history.append(entry)
        self._save_history()
        logger.info("Run recorded — total history: %d entries", len(self._history))

        # Alerting
        if self.alert_on_failure and result.get("status") == "failed":
            self._alert(f"Pipeline FAILED: {result.get('error', 'unknown')}")

        quality = result.get("quality_score", 1.0)
        if quality < self.quality_threshold:
            self._alert(
                f"Data quality below threshold: {quality:.1%} < {self.quality_threshold:.0%}"
            )

    def get_summary(self) -> dict[str, Any]:
        """Return an overview of pipeline health.

        Returns
        -------
        dict
            Keys: ``total_runs``, ``successful``, ``failed``,
            ``avg_runtime``, ``avg_quality``, ``last_run``.
        """
        if not self._history:
            return {"total_runs": 0}

        successful = [h for h in self._history if h.get("status") == "success"]
        failed = [h for h in self._history if h.get("status") == "failed"]

        runtimes = [h["runtime_seconds"] for h in self._history if "runtime_seconds" in h]
        qualities = [h["quality_score"] for h in self._history if "quality_score" in h]

        return {
            "total_runs": len(self._history),
            "successful": len(successful),
            "failed": len(failed),
            "success_rate": round(len(successful) / len(self._history), 2),
            "avg_runtime_seconds": round(sum(runtimes) / len(runtimes), 2) if runtimes else None,
            "avg_quality_score": round(sum(qualities) / len(qualities), 4) if qualities else None,
            "last_run": self._history[-1],
        }

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _load_history(self) -> list[dict[str, Any]]:
        if self.metrics_file.exists():
            try:
                return json.loads(self.metrics_file.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                return []
        return []

    def _save_history(self) -> None:
        self.metrics_file.parent.mkdir(parents=True, exist_ok=True)
        self.metrics_file.write_text(
            json.dumps(self._history, indent=2, default=str),
            encoding="utf-8",
        )

    @staticmethod
    def _alert(message: str) -> None:
        """Emit an alert (log-based for now; extend to email/Slack)."""
        logger.warning("🚨 ALERT: %s", message)
