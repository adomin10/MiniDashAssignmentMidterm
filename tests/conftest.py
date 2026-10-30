import sqlite3
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from src.app import create_app

FIXED_NOW = datetime(2026, 10, 30, 12, 0, tzinfo=UTC)


@pytest.fixture
def db_path(tmp_path):
    """A fresh, seeded database file per test."""
    return str(tmp_path / "test.db")


@pytest.fixture
def client(db_path):
    app = create_app(db_path=db_path, clock=lambda: FIXED_NOW)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def count_rows(db_path):
    """Count rows in a table directly, to check that failed requests stored nothing."""

    def count(table: str) -> int:
        conn = sqlite3.connect(db_path)
        try:
            return conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        finally:
            conn.close()

    return count
