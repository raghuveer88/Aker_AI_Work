"""OpenAI final-response generation for grounded operating analysis.

OpenAI is used only after deterministic tools and RAG retrieval have already
produced the facts. If the API key is missing, the service raises a controlled
error instead of returning a fake response.
"""

from __future__ import annotations

import json
from typing import Any, Callable

from app.config import settings
from app.utils.text import plain_text_llm_output


class LLMConfigurationError(RuntimeError):
    """Raised when OpenAI is required but not configured."""


class LLMPlannerError(RuntimeError):
    """Raised when OpenAI tool selection cannot produce a usable plan."""


SYSTEM_PROMPT = """You are an AI operations analyst for multifamily real estate.
You help asset managers and property operations teams understand property performance.
Use deterministic tool outputs for all numbers.
Use retrieved operating report chunks only for qualitative context.
For current-status questions, use the latest available operating report for the selected property.
Do not assume the report is from the current calendar week.
Refer to it as "latest available operating report" unless the exact report date is shown.
Include the report date in the response when useful.
Do not invent occupancy, rent, lease, maintenance, or renovation numbers.
Do not invent missing report dates or operational details.
If data is missing, say what is missing.
Always include:
- concise answer
- supporting evidence
- recommended actions
- confidence level
- sources used

Formatting rules:
Return clean plain text only.
Do not use markdown.
Do not use markdown headings, bold text, markdown tables, code blocks, or decorative symbols.
Do not use hyphen bullets or asterisk bullets.
Use short section labels followed by concise sentences.
Use numbered recommendations only when it improves readability.
"""


def _langsmith_enabled() -> bool:
    """Return whether LangSmith tracing is enabled by environment settings."""

    return settings.langsmith_tracing.lower() == "true" and bool(settings.langsmith_api_key)


def _traceable(name: str) -> Callable:
    """Return LangSmith's traceable decorator when installed, otherwise a no-op.

    This keeps local tests and installs stable even before `langsmith` is
    installed, while enabling traces automatically when the package and env vars
    are present.
    """

    if not _langsmith_enabled():
        return lambda func: func
    try:
        from langsmith import traceable

        return traceable(name=name)
    except Exception:
        return lambda func: func


def _openai_client():
    """Create an OpenAI client and wrap it for LangSmith tracing when enabled."""

    from openai import OpenAI

    client = OpenAI(api_key=settings.openai_api_key)
    if not _langsmith_enabled():
        return client
    try:
        from langsmith.wrappers import wrap_openai

        return wrap_openai(client)
    except Exception:
        return client


@_traceable("plan_tool_calls")
def plan_tool_calls(
    question: str,
    property_id: str,
    property_name: str,
    tools: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Use OpenAI function calling to select allowlisted backend tools.

    The model only chooses safe public tool names and arguments. The agent still
    validates every requested tool against the backend registry before executing.
    """

    if not settings.openai_api_key:
        raise LLMConfigurationError(
            "OPENAI_API_KEY is not configured. Please set it in your environment."
        )

    try:
        client = _openai_client()
        response = client.chat.completions.create(
            model=settings.openai_model,
            temperature=0,
            tools=tools,
            tool_choice="auto",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a planner for a multifamily operations agent. "
                        "Select only the provided tools needed to answer the user's question. "
                        "Do not calculate business metrics yourself. "
                        "For latest/current/status/top risks/update/investor update/change questions, "
                        "select latest_report_context. For historical report search, select semantic_report_search. "
                        "Never invent property_id values or request tools that are not provided."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"Selected property_id: {property_id}\n"
                        f"Selected property_name: {property_name}\n"
                        f"Question: {question}"
                    ),
                },
            ],
        )
        message = response.choices[0].message
        tool_calls = getattr(message, "tool_calls", None) or []
        planned: list[dict[str, Any]] = []
        for call in tool_calls:
            raw_arguments = call.function.arguments or "{}"
            try:
                arguments = json.loads(raw_arguments)
            except json.JSONDecodeError:
                arguments = {}
            planned.append({"name": call.function.name, "arguments": arguments})
        return planned
    except LLMConfigurationError:
        raise
    except Exception as exc:
        raise LLMPlannerError(str(exc)) from exc


@_traceable("generate_grounded_response")
def generate_grounded_response(payload: dict[str, Any]) -> str:
    """Call OpenAI to synthesize already-computed metrics and retrieved context."""

    if not settings.openai_api_key:
        raise LLMConfigurationError(
            "OPENAI_API_KEY is not configured. Please set it in your environment."
        )

    client = _openai_client()
    user_payload = json.dumps(payload, indent=2, default=str)
    response = client.chat.completions.create(
        model=settings.openai_model,
        temperature=0.2,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    "Create a concise dashboard-ready answer from this grounded context. "
                    "Do not add any numbers that are not present in the payload.\n\n"
                    f"{user_payload}"
                ),
            },
        ],
    )
    return plain_text_llm_output(response.choices[0].message.content or "")
