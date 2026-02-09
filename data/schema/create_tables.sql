-- ============================================================
-- WeatherETL Database Schema
-- SQLite DDL — idempotent (IF NOT EXISTS)
-- ============================================================

-- ---- Raw / cleaned observations ----
CREATE TABLE IF NOT EXISTS weather_observations (
    timestamp           TEXT    PRIMARY KEY,
    temperature_f       REAL,
    humidity_pct        REAL,
    wind_speed_mph      REAL,
    precipitation_in    REAL,
    pressure_hpa        REAL,
    cloud_cover_pct     REAL,
    source              TEXT,
    heat_index_f        REAL,
    wind_chill_f        REAL,
    comfort_index       REAL,
    season              TEXT,
    condition           TEXT,
    loaded_at           TEXT    DEFAULT (datetime('now'))
);

-- ---- Daily aggregation ----
CREATE TABLE IF NOT EXISTS weather_daily (
    timestamp                   TEXT    PRIMARY KEY,
    period                      TEXT,
    temperature_f_mean          REAL,
    temperature_f_min           REAL,
    temperature_f_max           REAL,
    temperature_f_std           REAL,
    temperature_f_count         INTEGER,
    humidity_pct_mean           REAL,
    humidity_pct_min            REAL,
    humidity_pct_max            REAL,
    humidity_pct_std            REAL,
    humidity_pct_count          INTEGER,
    wind_speed_mph_mean         REAL,
    wind_speed_mph_min          REAL,
    wind_speed_mph_max          REAL,
    wind_speed_mph_std          REAL,
    wind_speed_mph_count        INTEGER,
    precipitation_in_mean       REAL,
    precipitation_in_min        REAL,
    precipitation_in_max        REAL,
    precipitation_in_std        REAL,
    precipitation_in_count      INTEGER,
    pressure_hpa_mean           REAL,
    pressure_hpa_min            REAL,
    pressure_hpa_max            REAL,
    pressure_hpa_std            REAL,
    pressure_hpa_count          INTEGER,
    cloud_cover_pct_mean        REAL,
    cloud_cover_pct_min         REAL,
    cloud_cover_pct_max         REAL,
    cloud_cover_pct_std         REAL,
    cloud_cover_pct_count       INTEGER,
    comfort_index_mean          REAL,
    comfort_index_min           REAL,
    comfort_index_max           REAL,
    comfort_index_std           REAL,
    comfort_index_count         INTEGER,
    loaded_at                   TEXT    DEFAULT (datetime('now'))
);

-- ---- Weekly aggregation ----
CREATE TABLE IF NOT EXISTS weather_weekly (
    timestamp                   TEXT    PRIMARY KEY,
    period                      TEXT,
    temperature_f_mean          REAL,
    temperature_f_min           REAL,
    temperature_f_max           REAL,
    temperature_f_std           REAL,
    temperature_f_count         INTEGER,
    humidity_pct_mean           REAL,
    humidity_pct_min            REAL,
    humidity_pct_max            REAL,
    humidity_pct_std            REAL,
    humidity_pct_count          INTEGER,
    wind_speed_mph_mean         REAL,
    wind_speed_mph_min          REAL,
    wind_speed_mph_max          REAL,
    wind_speed_mph_std          REAL,
    wind_speed_mph_count        INTEGER,
    precipitation_in_mean       REAL,
    precipitation_in_min        REAL,
    precipitation_in_max        REAL,
    precipitation_in_std        REAL,
    precipitation_in_count      INTEGER,
    pressure_hpa_mean           REAL,
    pressure_hpa_min            REAL,
    pressure_hpa_max            REAL,
    pressure_hpa_std            REAL,
    pressure_hpa_count          INTEGER,
    cloud_cover_pct_mean        REAL,
    cloud_cover_pct_min         REAL,
    cloud_cover_pct_max         REAL,
    cloud_cover_pct_std         REAL,
    cloud_cover_pct_count       INTEGER,
    comfort_index_mean          REAL,
    comfort_index_min           REAL,
    comfort_index_max           REAL,
    comfort_index_std           REAL,
    comfort_index_count         INTEGER,
    loaded_at                   TEXT    DEFAULT (datetime('now'))
);

-- ---- Monthly aggregation ----
CREATE TABLE IF NOT EXISTS weather_monthly (
    timestamp                   TEXT    PRIMARY KEY,
    period                      TEXT,
    temperature_f_mean          REAL,
    temperature_f_min           REAL,
    temperature_f_max           REAL,
    temperature_f_std           REAL,
    temperature_f_count         INTEGER,
    humidity_pct_mean           REAL,
    humidity_pct_min            REAL,
    humidity_pct_max            REAL,
    humidity_pct_std            REAL,
    humidity_pct_count          INTEGER,
    wind_speed_mph_mean         REAL,
    wind_speed_mph_min          REAL,
    wind_speed_mph_max          REAL,
    wind_speed_mph_std          REAL,
    wind_speed_mph_count        INTEGER,
    precipitation_in_mean       REAL,
    precipitation_in_min        REAL,
    precipitation_in_max        REAL,
    precipitation_in_std        REAL,
    precipitation_in_count      INTEGER,
    pressure_hpa_mean           REAL,
    pressure_hpa_min            REAL,
    pressure_hpa_max            REAL,
    pressure_hpa_std            REAL,
    pressure_hpa_count          INTEGER,
    cloud_cover_pct_mean        REAL,
    cloud_cover_pct_min         REAL,
    cloud_cover_pct_max         REAL,
    cloud_cover_pct_std         REAL,
    cloud_cover_pct_count       INTEGER,
    comfort_index_mean          REAL,
    comfort_index_min           REAL,
    comfort_index_max           REAL,
    comfort_index_std           REAL,
    comfort_index_count         INTEGER,
    loaded_at                   TEXT    DEFAULT (datetime('now'))
);

-- ---- Pipeline run log ----
CREATE TABLE IF NOT EXISTS pipeline_runs (
    run_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at      TEXT    NOT NULL,
    finished_at     TEXT,
    mode            TEXT,
    status          TEXT,
    rows_processed  INTEGER,
    quality_score   REAL,
    runtime_seconds REAL,
    error_message   TEXT
);

-- ---- Indexes ----
CREATE INDEX IF NOT EXISTS idx_obs_timestamp   ON weather_observations(timestamp);
CREATE INDEX IF NOT EXISTS idx_daily_timestamp ON weather_daily(timestamp);
CREATE INDEX IF NOT EXISTS idx_runs_status     ON pipeline_runs(status);
