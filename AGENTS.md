# AGENTS.md

## Project Overview

Multifamily Operations Intelligence Agent is a full-stack AI platform prototype for multifamily real estate operations. It combines structured property data, weekly operating report retrieval, deterministic risk rules, and OpenAI final-response synthesis.

## Backend Commands

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Frontend Commands

```bash
cd frontend
npm install
npm start
```

## Test Commands

```bash
python -m pytest backend/tests
```

## Docker Commands

```bash
docker compose up --build
```





## Architecture Notes

- CSV files load into SQLite.
- Weekly report text chunks load into ChromaDB.
- `sentence-transformers/all-MiniLM-L6-v2` provides local embeddings.
- The agent uses OpenAI function calling to select safe public tools, validates them against `TOOL_REGISTRY`, executes deterministic backend functions, retrieves property-filtered report snippets, then calls OpenAI for final synthesis.
- A deterministic fallback tool plan remains if OpenAI tool planning fails or returns no valid allowlisted tools.
- Angular shows metrics, sources, confidence, tool calls, and diagnostics.

## Critical Guardrails

- The LLM must not calculate business-critical metrics.
- OpenAI function calling may choose tools, but only allowlisted backend tools may execute.
- Occupancy, rent upside, expiring leases, maintenance counts, renovation counts, and risk cards must come from deterministic code.
- Retrieved chunks must always be filtered by `property_id`.
- Do not use OpenAI embeddings. Use local sentence-transformer embeddings only.
- Do not add mock LLM responses. If `OPENAI_API_KEY` is missing, return the controlled API error.
