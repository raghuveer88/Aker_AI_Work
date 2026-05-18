"""Tests for the allowlisted tool registry and agent fallback behavior."""

from __future__ import annotations

import pytest

from app.services import agent
from app.services.llm import LLMPlannerError
from app.services.tool_registry import TOOL_REGISTRY, validate_tool_calls


APPROVED_TOOLS = {
    "property_overview",
    "lease_expirations",
    "rent_upside",
    "maintenance_summary",
    "renovation_summary",
    "risk_summary",
    "data_quality",
    "latest_report_context",
    "semantic_report_search",
}


def test_tool_registry_contains_only_approved_tools() -> None:
    assert set(TOOL_REGISTRY) == APPROVED_TOOLS


def test_unknown_model_requested_tool_is_ignored() -> None:
    calls = validate_tool_calls(
        [
            {"name": "property_overview", "arguments": {}},
            {"name": "run_shell_command", "arguments": {"command": "dir"}},
            {"name": "raw_sql", "arguments": {"sql": "SELECT * FROM rent_roll"}},
        ]
    )
    assert calls == [{"name": "property_overview", "arguments": {}}]


def test_planner_failure_uses_deterministic_fallback(monkeypatch) -> None:
    def fail_planner(*args, **kwargs):
        raise LLMPlannerError("planner unavailable")

    monkeypatch.setattr(agent, "plan_tool_calls", fail_planner)
    plan = agent.select_agent_tools("canfield", "Which leases expire in the next 60 days?")
    executed_names = [item["name"] for item in plan["executed_plan"]]

    assert plan["planner_type"] == "deterministic_fallback"
    assert plan["fallback_used"] is True
    assert "lease_expirations" in executed_names


def test_latest_status_question_adds_latest_report_tool(monkeypatch) -> None:
    monkeypatch.setattr(
        agent,
        "plan_tool_calls",
        lambda *args, **kwargs: [{"name": "property_overview", "arguments": {}}],
    )
    plan = agent.select_agent_tools("canfield", "What is the latest status of this property?")
    executed_names = [item["name"] for item in plan["executed_plan"]]

    assert plan["planner_type"] == "openai_function_calling"
    assert "latest_report_context" in executed_names


def test_deterministic_fallback_selects_lease_and_rent_tools(monkeypatch) -> None:
    def fail_planner(*args, **kwargs):
        raise LLMPlannerError("planner unavailable")

    monkeypatch.setattr(agent, "plan_tool_calls", fail_planner)
    lease_plan = agent.select_agent_tools("harbor", "Which leases expire in the next 60 days?")
    rent_plan = agent.select_agent_tools("brookline", "Which units have the highest rent upside?")

    assert "lease_expirations" in [item["name"] for item in lease_plan["executed_plan"]]
    assert "rent_upside" in [item["name"] for item in rent_plan["executed_plan"]]


def test_run_agent_preserves_response_shape(monkeypatch) -> None:
    monkeypatch.setattr(
        agent,
        "select_agent_tools",
        lambda property_id, question: {
            "planner_type": "openai_function_calling",
            "fallback_used": False,
            "selected_tools": ["property_overview", "latest_report_context"],
            "executed_plan": [
                {"name": "property_overview", "arguments": {}},
                {"name": "risk_summary", "arguments": {}},
                {"name": "latest_report_context", "arguments": {"query": question, "limit": 4}},
            ],
        },
    )
    monkeypatch.setattr(agent, "get_latest_report_date", lambda property_id: "2026-05-14")

    def fake_execute(name, property_id, question, arguments=None):
        if name == "property_overview":
            return {
                "tool_name": name,
                "real_function_names": ["get_property_overview_metrics"],
                "output": {"occupancy_rate": 91.2, "leases_expiring_60d": 5},
            }
        if name == "risk_summary":
            return {"tool_name": name, "real_function_names": ["get_risks"], "output": []}
        return {
            "tool_name": name,
            "real_function_names": ["retrieve_latest_ops_report"],
            "output": [
                {
                    "source_file": "canfield_weekly_report_2026_05_14.txt",
                    "report_date": "2026-05-14",
                    "property_id": "canfield",
                    "property_name": "Canfield Park",
                    "chunk_index": 0,
                    "snippet": "Latest Building B context",
                    "score": 0.9,
                }
            ],
        }

    monkeypatch.setattr(agent, "execute_tool", fake_execute)
    monkeypatch.setattr(agent, "generate_grounded_response", lambda payload: "Clean dashboard answer")

    response = agent.run_agent("canfield", "What is the latest status?")

    assert response["answer"] == "Clean dashboard answer"
    assert response["sources"][0]["property_id"] == "canfield"
    assert response["planner_type"] == "openai_function_calling"
    assert response["selected_tools"] == ["property_overview", "latest_report_context"]
    assert response["executed_tools"] == ["property_overview", "risk_summary", "latest_report_context"]
    assert response["fallback_used"] is False
    assert "metrics_used" in response
