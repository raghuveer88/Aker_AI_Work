"""Text cleaning helpers for RAG snippets and generated responses."""

from __future__ import annotations

import re


def compact_whitespace(value: str) -> str:
    """Collapse repeated whitespace so snippets render cleanly in the UI."""

    return re.sub(r"\s+", " ", value or "").strip()


def plain_text_llm_output(value: str) -> str:
    """Remove common markdown artifacts from model output.

    The prompt asks for dashboard-ready plain text, but this final cleanup keeps
    the UI polished if the model still returns a stray markdown marker.
    """

    cleaned = value.replace("**", "").replace("__", "")
    cleaned = re.sub(r"^#+\s*", "", cleaned, flags=re.MULTILINE)
    cleaned = cleaned.replace("```", "")
    return cleaned.strip()

