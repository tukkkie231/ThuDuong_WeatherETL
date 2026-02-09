# 🌦️ WeatherETL — Automated Weather Data Pipeline

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-pytest-brightgreen.svg)]()

A production-quality **Extract → Transform → Load** pipeline for weather data, built with Python, pandas, and SQLite. Demonstrates data engineering best practices: modular OOP design, data quality validation, configuration-driven architecture, structured logging, and comprehensive testing.

---

## 📐 Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      main.py (CLI)                          │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│                  ETLPipeline Orchestrator                    │
│         Modes: full | extract-only | transform | load       │
└───┬──────────────────┬──────────────────┬───────────────────┘
    │                  │                  │
    ▼                  ▼                  ▼
┌─────────┐    ┌──────────────┐    ┌──────────┐
│ EXTRACT  │    │  TRANSFORM   │    │   LOAD   │
├─────────┤    ├──────────────┤    ├──────────┤
│ REST API │    │ Cleaner      │    │ SQLite   │
│ CSV File │    │ Enricher     │    │ CSV      │
│ (Base)   │    │ Aggregator   │    │ (Base)   │
│          │    │ Validator    │    │          │
└─────────┘    └──────────────┘    └──────────┘
                       │
            ┌──────────┴──────────┐
            │  Logging • Metrics  │
            │  Config  • Monitor  │
            └─────────────────────┘
```

## 🔄 Pipeline Flow

```
Open-Meteo API ──┐                                        ┌──→ SQLite DB
                 ├─→ Extract ─→ Clean ─→ Enrich ─→ Validate ─┤
Historical CSV ──┘                          │              └──→ CSV Export
                                            ▼
                                    Daily / Weekly / Monthly
                                       Aggregations
```

## ✨ Features

| Category | Details |
|----------|---------|
| **Multi-source extraction** | REST API (Open-Meteo, no key required) + CSV with abstract base class pattern |
| **Data cleaning** | Deduplication, type casting, null threshold filtering, outlier removal, gap filling |
| **Data enrichment** | Heat index (Rothfusz), wind chill (NWS), comfort index, season & condition labels |
| **Data quality validation** | Rule-based checks — completeness, freshness, uniqueness, range validation |
| **Aggregations** | Daily, weekly, monthly summaries with mean, min, max, std, count |
| **SQLite loading** | Upsert (INSERT OR REPLACE), batch inserts, automatic schema creation |
| **Pipeline orchestration** | Four run modes, retry logic, metrics tracking |
| **Structured logging** | Console + rotating file handlers, separate error log |
| **Health monitoring** | Run history, quality score trends, failure alerts |
| **Configuration-driven** | All thresholds, paths, and settings in YAML |
| **Unit tests** | pytest suite covering cleaner, enricher, validator, and integration |

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- pip

### Installation

```bash
# Clone the repository
git clone https://github.com/tukkkie231/ThuDuong_WeatherETL.git
cd ThuDuong_WeatherETL

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Run the Pipeline

```bash
# Full ETL pipeline (extract → clean → enrich → validate → load)
python main.py --mode full

# Extract only — pull data and save raw snapshot
python main.py --mode extract-only

# Transform only — clean and enrich existing data
python main.py --mode transform-only

# Load only — push pre-processed data into SQLite
python main.py --mode load-only

# Dry run — validate config without executing
python main.py --dry-run

# Scheduled mode — run pipeline on a recurring interval
python main.py --schedule
```

### Example Output

```
2025-02-01 12:00:00 | INFO     | weather_etl.pipeline | ============================================================
2025-02-01 12:00:00 | INFO     | weather_etl.pipeline | Pipeline started — mode=full
2025-02-01 12:00:00 | INFO     | weather_etl.extract  | Extracting data from Open-Meteo API …
2025-02-01 12:00:01 | INFO     | weather_etl.extract  | Extracted 48 rows from API
2025-02-01 12:00:01 | INFO     | weather_etl.extract  | Extracted 62 rows from CSV
2025-02-01 12:00:01 | INFO     | weather_etl.transform| Cleaning started — 110 rows
2025-02-01 12:00:01 | INFO     | weather_etl.transform| Enrichment started — 108 rows
2025-02-01 12:00:01 | INFO     | weather_etl.transform|   ✓ completeness — Non-null ratio 97.8% (threshold 95%)
2025-02-01 12:00:01 | INFO     | weather_etl.transform|   ✓ freshness — Latest record 2.1 h old (max 48 h)
2025-02-01 12:00:01 | INFO     | weather_etl.transform|   ✓ uniqueness — 0 duplicate timestamps found
2025-02-01 12:00:01 | INFO     | weather_etl.transform| Quality score: 100.0% (5 / 5 checks passed)
2025-02-01 12:00:01 | INFO     | weather_etl.load     | Loaded 108 rows → weather.db.weather_observations

==================================================
  Pipeline Run Summary
==================================================
  status.......................... success
  rows_extracted.................. 108
  rows_loaded_sqlite.............. 108
  quality_score................... 1.0
  runtime_seconds................. 1.24
==================================================
```

