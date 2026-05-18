"""ChromaDB retriever using free local sentence-transformer embeddings.

Operating reports are unstructured qualitative context. We embed and retrieve
those snippets locally, then filter every query by property_id so one property's
answer cannot accidentally cite another property's operating report. Current
status questions use the latest available report for that property instead of
assuming there is always a report for the current calendar week.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any

from app.config import settings
from app.utils.text import compact_whitespace


COLLECTION_NAME = "ops_reports"
_EMBEDDING_MODEL = None
CHANGE_CONTEXT_TERMS = ("change", "changed", "recent", "recently", "previous", "trend", "compared")


def chunk_text(text: str, chunk_size: int = 850, overlap: int = 125) -> list[str]:
    """Split report text into overlapping chunks for semantic retrieval."""

    cleaned = compact_whitespace(text)
    if len(cleaned) <= chunk_size:
        return [cleaned] if cleaned else []
    chunks: list[str] = []
    start = 0
    while start < len(cleaned):
        end = min(start + chunk_size, len(cleaned))
        chunks.append(cleaned[start:end])
        if end == len(cleaned):
            break
        start = max(0, end - overlap)
    return chunks


def _load_embedding_model():
    """Load the local embedding model lazily so non-RAG endpoints stay light."""

    global _EMBEDDING_MODEL
    if _EMBEDDING_MODEL is not None:
        return _EMBEDDING_MODEL

    from sentence_transformers import SentenceTransformer

    try:
        # Try the local cache first so repeated demos do not make unnecessary
        # network calls to Hugging Face once the model has been downloaded.
        _EMBEDDING_MODEL = SentenceTransformer(settings.local_embedding_model, local_files_only=True)
    except Exception:
        _EMBEDDING_MODEL = SentenceTransformer(settings.local_embedding_model)
    return _EMBEDDING_MODEL


def _client():
    """Return a persistent ChromaDB client."""

    import chromadb

    return chromadb.PersistentClient(path=settings.chroma_persist_dir)


def _collection(reset: bool = False):
    """Return the Chroma collection, optionally recreating it for ingestion."""

    client = _client()
    if reset:
        try:
            client.delete_collection(COLLECTION_NAME)
        except Exception:
            pass
    return client.get_or_create_collection(name=COLLECTION_NAME)


def _parse_report_metadata(path: Path, text: str) -> dict[str, str]:
    """Extract property and report date metadata from filename/report text."""

    stem = path.stem
    match = re.match(r"(?P<property_id>[a-z_]+)_weekly_report_(?P<date>\d{4}_\d{2}_\d{2})", stem)
    property_id = match.group("property_id") if match else "unknown"
    report_date = match.group("date").replace("_", "-") if match else ""
    property_line = next(
        (line for line in text.splitlines() if line.lower().startswith("property:")),
        "",
    )
    property_name = property_line.replace("Property:", "").strip() if property_line else property_id
    return {"property_id": property_id, "property_name": property_name, "report_date": report_date}


def _as_list(value):
    """Convert model embeddings to plain lists for ChromaDB.

    SentenceTransformers returns a NumPy array, while tests may use a lightweight
    list-returning fake model. ChromaDB accepts plain Python lists in both cases.
    """

    return value.tolist() if hasattr(value, "tolist") else value


def _property_date_where(property_id: str, report_date: str) -> dict[str, Any]:
    """Return a Chroma filter for one property/report-date pair.

    Retrieval always filters by property_id first, then by report_date when the
    agent needs the latest available operating report.
    """

    return {"$and": [{"property_id": property_id}, {"report_date": report_date}]}


def _format_query_results(results: dict[str, Any]) -> list[dict[str, Any]]:
    """Normalize Chroma query output into API-friendly source dictionaries."""

    output: list[dict[str, Any]] = []
    for doc, metadata, distance in zip(
        results.get("documents", [[]])[0],
        results.get("metadatas", [[]])[0],
        results.get("distances", [[]])[0],
    ):
        output.append(
            {
                "text": doc,
                "snippet": compact_whitespace(doc)[:500],
                "score": round(1 / (1 + float(distance)), 4),
                **metadata,
            }
        )
    return output


def _query_collection(property_id: str, query: str, k: int, where: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Run a Chroma query using local embeddings and mandatory property filtering."""

    model = _load_embedding_model()
    collection = _collection(reset=False)
    query_embedding = _as_list(model.encode([query], normalize_embeddings=True))[0]
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=k,
        where=where or {"property_id": property_id},
        include=["documents", "metadatas", "distances"],
    )
    return _format_query_results(results)


