# Architecture Overview

## System Design

WeatherETL follows a modular **Extract → Transform → Load** architecture with clean separation of concerns. Each layer is encapsulated behind abstract base classes, making it easy to add new data sources or destinations.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                        main.py (CLI)                            │
│                   Parse args → Load config                      │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                    ETLPipeline Orchestrator                      │
│              (src/pipeline/etl_pipeline.py)                      │
│                                                                 │
│   Modes: full | extract-only | transform-only | load-only       │
│   Features: retry logic, metrics tracking, error handling       │
└───┬──────────────────┬──────────────────┬───────────────────────┘
    │                  │                  │
    ▼                  ▼                  ▼
┌─────────┐    ┌──────────────┐    ┌──────────┐
│ EXTRACT  │    │  TRANSFORM   │    │   LOAD   │
├─────────┤    ├──────────────┤    ├──────────┤
│ API     │    │ Cleaner      │    │ SQLite   │
│ CSV     │    │ Enricher     │    │ CSV      │
│ (Base)  │    │ Aggregator   │    │ (Base)   │
│         │    │ Validator    │    │          │
└─────────┘    └──────────────┘    └──────────┘

    │                  │                  │
    └──────────────────┴──────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Shared Utilities                           │
│              Logger  •  Metrics  •  Config (YAML)               │
└─────────────────────────────────────────────────────────────────┘
```

## Layer Responsibilities

### Extract Layer
- **BaseExtractor** — Abstract interface with `extract()` and `validate_source()`
- **APIExtractor** — Pulls hourly data from the Open-Meteo API (no key needed)
- **CSVExtractor** — Reads historical weather data from CSV files

### Transform Layer
- **DataCleaner** — Deduplication, type casting, null handling, outlier removal
- **DataEnricher** — Computes heat index, wind chill, comfort index, season, condition
- **DataAggregator** — Daily/weekly/monthly statistical summaries
- **DataValidator** — Rule-based quality checks (completeness, freshness, range, uniqueness)

### Load Layer
- **BaseLoader** — Abstract interface with `load()` and `validate_target()`
- **SQLiteLoader** — Upsert logic, batch inserts, automatic schema management
- **CSVExporter** — Timestamped CSV output for downstream use

### Pipeline Layer
- **ETLPipeline** — Orchestrates all stages; supports four run modes
- **PipelineScheduler** — Interval-based scheduling with run-on-start support
- **PipelineMonitor** — Tracks run history, quality trends, and emits alerts

## Design Patterns
- **Abstract Base Class** — Extractors and loaders implement a common interface
- **Strategy Pattern** — Cleaning/enrichment steps are independently configurable
- **Configuration-Driven** — All thresholds, ranges, and paths in YAML
- **Structured Logging** — Separate console + file handlers with rotation

## Data Flow

```
Open-Meteo API ──┐
                 ├──→ Raw DataFrame ──→ Clean ──→ Enrich ──→ Validate
Historical CSV ──┘                                              │
                                                                ▼
                                                          Quality Score
                                                                │
                                         ┌──────────────────────┤
                                         ▼                      ▼
                                    SQLite DB            CSV Export
                                  (observations          (timestamped
                                   + aggregates)          flat files)
```