## ⚙️ Configuration

All settings are in `config/config.yaml`. Key sections:

```yaml
extract:
  api:
    base_url: "https://api.open-meteo.com/v1/forecast"
    parameters:
      latitude: 38.2527          # Louisville, KY
      longitude: -85.7585

transform:
  cleaning:
    temperature_range: [-60, 135]  # valid °F range
    null_threshold: 0.5            # drop rows >50% null

validation:
  completeness_threshold: 0.95     # 95% non-null required
  freshness_max_hours: 48          # max data age

load:
  sqlite:
    database_path: "data/weather.db"
    batch_size: 500
```

See [docs/architecture.md](docs/architecture.md) for the full architecture overview and [docs/data_dictionary.md](docs/data_dictionary.md) for column definitions.

## 🧪 Testing

```bash
# Run all tests
pytest tests/ -v

# Run with coverage report
pytest tests/ -v --cov=src --cov-report=term-missing

# Run specific test module
pytest tests/test_cleaner.py -v
```

## 📁 Project Structure

```
ThuDuong_WeatherETL/
├── main.py                      # CLI entry point
├── requirements.txt             # Python dependencies
├── setup.py                     # Package configuration
├── config/
│   ├── config.yaml              # Pipeline settings
│   └── logging_config.yaml      # Logging configuration
├── src/
│   ├── extract/                 # Data extraction layer
│   │   ├── base_extractor.py    #   Abstract base class
│   │   ├── api_extractor.py     #   Open-Meteo API
│   │   └── csv_extractor.py     #   CSV file reader
│   ├── transform/               # Data transformation layer
│   │   ├── cleaner.py           #   Nulls, types, outliers
│   │   ├── enricher.py          #   Heat index, wind chill, etc.
│   │   ├── aggregator.py        #   Daily/weekly/monthly stats
│   │   └── validator.py         #   Quality rules & scoring
│   ├── load/                    # Data loading layer
│   │   ├── base_loader.py       #   Abstract base class
│   │   ├── sqlite_loader.py     #   SQLite with upsert
│   │   └── csv_exporter.py      #   CSV file export
│   ├── pipeline/                # Orchestration
│   │   ├── etl_pipeline.py      #   Main pipeline logic
│   │   ├── scheduler.py         #   Recurring schedule
│   │   └── monitor.py           #   Health monitoring
│   └── utils/                   # Shared utilities
│       ├── logger.py            #   Structured logging
│       └── metrics.py           #   Runtime metrics
├── data/
│   ├── raw/                     # Sample input data
│   ├── processed/               # Pipeline output
│   └── schema/                  # SQLite DDL
├── tests/                       # pytest test suite
└── docs/                        # Documentation
```

## 🛠️ Tech Stack

| Technology | Purpose |
|-----------|---------|
| **Python 3.11+** | Core language |
| **pandas** | Data manipulation & aggregation |
| **NumPy** | Numerical computations (heat index, wind chill) |
| **requests** | HTTP client for API extraction |
| **SQLite** | Lightweight relational storage |
| **PyYAML** | Configuration management |
| **schedule** | Task scheduling |
| **pytest** | Testing framework |
| **logging** | Structured logging with rotation |

## 📊 Data Quality

The validator checks every pipeline run against configurable rules:

- **Completeness** — ≥ 95% non-null values
- **Freshness** — data no older than 48 hours
- **Uniqueness** — no duplicate timestamps
- **Range checks** — temperature [-60, 135]°F, humidity [0, 100]%, wind [0, 250] mph

Quality scores are tracked across runs to detect degradation trends.

## 👤 Author

**Thu Duong**
- GitHub: [@tukkkie231](https://github.com/tukkkie231)
- Email: duongtuethu2002@gmail.com

## 📄 License

This project is licensed under the MIT License — see [LICENSE](LICENSE) for details.
