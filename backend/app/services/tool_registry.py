"""Allowlisted backend tools available to the OpenAI planner.

The LLM only sees stable public tool names and JSON schemas from this registry.
The backend controls the actual Python functions, validates arguments, and
always injects the request property_id instead of trusting model-provided IDs.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from app.services import metrics
from app.services.retriever import retrieve_latest_ops_report, retrieve_ops_reports
from app.services.risk_engine import detect_data_quality_risks, get_risks


SAFE_DAY_WINDOWS = {30, 60, 90}
MAX_TOP_UNITS = 10
MAX_RETRIEVAL_K = 5


@dataclass(frozen=True)
class ToolSpec:
    """Definition for one safe planner-visible tool."""

    name: str
    description: str
    parameters: dict[str, Any]
    real_function_names: list[str]
    callable: Callable[[str, str, dict[str, Any]], Any]


def _known_property_ids() -> set[str]:
    """Return loaded property IDs for request-level property validation."""

    return {item["property_id"] for item in metrics.get_properties()}


def validate_property_id(property_id: str) -> str:
    """Validate the request property_id against loaded properties when available."""

    known = _known_property_ids()
    if known and property_id not in known:
        raise ValueError(f"Unknown property_id: {property_id}")
    return property_id


def _safe_days(arguments: dict[str, Any]) -> int:
    """Return an allowed lease-expiration window, defaulting to 60 days."""

    try:
        days = int(arguments.get("days", 60))
    except (TypeError, ValueError):
        return 60
    return days if days in SAFE_DAY_WINDOWS else 60


def _safe_limit(arguments: dict[str, Any], default: int = MAX_TOP_UNITS) -> int:
    """Return a bounded row/chunk limit for tools that accept limits."""

    try:
        limit = int(arguments.get("limit", default))
    except (TypeError, ValueError):
        return default
    return max(1, min(limit, default))


def _safe_query(question: str, arguments: dict[str, Any]) -> str:
    """Use a short model-provided query or fall back to the original question."""

    query = arguments.get("query")
    if not isinstance(query, str) or not query.strip():
        query = question
    return query.strip()[:500]


def _property_overview(property_id: str, question: str, arguments: dict[str, Any]) -> dict[str, Any]:
    """Wrap get_property_overview_metrics as a planner-safe tool."""

    return metrics.get_property_overview_metrics(property_id)


def _lease_expirations(property_id: str, question: str, arguments: dict[str, Any]) -> dict[str, Any]:
    """Wrap get_expiring_leases with a controlled days argument."""

    return metrics.get_expiring_leases(property_id, days=_safe_days(arguments))


def _rent_upside(property_id: str, question: str, arguments: dict[str, Any]) -> dict[str, Any]:
    """Return aggregate rent upside plus bounded top unit details."""

    limit = _safe_limit(arguments, default=MAX_TOP_UNITS)
    return {
        "rent_upside": metrics.calculate_rent_upside(property_id),
        "top_units": metrics.get_top_rent_upside_units(property_id, limit=limit),
    }


def _maintenance_summary(property_id: str, question: str, arguments: dict[str, Any]) -> dict[str, Any]:
    """Wrap get_maintenance_summary as a planner-safe tool."""

    return metrics.get_maintenance_summary(property_id)


def _renovation_summary(property_id: str, question: str, arguments: dict[str, Any]) -> dict[str, Any]:
    """Wrap get_renovation_summary as a planner-safe tool."""

    return metrics.get_renovation_summary(property_id)


def _risk_summary(property_id: str, question: str, arguments: dict[str, Any]) -> list[dict[str, Any]]:
    """Wrap get_risks as a planner-safe tool."""

    return get_risks(property_id)


def _data_quality(property_id: str, question: str, arguments: dict[str, Any]) -> list[dict[str, Any]]:
    """Wrap detect_data_quality_risks as a planner-safe tool."""

    return detect_data_quality_risks(property_id)


def _latest_report_context(property_id: str, question: str, arguments: dict[str, Any]) -> list[dict[str, Any]]:
    """Retrieve latest-report context while keeping property_id fixed."""

    return retrieve_latest_ops_report(
        property_id,
        _safe_query(question, arguments),
        k=_safe_limit(arguments, default=4),
    )


def _semantic_report_search(property_id: str, question: str, arguments: dict[str, Any]) -> list[dict[str, Any]]:
    """Run property-filtered semantic report retrieval."""

    return retrieve_ops_reports(
        property_id,
        _safe_query(question, arguments),
        k=_safe_limit(arguments, default=4),
    )


TOOL_REGISTRY: dict[str, ToolSpec] = {
    "property_overview": ToolSpec(
        name="property_overview",
        description="Get deterministic overview metrics such as occupancy, vacancies, make-ready units, lease expirations, rent upside, maintenance counts, and overall risk level.",
        parameters={"type": "object", "properties": {}, "additionalProperties": False},
        real_function_names=["get_property_overview_metrics"],
        callable=_property_overview,
    ),
    "lease_expirations": ToolSpec(
        name="lease_expirations",
        description="Get deterministic lease expirations for the selected property. Use for renewal, lease expiration, and exposure questions.",
        parameters={
            "type": "object",
            "properties": {"days": {"type": "integer", "enum": [30, 60, 90], "default": 60}},
            "additionalProperties": False,
        },
        real_function_names=["get_expiring_leases"],
        callable=_lease_expirations,
    ),
    "rent_upside": ToolSpec(
        name="rent_upside",
        description="Calculate deterministic rent upside and return the highest-upside occupied or notice units.",
        parameters={
            "type": "object",
            "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": MAX_TOP_UNITS, "default": MAX_TOP_UNITS}},
            "additionalProperties": False,
        },
        real_function_names=["calculate_rent_upside", "get_top_rent_upside_units"],
        callable=_rent_upside,
    ),
    "maintenance_summary": ToolSpec(
        name="maintenance_summary",
        description="Get deterministic open maintenance counts by category, building, and priority.",
        parameters={"type": "object", "properties": {}, "additionalProperties": False},
        real_function_names=["get_maintenance_summary"],
        callable=_maintenance_summary,
    ),
    "renovation_summary": ToolSpec(
        name="renovation_summary",
        description="Get deterministic renovation counts and expected rent lift by status.",
        parameters={"type": "object", "properties": {}, "additionalProperties": False},
        real_function_names=["get_renovation_summary"],
        callable=_renovation_summary,
    ),
    "risk_summary": ToolSpec(
        name="risk_summary",
        description="Get deterministic risk cards for maintenance clusters, renewal exposure, rent leakage, renovation delays, and data quality.",
        parameters={"type": "object", "properties": {}, "additionalProperties": False},
        real_function_names=["get_risks"],
        callable=_risk_summary,
    ),
    "data_quality": ToolSpec(
        name="data_quality",
        description="Get deterministic data-quality findings for the selected property.",
        parameters={"type": "object", "properties": {}, "additionalProperties": False},
        real_function_names=["detect_data_quality_risks"],
        callable=_data_quality,
    ),
    "latest_report_context": ToolSpec(
        name="latest_report_context",
        description="Retrieve latest available operating report context for current status, recent update, top risks, investor update, or what changed questions.",
        parameters={
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "limit": {"type": "integer", "minimum": 1, "maximum": MAX_RETRIEVAL_K, "default": 4},
            },
            "additionalProperties": False,
        },
        real_function_names=["retrieve_latest_ops_report"],
        callable=_latest_report_context,
    ),
    "semantic_report_search": ToolSpec(
        name="semantic_report_search",
        description="Search operating reports semantically for historical or general qualitative context, always filtered to the selected property.",
        parameters={
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "limit": {"type": "integer", "minimum": 1, "maximum": MAX_RETRIEVAL_K, "default": 4},
            },
            "additionalProperties": False,
        },
        real_function_names=["retrieve_ops_reports"],
        callable=_semantic_report_search,
    ),
}


def tool_schemas() -> list[dict[str, Any]]:
    """Return OpenAI-compatible function tool schemas."""

    return [
        {
            "type": "function",
            "function": {
                "name": spec.name,
                "description": spec.description,
                "parameters": spec.parameters,
            },
        }
        for spec in TOOL_REGISTRY.values()
    ]


def validate_tool_calls(raw_calls: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Filter model-requested tools to the allowlist and normalized arguments."""

    valid: list[dict[str, Any]] = []
    seen: set[str] = set()
    for call in raw_calls:
        name = call.get("name")
        if name not in TOOL_REGISTRY or name in seen:
            continue
        arguments = call.get("arguments")
        valid.append({"name": name, "arguments": arguments if isinstance(arguments, dict) else {}})
        seen.add(name)
    return valid


def execute_tool(name: str, property_id: str, question: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
    """Execute one allowlisted tool and return a traceable tool output."""

    validate_property_id(property_id)
    if name not in TOOL_REGISTRY:
        raise ValueError(f"Tool is not allowlisted: {name}")
    spec = TOOL_REGISTRY[name]
    output = spec.callable(property_id, question, arguments or {})
    return {
        "tool_name": name,
        "real_function_names": spec.real_function_names,
        "output": output,
    }

