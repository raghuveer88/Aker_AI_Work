"""Shared pytest setup for deterministic backend tests."""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

import pandas as pd
import pytest


ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))
os.environ.setdefault("DATABASE_URL", f"sqlite:///{Path(tempfile.mkdtemp()) / 'test.db'}")
os.environ.setdefault("CHROMA_PERSIST_DIR", str(Path(tempfile.mkdtemp()) / "chroma"))


@pytest.fixture(scope="session", autouse=True)
def seed_sqlite() -> None:
    """Load generated CSV fixtures into the test SQLite database."""

    from app.db import sqlite_connect

    tables = {
        "rent_roll.csv": "rent_roll",
        "maintenance_tickets.csv": "maintenance_tickets",
        "renewals.csv": "renewals",
        "renovation_tracker.csv": "renovation_tracker",
    }
    with sqlite_connect() as conn:
        for filename, table in tables.items():
            pd.read_csv(ROOT / "data" / filename).to_sql(table, conn, if_exists="replace", index=False)
        pd.DataFrame(
            [
                {"key": "last_ingestion_timestamp", "value": "2026-05-14T00:00:00+00:00"},
                {"key": "chunks_indexed", "value": "0"},
            ]
        ).to_sql("ingestion_metadata", conn, if_exists="replace", index=False)

