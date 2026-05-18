"""Database helpers for SQLite and SQLAlchemy.

The app uses SQLite so the project is easy to run in an interview. SQLAlchemy
owns the engine/session lifecycle, while Pandas is used for deterministic
analytics because it keeps metric code compact and auditable.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings


class Base(DeclarativeBase):
    """Base class for ORM models used to create table metadata."""


engine = create_engine(settings.database_url, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """Yield a SQLAlchemy session for FastAPI dependency injection.

    The API currently uses Pandas for analytics, but this dependency is useful
    for health checks and keeps the app ready for richer transactional writes.
    """

    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_sqlite_path() -> Path:
    """Translate a sqlite:/// URL into a filesystem path.

    Pandas and sqlite3 need the raw database file path, while SQLAlchemy uses a
    URL. This helper keeps that conversion consistent across services.
    """

    if not settings.database_url.startswith("sqlite:///"):
        raise ValueError("This prototype expects a SQLite DATABASE_URL.")
    return Path(settings.database_url.replace("sqlite:///", "", 1)).resolve()


def sqlite_connect() -> sqlite3.Connection:
    """Create a sqlite3 connection for Pandas read/write operations."""

    return sqlite3.connect(get_sqlite_path())


def database_is_connected() -> bool:
    """Return whether SQLite can execute a simple query."""

    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False

