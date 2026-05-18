"""Lightweight operations agent with OpenAI tool planning and deterministic execution.

OpenAI function calling selects safe public tool names, but the backend validates
every requested tool against an allowlist before executing deterministic Python
functions. A deterministic fallback tool plan remains if planning fails.
"""

from __future__ import annotations

from typing import Any

from app.services import metrics
from app.services.llm import LLMConfigurationError, LLMPlannerError, generate_grounded_response, plan_tool_calls
from app.services.retriever import get_latest_report_date
from app.services.tool_registry import execute_tool, tool_schemas, validate_tool_calls


def _contains_any(question: str, terms: tuple[str, ...]) -> bool:
    """Return whether the lower-cased question contains any term."""

    q = question.lower()
    return any(term in q for term in terms)


def _needs_latest_report(question: str) -> bool:
    """Return whether retrieval should prefer the latest available report."""

    latest_terms = (
        "latest",
        "current",
        "recent",
        "status",
        "top risks",
        "update",
        "investor update",
        "latest available report",
        "changed",
        "compared",
        "previous report",
    )
    return _contains_any(question, latest_terms)


def _property_name(property_id: str) -> str:
    """Resolve a display property name from the loaded property list."""

    for item in metrics.get_properties():
        if item["property_id"] == property_id:
            return item["property_name"]
    return property_id


def _fallback_tool_plan(question: str) -> list[dict[str, Any]]:
    """Return a deterministic allowlisted tool plan if OpenAI planning fails.

    This is intentionally smaller than the old intent router: it does not create
    intent labels or drive the primary path. It only preserves safe, deterministic
    coverage when function-calling planning is unavailable.
    """

    tools: list[dict[str, Any]] = [
        {"name": "property_overview", "arguments": {}},
    ]

    wants_risks = _contains_any(
        question,
        ("risk", "risks", "issue", "issues", "top risks", "status", "latest", "current", "update", "investor update", "draft"),
    )
    wants_investor_update = _contains_any(question, ("investor update", "draft"))
    wants_status = _contains_any(question, ("status", "latest", "current", "recent", "update"))

    if wants_risks:
        tools.append({"name": "risk_summary", "arguments": {}})

    if _contains_any(question, ("expire", "renewal", "lease")) or wants_status or wants_investor_update:
        tools.append({"name": "lease_expirations", "arguments": {"days": 60}})

    if _contains_any(question, ("rent upside", "under market", "highest rent")) or wants_status or wants_investor_update:
        tools.append({"name": "rent_upside", "arguments": {"limit": 10}})

    if (
        _contains_any(question, ("maintenance", "hvac", "leak", "water", "issue", "issues"))
        or wants_status
        or wants_risks
        or wants_investor_update
    ):
        tools.append({"name": "maintenance_summary", "arguments": {}})

    if wants_status or wants_investor_update:
        tools.append({"name": "renovation_summary", "arguments": {}})

    if _contains_any(question, ("data reliable", "data quality", "reliable enough")):
        tools.append({"name": "data_quality", "arguments": {}})

    retrieval_tool = "latest_report_context" if _needs_latest_report(question) else "semantic_report_search"
    tools.append({"name": retrieval_tool, "arguments": {"query": question, "limit": 4}})
    return validate_tool_calls(tools)


