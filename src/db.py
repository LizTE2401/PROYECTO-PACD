"""SQLite helpers for the macro resilience project."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Iterable, Optional

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_ROOT / "data" / "processed" / "macro_resilience.db"


CREATE_STATEMENTS: Iterable[str] = [
    """
    CREATE TABLE IF NOT EXISTS countries (
        country_id TEXT PRIMARY KEY,
        country_name TEXT,
        region TEXT,
        income_group TEXT
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS macro_series (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        country_id TEXT NOT NULL,
        year INTEGER NOT NULL,
        gdp REAL,
        gdp_growth REAL,
        gdp_pc REAL,
        inflation REAL,
        investment_share REAL,
        FOREIGN KEY (country_id) REFERENCES countries(country_id)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS sector_structure (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        country_id TEXT NOT NULL,
        year INTEGER NOT NULL,
        sector_name TEXT NOT NULL,
        value_added_share REAL,
        FOREIGN KEY (country_id) REFERENCES countries(country_id)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS diversification_metrics (
        country_id TEXT NOT NULL,
        year INTEGER NOT NULL,
        hhi_sector REAL,
        diversification_tercile INTEGER,
        PRIMARY KEY (country_id, year)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS resilience_metrics (
        country_id TEXT NOT NULL,
        crisis_period TEXT NOT NULL,
        max_drop_growth REAL,
        recovery_years INTEGER,
        growth_pre_crisis_avg REAL,
        growth_post_crisis_avg REAL,
        volatility_growth_window REAL,
        resilience_index REAL,
        PRIMARY KEY (country_id, crisis_period)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS model_results (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        model_name TEXT NOT NULL,
        dependent_var TEXT,
        independent_vars TEXT,
        r2 REAL,
        coef_hhi REAL,
        p_value_hhi REAL,
        notes TEXT
    );
    """,
]


def get_connection(db_path: Optional[Path] = None) -> sqlite3.Connection:
    """Return a SQLite connection, ensuring the target directory exists."""
    path = (db_path or DB_PATH).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def initialize_database(conn: sqlite3.Connection) -> None:
    """Create required tables if they do not exist."""
    with conn:
        for stmt in CREATE_STATEMENTS:
            conn.execute(stmt)


def clear_tables(conn: sqlite3.Connection, tables: Iterable[str]) -> None:
    """Delete all rows from the provided tables."""
    with conn:
        for table in tables:
            conn.execute(f"DELETE FROM {table};")


def insert_dataframe(
    conn: sqlite3.Connection,
    table: str,
    df: pd.DataFrame,
    if_exists: str = "append",
) -> None:
    """Insert a dataframe into the specified table."""
    if df.empty:
        return
    df.to_sql(table, conn, if_exists=if_exists, index=False)


