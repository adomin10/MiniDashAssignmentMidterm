"""SQLite connections and database setup."""

import sqlite3
from pathlib import Path

from src.seed import seed

SCHEMA_PATH = Path(__file__).with_name("schema.sql")


def connect(db_path: str) -> sqlite3.Connection:
    # check_same_thread=False: FastAPI may open the connection (in a dependency) on a different
    # worker thread than the one running the endpoint. Each connection still serves one request.
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path: str) -> None:
    """Create any missing tables, and seed the restaurants on first run."""
    conn = connect(db_path)
    try:
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        with conn:
            if conn.execute("SELECT COUNT(*) FROM restaurants").fetchone()[0] == 0:
                seed(conn)
    finally:
        conn.close()
