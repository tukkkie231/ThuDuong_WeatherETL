"""Structured logging setup using YAML configuration."""

from __future__ import annotations

import logging
import logging.config
from pathlib import Path
from typing import Any

import yaml


def setup_logging(config_path: str = "config/logging_config.yaml") -> None:
    """Initialise the logging subsystem from a YAML config file.

    Creates the ``logs/`` directory if it doesn't exist so that
    ``RotatingFileHandler`` targets are valid on first run.

    Parameters
    ----------
    config_path : str
        Path to the YAML logging configuration file.
    """
    # Ensure log directory exists
    Path("logs").mkdir(exist_ok=True)

    path = Path(config_path)
    if path.exists():
        with open(path, "r", encoding="utf-8") as fh:
            config: dict[str, Any] = yaml.safe_load(fh)
        logging.config.dictConfig(config)
    else:
        # Fallback to basic config
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        )
        logging.getLogger("weather_etl").warning(
            "Logging config not found at %s — using defaults", config_path
        )


def get_logger(name: str) -> logging.Logger:
    """Convenience wrapper to get a namespaced logger.

    Parameters
    ----------
    name : str
        Dot-delimited logger name (e.g. ``"weather_etl.extract"``).

    Returns
    -------
    logging.Logger
    """
    return logging.getLogger(name)
