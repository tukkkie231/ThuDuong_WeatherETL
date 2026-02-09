#!/usr/bin/env python3
"""WeatherETL — Entry point for the weather data ETL pipeline.

Usage
-----
    python main.py --mode full
    python main.py --mode extract-only
    python main.py --mode transform-only
    python main.py --mode load-only
    python main.py --schedule          # run on a recurring schedule
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml

from src.pipeline.etl_pipeline import ETLPipeline
from src.pipeline.scheduler import PipelineScheduler
from src.pipeline.monitor import PipelineMonitor
from src.utils.logger import setup_logging


def load_config(path: str = "config/config.yaml") -> dict:
    """Load and return the YAML configuration."""
    config_path = Path(path)
    if not config_path.exists():
        print(f"ERROR: Config file not found: {config_path}", file=sys.stderr)
        sys.exit(1)

    with open(config_path, "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        prog="WeatherETL",
        description="Automated ETL pipeline for weather data",
    )
    parser.add_argument(
        "--mode",
        choices=["full", "extract-only", "transform-only", "load-only"],
        default="full",
        help="Pipeline execution mode (default: full)",
    )
    parser.add_argument(
        "--config",
        default="config/config.yaml",
        help="Path to YAML config file (default: config/config.yaml)",
    )
    parser.add_argument(
        "--schedule",
        action="store_true",
        help="Run the pipeline on a recurring schedule",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate configuration and exit without running",
    )
    return parser.parse_args()


def main() -> None:
    """Main entry point."""
    args = parse_args()

    # ---- Setup ----
    setup_logging()
    config = load_config(args.config)

    # ---- Dry run ----
    if args.dry_run:
        print("✓ Configuration loaded successfully")
        print(f"  Pipeline: {config['pipeline']['name']} v{config['pipeline']['version']}")
        print(f"  Mode:     {args.mode}")
        print(f"  Sources:  API ({config['extract']['api']['base_url']}), "
              f"CSV ({config['extract']['csv']['input_path']})")
        sys.exit(0)

    # ---- Build pipeline ----
    pipeline = ETLPipeline(config)
    monitor = PipelineMonitor(config.get("monitoring", {}))

    # ---- Scheduled mode ----
    if args.schedule:
        scheduler = PipelineScheduler(config.get("scheduler", {}))
        scheduler.register(lambda: _run_and_record(pipeline, monitor, args.mode))
        scheduler.start()
        return

    # ---- Single run ----
    _run_and_record(pipeline, monitor, args.mode)


def _run_and_record(pipeline: ETLPipeline, monitor: PipelineMonitor, mode: str) -> None:
    """Execute the pipeline and persist the result to the monitor."""
    result = pipeline.run(mode=mode)
    monitor.record_run(result)

    # Pretty-print summary
    print("\n" + "=" * 50)
    print("  Pipeline Run Summary")
    print("=" * 50)
    for key, value in result.items():
        print(f"  {key:.<30} {value}")
    print("=" * 50 + "\n")


if __name__ == "__main__":
    main()
