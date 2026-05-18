"""Pydantic request/response schemas for the FastAPI surface."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class ChatRequest(BaseModel):
    """Request body for asking a grounded AI question."""

    property_id: str
    question: str


class InvestorUpdateRequest(BaseModel):
    """Request body for generating an investor update."""

    property_id: str


class RetrieveDiagnosticsRequest(BaseModel):
    """Request body for testing property-filtered retrieval."""

    property_id: str
    query: str


class Source(BaseModel):
    """Source metadata returned with generated AI answers."""

    source_file: str
    report_date: str
    property_id: str | None = None
    property_name: str
    chunk_index: int | None = None
    snippet: str


class AgentResponse(BaseModel):
    """Common response for grounded AI endpoints."""

    answer: str | None = None
    update: str | None = None
    sources: list[Source]
    confidence: str
    tool_calls: list[str]
    metrics_used: dict[str, Any]
    planner_type: str | None = None
    selected_tools: list[str] | None = None
    executed_tools: list[str] | None = None
    fallback_used: bool | None = None