def _ensure_baseline_tools(question: str, planned_tools: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Add safety/baseline tools that preserve existing answer quality."""

    tools = list(planned_tools)
    names = {tool["name"] for tool in tools}

    def add(name: str, arguments: dict[str, Any] | None = None) -> None:
        if name not in names:
            tools.append({"name": name, "arguments": arguments or {}})
            names.add(name)

    # Overview metrics are cheap and preserve the existing metrics_used payload.
    add("property_overview")

    wants_latest_or_update = _needs_latest_report(question)
    wants_investor_update = _contains_any(question, ("investor update", "draft"))

    if _contains_any(question, ("risk", "risks", "issue", "issues", "top risks")) or wants_latest_or_update:
        add("risk_summary")

    if wants_investor_update:
        add("lease_expirations", {"days": 60})
        add("rent_upside", {"limit": 10})
        add("maintenance_summary")
        add("renovation_summary")

    retrieval_names = {"latest_report_context", "semantic_report_search"}
    if not names.intersection(retrieval_names):
        retrieval_tool = "latest_report_context" if wants_latest_or_update else "semantic_report_search"
        add(retrieval_tool, {"query": question, "limit": 4})

    return validate_tool_calls(tools)


def select_agent_tools(property_id: str, question: str) -> dict[str, Any]:
    """Select tools with OpenAI function calling, with a deterministic fallback."""

    property_name = _property_name(property_id)
    planner_type = "openai_function_calling"
    fallback_used = False

    try:
        raw_tools = plan_tool_calls(question, property_id, property_name, tool_schemas())
        selected_tools = validate_tool_calls(raw_tools)
        if not selected_tools:
            raise LLMPlannerError("No valid allowlisted tools selected.")
    except LLMConfigurationError:
        raise
    except Exception:
        selected_tools = _fallback_tool_plan(question)
        planner_type = "deterministic_fallback"
        fallback_used = True

    executed_plan = _ensure_baseline_tools(question, selected_tools)
    return {
        "planner_type": planner_type,
        "fallback_used": fallback_used,
        "selected_tools": [tool["name"] for tool in selected_tools],
        "executed_plan": executed_plan,
    }


def _collect_context_from_tool_outputs(tool_outputs: list[dict[str, Any]]) -> tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, Any]]]:
    """Split executed tool outputs into metrics, risks, and retrieval sources."""

    metrics_used: dict[str, Any] = {}
    risks: list[dict[str, Any]] = []
    sources: list[dict[str, Any]] = []

    for item in tool_outputs:
        name = item["tool_name"]
        output = item["output"]
        if name == "property_overview" and isinstance(output, dict):
            metrics_used.update(output)
        elif name == "lease_expirations":
            metrics_used["expiring_leases_detail"] = output
        elif name == "rent_upside":
            metrics_used["rent_upside"] = output
        elif name == "maintenance_summary":
            metrics_used["maintenance_summary"] = output
        elif name == "renovation_summary":
            metrics_used["renovation_summary"] = output
        elif name == "risk_summary" and isinstance(output, list):
            risks = output
        elif name == "data_quality":
            metrics_used["data_quality"] = output
        elif name in {"latest_report_context", "semantic_report_search"} and isinstance(output, list):
            sources.extend(output)

    return metrics_used, risks, sources


def _confidence(risks: list[dict[str, Any]], sources: list[dict[str, Any]]) -> str:
    """Assign a simple confidence label based on data quality and retrieval evidence."""

    if any(r["risk_type"] == "data_quality" and r["severity"] == "high" for r in risks):
        return "medium"
    if len(sources) >= 3:
        return "high"
    if sources:
        return "medium-high"
    return "medium"


def run_agent(property_id: str, question: str) -> dict[str, Any]:
    """Run the full grounded agent flow for chat-style questions."""

    plan = select_agent_tools(property_id, question)
    latest_report_date = get_latest_report_date(property_id)
    tool_outputs = [
        execute_tool(tool["name"], property_id, question, tool.get("arguments", {}))
        for tool in plan["executed_plan"]
    ]
    
    metrics_used, risks, sources = _collect_context_from_tool_outputs(tool_outputs)

    # payload = {
    #     "question": question,
    #     "property_id": property_id,
    #     "property_name": _property_name(property_id),
    #     "latest_available_report_date": latest_report_date,
    #     "planner_type": plan["planner_type"],
    #     "fallback_used": plan["fallback_used"],
    #     "selected_tools": plan["selected_tools"],
    #     "executed_tools": [item["tool_name"] for item in tool_outputs],
    #     "tool_outputs": tool_outputs,
    #     "deterministic_metrics": metrics_used,
    #     "risks": risks,
    #     "retrieved_report_snippets": [
    #         {
    #             "source_file": s["source_file"],
    #             "report_date": s["report_date"],
    #             "property_id": s["property_id"],
    #             "property_name": s["property_name"],
    #             "chunk_index": s["chunk_index"],
    #             "snippet": s["snippet"],
    #             "score": s["score"],
    #         }
    #         for s in sources
    #     ],
    #     "tool_calls_used": [item["tool_name"] for item in tool_outputs],
    # }


    payload = {
        "question": question,
        "property_id": property_id,
        "property_name": _property_name(property_id),
        "latest_available_report_date": latest_report_date,
        "deterministic_metrics": metrics_used,
        "risks": risks,
        "retrieved_report_snippets": [
            {
                "source_file": s["source_file"],
                "report_date": s["report_date"],
                "property_id": s["property_id"],
                "property_name": s["property_name"],
                "chunk_index": s["chunk_index"],
                "snippet": s["snippet"],
                "score": s["score"],
            }
            for s in sources
        ],
        "tool_calls_used": [item["tool_name"] for item in tool_outputs],
    }

    answer = generate_grounded_response(payload)
    return {
        "answer": answer,
        "sources": [
            {
                "source_file": s["source_file"],
                "report_date": s["report_date"],
                "property_id": s["property_id"],
                "property_name": s["property_name"],
                "chunk_index": s["chunk_index"],
                "snippet": s["snippet"],
            }
            for s in sources
        ],
        "confidence": _confidence(risks, sources),
        "tool_calls": [item["tool_name"] for item in tool_outputs],
        "metrics_used": metrics_used,
        "planner_type": plan["planner_type"],
        "selected_tools": plan["selected_tools"],
        "executed_tools": [item["tool_name"] for item in tool_outputs],
        "fallback_used": plan["fallback_used"],
    }


def generate_investor_update(property_id: str) -> dict[str, Any]:
    """Generate a professional investor update using the same grounded agent path."""

    result = run_agent(property_id, "Draft an investor update for this property.")
    result["update"] = result.pop("answer")
    return result
