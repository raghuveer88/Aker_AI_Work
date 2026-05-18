"""Central configuration for paths, models, and external service settings.

Keeping configuration in one module makes the interview story cleaner: every
service reads the same database URL, Chroma persistence directory, embedding
model, and OpenAI model instead of scattering environment lookups across the
codebase.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


# Load a local .env file for uvicorn/dev runs. Docker Compose also reads .env,
# but local Python processes need this explicit hook.
load_dotenv(Path(__file__).resolve().parents[2] / ".env")


@dataclass
class Settings:
    """Application settings loaded from environment variables.

    Inputs come from the process environment. The object returns strongly named
    values used by FastAPI, ingestion, retrieval, and the LLM service.
    """

    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./multifamily_ops.db")
    chroma_persist_dir: str = os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")
    embedding_provider: str = os.getenv("EMBEDDING_PROVIDER", "local")
    local_embedding_model: str = os.getenv(
        "LOCAL_EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
    )
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    openai_api_key: str | None = os.getenv("OPENAI_API_KEY")
    project_date: str = os.getenv("PROJECT_DATE", "2026-05-14")
    langsmith_tracing: str = os.getenv("LANGSMITH_TRACING", "false")
    langsmith_endpoint: str = os.getenv("LANGSMITH_ENDPOINT", "https://api.smith.langchain.com")
    langsmith_api_key: str | None = os.getenv("LANGSMITH_API_KEY")
    langsmith_project: str = os.getenv("LANGSMITH_PROJECT", "default")

    @property
    def repo_root(self) -> Path:
        """Return the repository root based on the backend/app location."""

        return Path(__file__).resolve().parents[2]

    @property
    def data_dir(self) -> Path:
        """Return the data directory containing CSVs and weekly reports."""

        return self.repo_root / "data"


settings = Settings()
