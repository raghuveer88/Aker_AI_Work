"""CSV and operating-report ingestion pipeline.

The ingestion path separates structured data from unstructured weekly reports:
CSV files are cleaned and loaded into SQLite, while report text is chunked,
embedded locally, and stored in ChromaDB for retrieval.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from app.config import settings
from app.db import sqlite_connect
from app.models import create_tables
from app.services.retriever import index_ops_reports


CSV_TABLES = {
    "rent_roll.csv": "rent_roll",
    "maintenance_tickets.csv": "maintenance_tickets",
    "renewals.csv": "renewals",
    "renovation_tracker.csv": "renovation_tracker",
}

INGESTION_STAT_KEYS = {
    "rent_roll": "rent_roll_rows",
    "maintenance_tickets": "maintenance_ticket_rows",
    "renewals": "renewal_rows",
    "renovation_tracker": "renovation_rows",
}


def _read_csv(path: Path) -> pd.DataFrame:
    """Read a CSV file as strings so cleaning is explicit and predictable."""

    return pd.read_csv(path, dtype=str, keep_default_na=True)


def _clean_money_columns(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """Normalize rent-like columns to numeric values."""

    for column in columns:
        if column in df.columns:
            df[column] = pd.to_numeric(df[column], errors="coerce")
    return df


def _clean_date_columns(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """Normalize date columns to ISO strings for SQLite/Pandas interoperability."""

    for column in columns:
        if column in df.columns:
            df[column] = pd.to_datetime(df[column], errors="coerce").dt.date.astype("string")
            df[column] = df[column].where(df[column] != "<NA>", None)
    return df


def _clean_boolean_columns(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """Convert yes/no CSV values into booleans stored in SQLite."""

    for column in columns:
        if column in df.columns:
            df[column] = df[column].str.lower().map({"yes": True, "no": False})
    return df


def _normalize_table(df: pd.DataFrame, table: str) -> pd.DataFrame:
    """Apply table-specific cleaning before writing to SQLite."""

    # String normalization here prevents case/spacing differences from leaking
    # into metrics and risk rules.
    for col in df.select_dtypes(include=["object", "string"]).columns:
        df[col] = df[col].map(lambda value: value.strip() if isinstance(value, str) else value)

    if table == "rent_roll":
        df = _clean_money_columns(df, ["current_rent", "market_rent"])
        df = _clean_date_columns(df, ["lease_start", "lease_end"])
    elif table == "maintenance_tickets":
        df = _clean_date_columns(df, ["created_date"])
    elif table == "renewals":
        df = _clean_date_columns(df, ["lease_end"])
        df = _clean_boolean_columns(df, ["renewal_offer_sent"])
        df = _clean_money_columns(df, ["renewal_probability"])
    elif table == "renovation_tracker":
        df = _clean_date_columns(df, ["expected_completion"])
        df = _clean_money_columns(df, ["estimated_rent_lift"])
    return df


def _write_metadata(conn, stats: dict[str, Any]) -> None:
    """Persist ingestion metadata for diagnostics."""

    timestamp = datetime.now(timezone.utc).isoformat()
    metadata = pd.DataFrame(
        [
            {"key": "last_ingestion_timestamp", "value": timestamp},
            {"key": "chunks_indexed", "value": str(stats.get("chunks_indexed", 0))},
        ]
    )
    metadata.to_sql("ingestion_metadata", conn, if_exists="replace", index=False)


def run_ingestion() -> dict[str, Any]:
    """Load CSV files into SQLite and index weekly operating reports into ChromaDB."""

    create_tables()
    stats: dict[str, Any] = {"message": "Ingestion complete"}
    with sqlite_connect() as conn:
        for filename, table in CSV_TABLES.items():
            df = _read_csv(settings.data_dir / filename)
            df = _normalize_table(df, table)
            # Replace keeps local demo setup simple and reproducible.
            df.to_sql(table, conn, if_exists="replace", index=False)
            stats[INGESTION_STAT_KEYS[table]] = int(len(df))
        rag_stats = index_ops_reports()
        stats.update(rag_stats)
        _write_metadata(conn, stats)
    return stats


def diagnostics() -> dict[str, Any]:
    """Return database row counts and ingestion metadata for production-minded UI."""

    with sqlite_connect() as conn:
        def count(table: str) -> int:
            try:
                return int(pd.read_sql_query(f"SELECT COUNT(*) AS count FROM {table}", conn)["count"][0])
            except Exception:
                return 0

        try:
            metadata_df = pd.read_sql_query("SELECT key, value FROM ingestion_metadata", conn)
            metadata = dict(zip(metadata_df["key"], metadata_df["value"]))
        except Exception:
            metadata = {}

    from app.services.retriever import vector_store_count

    rent_roll_rows = count("rent_roll")
    return {
        "database_loaded": rent_roll_rows > 0,
        "rent_roll_rows": rent_roll_rows,
        "maintenance_ticket_rows": count("maintenance_tickets"),
        "renewal_rows": count("renewals"),
        "renovation_rows": count("renovation_tracker"),
        "ops_chunks_indexed": vector_store_count(),
        "vector_store": "chromadb",
        "embedding_provider": "local_sentence_transformers",
        "embedding_model": settings.local_embedding_model,
        "openai_model": settings.openai_model,
        "last_ingestion_timestamp": metadata.get("last_ingestion_timestamp"),
    }
