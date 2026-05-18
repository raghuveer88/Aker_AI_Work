"""FastAPI application for the Multifamily Operations Intelligence Agent."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.db import database_is_connected
from app.ingestion import diagnostics, run_ingestion
from app.schemas import ChatRequest, InvestorUpdateRequest, RetrieveDiagnosticsRequest
from app.services.agent import generate_investor_update, run_agent
from app.services.llm import LLMConfigurationError
from app.services.metrics import (
    calculate_rent_upside,
    get_properties,
    get_property_overview_metrics,
    get_rent_roll,
    get_top_rent_upside_units,
)
from app.services.retriever import retrieve_latest_ops_report, retrieve_ops_reports, vector_store_available
from app.services.risk_engine import get_risks


app = FastAPI(
    title="Multifamily Operations Intelligence Agent",
    description="Grounded AI platform prototype for multifamily property operations.",
    version="1.0.0",
)

# Angular runs on a separate local port during development, so CORS is enabled
# for the prototype. In production this would be restricted by deployed origin.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict:
    """Return basic service, database, and vector-store health."""

    return {
        "status": "ok",
        "database": "connected" if database_is_connected() else "unavailable",
        "vector_store": "available" if vector_store_available() else "unavailable",
    }


@app.post("/ingest")
def ingest() -> dict:
    """Load CSV data into SQLite and index operating reports into ChromaDB."""

    try:
        return run_ingestion()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/properties")
def properties() -> list[dict[str, str]]:
    """Return property options for the global Angular selector."""

    return get_properties()


@app.get("/properties/{property_id}/overview")
def property_overview(property_id: str) -> dict:
    """Return metric cards, deterministic summary, risks, and actions."""

    metrics = get_property_overview_metrics(property_id)
    risks = get_risks(property_id)
    property_name = next(
        (item["property_name"] for item in get_properties() if item["property_id"] == property_id),
        property_id,
    )
    top_risks = risks[:3]
    recommended_actions = [risk["recommended_action"] for risk in top_risks]
    executive_summary = (
        f"{property_name} is {metrics['overall_risk_level']} risk with "
        f"{metrics['occupancy_rate']}% occupancy, {metrics['leases_expiring_60d']} leases "
        f"expiring in 60 days, and ${metrics['monthly_rent_upside']:,.0f} of monthly occupied-unit rent upside."
    )
    return {
        "property_id": property_id,
        "property_name": property_name,
        "metrics": metrics,
        "executive_summary": executive_summary,
        "top_risks": top_risks,
        "recommended_actions": recommended_actions,
    }


@app.get("/properties/{property_id}/rent-roll")
def rent_roll(property_id: str) -> dict:
    """Return rent roll rows and top rent-upside summary."""

    return {
        "property_id": property_id,
        "total_monthly_rent_upside": calculate_rent_upside(property_id)["monthly_rent_upside"],
        "top_upside_units": get_top_rent_upside_units(property_id),
        "rows": get_rent_roll(property_id),
    }


@app.get("/properties/{property_id}/risks")
def risks(property_id: str) -> dict:
    """Return deterministic risk cards for one property."""

    return {"property_id": property_id, "risks": get_risks(property_id)}


@app.post("/chat")
def chat(request: ChatRequest) -> dict:
    """Run the grounded operations agent for a selected property and question."""

    if not settings.openai_api_key:
        raise HTTPException(
            status_code=503,
            detail="OPENAI_API_KEY is not configured. Please set it in your environment.",
        )
    try:
        return run_agent(request.property_id, request.question)
    except LLMConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.post("/generate-investor-update")
def investor_update(request: InvestorUpdateRequest) -> dict:
    """Generate an investor-ready update using deterministic tools plus RAG."""

    if not settings.openai_api_key:
        raise HTTPException(
            status_code=503,
            detail="OPENAI_API_KEY is not configured. Please set it in your environment.",
        )
    try:
        return generate_investor_update(request.property_id)
    except LLMConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get("/diagnostics")
def diagnostics_endpoint() -> dict:
    """Return loaded-data and retrieval pipeline diagnostics."""

    return diagnostics()


@app.post("/diagnostics/retrieve")
def retrieve_diagnostics(request: RetrieveDiagnosticsRequest) -> dict:
    """Expose a retrieval test endpoint for UI and interview demos."""

    query_lower = request.query.lower()
    latest_terms = ("latest", "current", "recent", "status", "top risks", "update", "previous report")
    if any(term in query_lower for term in latest_terms):
        return {"results": retrieve_latest_ops_report(request.property_id, request.query, k=5)}
    return {"results": retrieve_ops_reports(request.property_id, request.query, k=5)}
