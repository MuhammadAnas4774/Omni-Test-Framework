"""Relational database test-data provider supporting SQLite (default) and PostgreSQL."""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path
from typing import Any

from omni_framework.core.data.base import DataProvider, matches_filters
from omni_framework.core.logger import get_logger

IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
logger = get_logger("omni_framework.data.db")


def _safe_ident(name: str) -> str:
    if not IDENTIFIER_RE.match(name):
        raise ValueError(f"Unsafe SQL identifier: '{name}'")
    return name


class DatabaseDataProvider(DataProvider):
    """Fetches and writes test-data fixtures from SQLite or an optional SQL URL."""

    provider_name = "db"

    def __init__(self, db_path: Path, db_url: str = "") -> None:
        self.db_path = Path(db_path)
        self.db_url = db_url
        self._conn: Any = None
        self.backend_mode = "sqlite"

    def connect(self) -> None:
        """Connect to PostgreSQL when OMNI_DB_URL is set, otherwise SQLite."""
        if self._conn is not None:
            return
        if self.db_url.startswith(("postgresql://", "postgres://")):
            try:
                import psycopg  # type: ignore[import-not-found]

                self._conn = psycopg.connect(self.db_url)
                self.backend_mode = "postgres"
                logger.info("Connected DatabaseDataProvider to PostgreSQL")
                return
            except Exception as exc:
                logger.warning("PostgreSQL unavailable (%s); falling back to SQLite", exc)

        if not self.db_path.exists():
            raise FileNotFoundError(f"SQLite test-data database not found: {self.db_path}")
        self._conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self.backend_mode = "sqlite"
        logger.info("Connected DatabaseDataProvider to SQLite (%s)", self.db_path.name)

    def _placeholder(self) -> str:
        return "%s" if self.backend_mode == "postgres" else "?"

    def get_records(
        self,
        source: str,
        filters: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """Select rows from table `source`, filtered by optional column equality."""
        if self._conn is None:
            self.connect()
        table = _safe_ident(source)
        cur = self._conn.cursor()
        cur.execute(f"SELECT * FROM {table}")
        columns = [desc[0] for desc in cur.description]
        rows = [dict(zip(columns, raw)) for raw in cur.fetchall()]
        return [row for row in rows if matches_filters(row, filters)]

    def get_record_by_key(
        self,
        source: str,
        key: str,
        key_field: str = "case_id",
    ) -> dict[str, Any]:
        """Select one record by key column from table `source`."""
        if self._conn is None:
            self.connect()
        table = _safe_ident(source)
        col = _safe_ident(key_field)
        ph = self._placeholder()
        cur = self._conn.cursor()
        cur.execute(f"SELECT * FROM {table} WHERE {col} = {ph}", (key,))
        columns = [desc[0] for desc in cur.description]
        raw = cur.fetchone()
        if raw is None:
            raise KeyError(f"Record '{key}' ({key_field}) not found in table '{table}'")
        return dict(zip(columns, raw))

    def write_record(self, source: str, record: dict[str, Any]) -> None:
        """Insert a record into table `source`."""
        if self._conn is None:
            self.connect()
        table = _safe_ident(source)
        cols = [_safe_ident(col) for col in record.keys()]
        placeholders = ", ".join(self._placeholder() for _ in cols)
        col_sql = ", ".join(cols)
        cur = self._conn.cursor()
        cur.execute(
            f"INSERT INTO {table} ({col_sql}) VALUES ({placeholders})",
            tuple(record.values()),
        )
        self._conn.commit()

    def close(self) -> None:
        """Close the active DB connection."""
        if self._conn is not None:
            self._conn.close()
            self._conn = None
