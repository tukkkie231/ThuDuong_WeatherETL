"""Load weather data into SQLite with upsert logic and batch inserts."""

from __future__ import annotations

import logging
import sqlite3
from pathlib import Path
from typing import Any

import pandas as pd

from src.load.base_loader import BaseLoader

logger = logging.getLogger("weather_etl.load")


class SQLiteLoader(BaseLoader):
    """Persist DataFrames to a local SQLite database.

    Features
    --------
    * Automatic schema creation from SQL file.
    * Upsert (INSERT OR REPLACE) to handle re-runs gracefully.
    * Configurable batch size for large inserts.

    Parameters
    ----------
    config : dict
        ``load.sqlite`` section from *config.yaml*.
    """

    def __init__(self, config: dict[str, Any]) -> None:
        super().__init__(name="sqlite")
        self.db_path = Path(config["database_path"])
        self.batch_size: int = config.get("batch_size", 500)
        self.create_schema: bool = config.get("create_schema", True)
        self.schema_path = Path(config.get("schema_path", "data/schema/create_tables.sql"))

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def load(self, df: pd.DataFrame, table: str = "weather_observations", **kwargs: Any) -> int:
        """Insert or replace rows in the given table.

        Parameters
        ----------
        df : pd.DataFrame
            Cleaned / enriched data to persist.
        table : str
            Target table name.

        Returns
        -------
        int
            Number of rows written.
        """
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        conn = sqlite3.connect(str(self.db_path))
        try:
            if self.create_schema:
                self._apply_schema(conn)

            rows_written = self._upsert(conn, df, table)
            conn.commit()
            logger.info("Loaded %d rows → %s.%s", rows_written, self.db_path.name, table)
            return rows_written
        finally:
            conn.close()

    def load_aggregations(self, aggs: dict[str, pd.DataFrame]) -> int:
        """Persist aggregation DataFrames to their own tables.

        Returns
        -------
        int
            Total rows written across all aggregation tables.
        """
        total = 0
        for period, agg_df in aggs.items():
            table = f"weather_{period}"
            total += self.load(agg_df, table=table)
        return total

    def validate_target(self) -> bool:
        """Attempt to open (or create) the database file."""
        try:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            conn = sqlite3.connect(str(self.db_path))
            conn.close()
            return True
        except sqlite3.Error:
            return False

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _apply_schema(self, conn: sqlite3.Connection) -> None:
        """Execute the DDL script to create tables if they don't exist."""
        if not self.schema_path.exists():
            logger.warning("Schema file not found: %s", self.schema_path)
            return
        sql = self.schema_path.read_text(encoding="utf-8")
        conn.executescript(sql)
        logger.debug("Schema applied from %s", self.schema_path)

    def _upsert(self, conn: sqlite3.Connection, df: pd.DataFrame, table: str) -> int:
        """INSERT OR REPLACE in batches."""
        if df.empty:
            return 0

        # Convert Timestamp columns to ISO strings for SQLite compatibility
        df = df.copy()
        for col in df.columns:
            if pd.api.types.is_datetime64_any_dtype(df[col]):
                df[col] = df[col].dt.strftime("%Y-%m-%d %H:%M:%S")

        columns = df.columns.tolist()
        placeholders = ", ".join(["?"] * len(columns))
        col_names = ", ".join(columns)
        sql = f"INSERT OR REPLACE INTO {table} ({col_names}) VALUES ({placeholders})"

        rows_written = 0
        data = df.values.tolist()

        for i in range(0, len(data), self.batch_size):
            batch = data[i : i + self.batch_size]
            try:
                conn.executemany(sql, batch)
                rows_written += len(batch)
            except sqlite3.Error as exc:
                logger.error("Batch insert failed at offset %d: %s", i, exc)
                # Fall back to row-by-row
                for row in batch:
                    try:
                        conn.execute(sql, row)
                        rows_written += 1
                    except sqlite3.Error as row_exc:
                        logger.debug("Row insert failed: %s", row_exc)

        return rows_written
