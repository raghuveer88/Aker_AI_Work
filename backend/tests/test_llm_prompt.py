"""Tests for LLM prompt guardrails and latest-report wording."""

from app.services.llm import SYSTEM_PROMPT


def test_llm_prompt_mentions_latest_available_report() -> None:
    assert "latest available operating report" in SYSTEM_PROMPT
    assert "Do not assume the report is from the current calendar week" in SYSTEM_PROMPT


def test_llm_prompt_disallows_markdown() -> None:
    assert "Do not use markdown" in SYSTEM_PROMPT
