# Data Dictionary

## Raw / Cleaned Observations — `weather_observations`

| Column              | Type     | Unit   | Description                                          |
|---------------------|----------|--------|------------------------------------------------------|
| `timestamp`         | datetime | —      | UTC observation time (hourly)                        |
| `temperature_f`     | float    | °F     | Air temperature at 2 m above ground                  |
| `humidity_pct`      | float    | %      | Relative humidity at 2 m above ground                |
| `wind_speed_mph`    | float    | mph    | Wind speed at 10 m above ground                      |
| `precipitation_in`  | float    | inch   | Precipitation total for the hour                     |
| `pressure_hpa`      | float    | hPa    | Surface atmospheric pressure                         |
| `cloud_cover_pct`   | float    | %      | Total cloud cover (0 = clear, 100 = overcast)        |
| `source`            | string   | —      | Data source label (`api`, `csv`, `api_sample`)       |

## Enriched Columns (derived)

| Column              | Type     | Unit   | Description                                          |
|---------------------|----------|--------|------------------------------------------------------|
| `heat_index_f`      | float    | °F     | Perceived temperature (hot + humid conditions)       |
| `wind_chill_f`      | float    | °F     | Perceived temperature (cold + windy conditions)      |
| `comfort_index`     | float    | 0-100  | Composite comfort score (100 = ideal)                |
| `season`            | string   | —      | Meteorological season (`spring`/`summer`/`autumn`/`winter`) |
| `condition`         | string   | —      | Weather condition (`clear`/`partly_cloudy`/`overcast`/`rainy`) |

## Aggregation Tables

Daily, weekly, and monthly tables share the same schema. Each metric column is expanded with statistical suffixes:

| Suffix    | Description                |
|-----------|----------------------------|
| `_mean`   | Arithmetic mean            |
| `_min`    | Minimum value              |
| `_max`    | Maximum value              |
| `_std`    | Standard deviation         |
| `_count`  | Number of observations     |

**Example:** `temperature_f_mean`, `temperature_f_min`, `temperature_f_max`, `temperature_f_std`, `temperature_f_count`

## Pipeline Runs — `pipeline_runs`

| Column            | Type    | Description                            |
|-------------------|---------|----------------------------------------|
| `run_id`          | integer | Auto-incrementing primary key          |
| `started_at`      | text    | ISO 8601 timestamp of run start        |
| `finished_at`     | text    | ISO 8601 timestamp of run end          |
| `mode`            | text    | Execution mode (full, extract-only, …) |
| `status`          | text    | Outcome (`success` or `failed`)        |
| `rows_processed`  | integer | Total rows processed                   |
| `quality_score`   | real    | Data quality score (0.0 – 1.0)         |
| `runtime_seconds` | real    | Wall-clock runtime                     |
| `error_message`   | text    | Error details (if failed)              |

## Validation Rules

| Rule Name          | Column           | Check                    | Threshold           |
|--------------------|------------------|--------------------------|---------------------|
| `completeness`     | (all)            | Non-null ratio           | ≥ 95 %              |
| `freshness`        | `timestamp`      | Age of newest record     | ≤ 48 hours          |
| `uniqueness`       | `timestamp`      | No duplicates            | 0 duplicates        |
| `temperature_range`| `temperature_f`  | Range check              | [-60, 135] °F       |
| `humidity_range`   | `humidity_pct`   | Range check              | [0, 100] %          |
| `wind_speed_range` | `wind_speed_mph` | Range check              | [0, 250] mph        |
