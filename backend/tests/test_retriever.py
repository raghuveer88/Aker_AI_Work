"""Tests for ChromaDB retrieval with property filtering."""

from __future__ import annotations

import math

import pytest


class FakeEmbeddingModel:
    """Small deterministic embedding model used to avoid network downloads in tests."""

    def encode(self, texts, normalize_embeddings=True):
        vectors = []
        for text in texts:
            lower = text.lower()
            vector = [
                1.0 if "canfield" in lower else 0.0,
                1.0 if "harbor" in lower else 0.0,
                1.0 if "hvac" in lower or "water" in lower else 0.0,
                1.0 if "renewal" in lower else 0.0,
            ]
            norm = math.sqrt(sum(item * item for item in vector)) or 1.0
            vectors.append([item / norm for item in vector])
        return vectors


def test_chromadb_ingestion_and_property_filtered_retrieval(monkeypatch, tmp_path) -> None:
    pytest.importorskip("chromadb")
    from app.config import settings
    from app.services import retriever

    monkeypatch.setattr(settings, "chroma_persist_dir", str(tmp_path), raising=False)
    monkeypatch.setattr(retriever, "_load_embedding_model", lambda: FakeEmbeddingModel())
    stats = retriever.index_ops_reports()
    assert stats["ops_report_files"] == 32
    assert stats["chunks_indexed"] >= 32

    results = retriever.retrieve_ops_reports("canfield", "HVAC water concerns", k=3)
    assert results
    assert all(result["property_id"] == "canfield" for result in results)
    assert any("Building B" in result["snippet"] or "HVAC" in result["snippet"] for result in results)


def test_latest_report_date_and_latest_status_retrieval(monkeypatch, tmp_path) -> None:
    pytest.importorskip("chromadb")
    from app.config import settings
    from app.services import retriever

    monkeypatch.setattr(settings, "chroma_persist_dir", str(tmp_path), raising=False)
    monkeypatch.setattr(retriever, "_load_embedding_model", lambda: FakeEmbeddingModel())
    retriever.index_ops_reports()

    latest_date = retriever.get_latest_report_date("canfield")
    assert latest_date == "2026-05-14"

    results = retriever.retrieve_latest_ops_report("canfield", "latest status Building B HVAC", k=4)
    assert results
    assert all(result["property_id"] == "canfield" for result in results)
    assert all(result["report_date"] == latest_date for result in results)


def test_recent_change_retrieval_includes_latest_and_prior(monkeypatch, tmp_path) -> None:
    pytest.importorskip("chromadb")
    from app.config import settings
    from app.services import retriever

    monkeypatch.setattr(settings, "chroma_persist_dir", str(tmp_path), raising=False)
    monkeypatch.setattr(retriever, "_load_embedding_model", lambda: FakeEmbeddingModel())
    retriever.index_ops_reports()

    results = retriever.retrieve_latest_ops_report(
        "canfield",
        "what changed recently compared with the previous report",
        k=4,
    )
    dates = {result["report_date"] for result in results}
    assert "2026-05-14" in dates
    assert any(report_date < "2026-05-14" for report_date in dates)
    assert all(result["property_id"] == "canfield" for result in results)