def get_report_dates(property_id: str) -> list[str]:
    """Return sorted report dates available for a selected property."""

    collection = _collection(reset=False)
    try:
        results = collection.get(where={"property_id": property_id}, include=["metadatas"])
    except Exception:
        return []
    dates = {
        metadata.get("report_date")
        for metadata in results.get("metadatas", [])
        if metadata.get("report_date")
    }
    return sorted(dates)


def get_latest_report_date(property_id: str) -> str | None:
    """Return the newest indexed operating report date for one property."""

    dates = get_report_dates(property_id)
    return dates[-1] if dates else None


def index_ops_reports() -> dict[str, int]:
    """Read, chunk, locally embed, and store weekly operating reports in ChromaDB."""

    report_dir = settings.data_dir / "ops_reports"
    files = sorted(report_dir.glob("*.txt"))
    model = _load_embedding_model()
    collection = _collection(reset=True)

    ids: list[str] = []
    documents: list[str] = []
    metadatas: list[dict[str, Any]] = []
    for file_path in files:
        text = file_path.read_text(encoding="utf-8")
        metadata = _parse_report_metadata(file_path, text)
        for index, chunk in enumerate(chunk_text(text)):
            # Stable ids let repeated ingestion replace the collection safely.
            chunk_id = hashlib.sha1(f"{file_path.name}:{index}".encode("utf-8")).hexdigest()
            ids.append(chunk_id)
            documents.append(chunk)
            metadatas.append(
                {
                    **metadata,
                    "source_file": file_path.name,
                    "chunk_index": index,
                }
            )

    if documents:
        embeddings = _as_list(model.encode(documents, normalize_embeddings=True))
        collection.add(ids=ids, documents=documents, metadatas=metadatas, embeddings=embeddings)
    return {"ops_report_files": len(files), "chunks_indexed": len(documents)}


def retrieve_ops_reports(property_id: str, query: str, k: int = 4) -> list[dict[str, Any]]:
    """Retrieve relevant report chunks filtered to the selected property."""

    return _query_collection(property_id, query, k, where={"property_id": property_id})


def retrieve_latest_ops_report(property_id: str, query: str, k: int = 4) -> list[dict[str, Any]]:
    """Retrieve latest-report context for current-status questions.

    The latest available report is preferred for current/status/update prompts.
    For change/trend prompts, the result includes latest chunks plus one or two
    prior report chunks for comparison. All queries remain filtered by property_id.
    """

    latest_date = get_latest_report_date(property_id)
    if not latest_date:
        return retrieve_ops_reports(property_id, query, k=k)

    include_prior = any(term in query.lower() for term in CHANGE_CONTEXT_TERMS)
    latest_k = max(1, k - 2) if include_prior else k
    try:
        latest_results = _query_collection(
            property_id,
            query,
            latest_k,
            where=_property_date_where(property_id, latest_date),
        )
    except Exception:
        latest_results = retrieve_ops_reports(property_id, query, k=k)
        latest_results.sort(key=lambda item: item.get("report_date", ""), reverse=True)
        return latest_results[:k]

    if not include_prior:
        return latest_results[:k]

    dates = get_report_dates(property_id)
    prior_dates = [report_date for report_date in reversed(dates) if report_date < latest_date][:2]
    prior_results: list[dict[str, Any]] = []
    for report_date in prior_dates:
        try:
            prior_results.extend(
                _query_collection(
                    property_id,
                    query,
                    1,
                    where=_property_date_where(property_id, report_date),
                )
            )
        except Exception:
            continue
    combined = latest_results + prior_results
    return combined[:k]


def vector_store_count() -> int:
    """Return the number of indexed Chroma chunks for diagnostics."""

    try:
        return int(_collection(reset=False).count())
    except Exception:
        return 0


def vector_store_available() -> bool:
    """Return whether ChromaDB can be opened."""

    try:
        _collection(reset=False)
        return True
    except Exception:
        return False
