# Multifamily Operations Intelligence Agent

An interview-ready full-stack AI platform prototype for multifamily real estate operations. It helps asset managers, property teams, and leadership review property health, risk, rent upside, renewal exposure, maintenance clusters, and investor-ready updates.

## Problem Statement

Multifamily operators often have structured data in rent rolls, maintenance systems, renewal trackers, and renovation trackers, while weekly operating commentary lives in unstructured reports. Generic chatbots are risky here because they can invent numbers. This project separates deterministic calculations from LLM synthesis so business-critical metrics stay auditable.

## Why This Matters

Asset managers need fast answers to questions like:

- Which property needs attention based on the latest available operating report?
- Are renewal expirations becoming a revenue risk?
- Where is rent upside concentrated?
- Are maintenance issues clustered by building or category?
- Is the data reliable enough to recommend action?

This app turns those workflows into a grounded internal AI platform, not a generic chatbot.

## Key Features

- FastAPI backend with SQLite structured storage
- Pandas/SQL deterministic metrics for occupancy, rent upside, expiring leases, maintenance counts, and renovation progress
- Rule-based risk engine for maintenance clusters, renewal exposure, rent leakage, renovation delays, and data quality
- ChromaDB vector search over weekly operating reports
- OpenAI function calling for safe tool selection
- Allowlisted backend tool registry that maps public tool names to deterministic Python functions
- Local sentence-transformer embeddings using `sentence-transformers/all-MiniLM-L6-v2`
- OpenAI only for final natural-language synthesis
- Angular enterprise-style dashboard with Overview, Ask AI, Rent Roll, Risks, Investor Update, and Diagnostics pages
- Source citations, confidence labels, tool call traces, and metrics-used inspection
- Docker Compose support
- Pytest coverage for metrics, risk rules, retrieval, API behavior, and missing OpenAI key handling

## Architecture

```text
CSV files                      Weekly operating reports
  |                                      |
  v                                      v
Pandas cleaning                  Text chunking
  |                                      |
  v                                      v
SQLite tables                 Local sentence-transformer embeddings
  |                                      |
  v                                      v
Deterministic tools              ChromaDB collection
  |                                      |
  +------ OpenAI function-calling planner ------+
                    |
                    v
      Allowlisted backend tool execution
                    |
                    v
      Grounded prompt with tool outputs and sources
                    |
                    v
       OpenAI final plain-text synthesis
                    |
                    v
          FastAPI response to Angular UI
```

## Tech Stack

Backend: Python, FastAPI, SQLite, SQLAlchemy, Pandas, ChromaDB, sentence-transformers, OpenAI, pytest

Frontend: Angular, TypeScript, Angular Router, Angular services, custom CSS

Infrastructure: Docker, Docker Compose

## Data Flow

1. `POST /ingest` reads CSVs from `data/`.
2. Structured rows are cleaned and loaded into SQLite.
3. Weekly reports in `data/ops_reports/` are chunked.
4. Chunks are embedded locally with `sentence-transformers/all-MiniLM-L6-v2`.
5. Chunks are stored in a persistent ChromaDB collection.
6. User selects a property in Angular.
7. The backend calculates metrics and risks deterministically.
8. The retriever fetches property-filtered report snippets.
9. OpenAI generates the final business-friendly answer from grounded context only.

## RAG Pipeline

The RAG layer is only for qualitative report context. `retrieve_ops_reports(property_id, query)` applies a ChromaDB metadata filter:

```python
where={"property_id": property_id}
```

That prevents a Canfield Park question from citing Harbor Ridge reports.

For current-status questions, the agent uses `get_latest_report_date(property_id)` and `retrieve_latest_ops_report(property_id, query)`. It does not assume there is always a report for the current calendar week. It prefers chunks from the latest available operating report for the selected property, and includes one or two prior report chunks only when the question asks about recent change or comparison.

## Tool-Using Agent

The app is now a tool-using RAG agent, not a basic RAG chatbot. OpenAI function calling is used for tool selection: the model sees safe public tool names such as `property_overview`, `lease_expirations`, `rent_upside`, `risk_summary`, `latest_report_context`, and `semantic_report_search`.

The backend validates every requested tool against `TOOL_REGISTRY` before execution. Unknown tools are ignored, property_id comes from the API request rather than the model, lease windows are limited to 30/60/90 days, top-unit limits are capped, and retrieval always filters by property_id. The executed tools map to existing deterministic functions such as `get_property_overview_metrics`, `get_expiring_leases`, `calculate_rent_upside`, `get_top_rent_upside_units`, `get_maintenance_summary`, `get_renovation_summary`, `get_risks`, `detect_data_quality_risks`, `retrieve_latest_ops_report`, and `retrieve_ops_reports`.

A deterministic fallback tool plan remains as a reliability fallback if OpenAI tool planning fails or returns no valid allowlisted tools.

## Deterministic Tools vs LLM Synthesis

The LLM does not calculate:

- occupancy
- vacant units
- rent upside
- expiring leases
- maintenance counts
- renovation counts
- risk flags

Those values come from `backend/app/services/metrics.py` and `backend/app/services/risk_engine.py`. OpenAI receives only summarized tool outputs and retrieved snippets, then writes a concise plain-text explanation.

## Risk Engine

The deterministic risk engine flags:

- maintenance clusters: 4 or more active recent tickets in the same building/category
- renewal exposure: many leases expiring in 60 days with low renewal probability
- rent leakage: occupied/notice units more than $150 below market
- renovation delays: delayed or overdue projects
- data quality: duplicate units, missing lease ends, negative rents, invalid statuses, missing property identifiers

## API Endpoints

- `GET /health`
- `POST /ingest`
- `GET /properties`
- `GET /properties/{property_id}/overview`
- `GET /properties/{property_id}/rent-roll`
- `GET /properties/{property_id}/risks`
- `POST /chat`
- `POST /generate-investor-update`
- `GET /diagnostics`
- `POST /diagnostics/retrieve`

## Angular UI Walkthrough

- Overview: metric cards, executive summary, top risks, recommended actions
- Ask AI: demo prompts, grounded answer, sources, confidence, tool calls, metrics used
- Rent Roll: total upside, top upside unit, searchable/filterable unit table
- Risks: risk cards grouped by severity
- Investor Update: one-click investor update generation
- Diagnostics: ingestion status, row counts, Chroma chunk count, embedding model, retrieval test

## Setup

Backend:

```bash
cd backend
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Frontend:

```bash
cd frontend
npm install
npm start
```

Generate sample data again if needed:

```bash
python scripts/generate_sample_data.py
```

Then open `http://localhost:4200`, go to Diagnostics, and click Run Ingestion.

## Docker

Create a `.env` file from `.env.example`, set `OPENAI_API_KEY`, then run:

```bash
docker compose up --build
```

Backend runs on `http://localhost:8000`. Frontend runs on `http://localhost:4200`.

## Environment Variables

- `OPENAI_API_KEY`: required for `/chat` and `/generate-investor-update`
- `OPENAI_MODEL`: defaults to `gpt-4o-mini`
- `EMBEDDING_PROVIDER`: `local`
- `LOCAL_EMBEDDING_MODEL`: defaults to `sentence-transformers/all-MiniLM-L6-v2`
- `DATABASE_URL`: defaults to `sqlite:///./multifamily_ops.db`
- `CHROMA_PERSIST_DIR`: defaults to `./chroma_db`
- `LANGSMITH_TRACING`: optional tracing flag, set to `true` to trace OpenAI planner/final-response calls
- `LANGSMITH_ENDPOINT`: defaults to `https://api.smith.langchain.com`
- `LANGSMITH_API_KEY`: optional LangSmith API key
- `LANGSMITH_PROJECT`: optional LangSmith project name, for example `Aker AI`

If `OPENAI_API_KEY` is missing, AI endpoints return:

```text
OPENAI_API_KEY is not configured. Please set it in your environment.
```

## Demo Prompts

- What is the latest status of this property?
- What are the top risks from the latest available report?
- What changed compared with the previous report?
- Which leases expire in the next 60 days?
- Which units have the highest rent upside?
- Is the data reliable enough to make a recommendation?
- Draft an investor update for Canfield Park.
- Which property needs the most attention?

## Example Response Style

```text
Based on the latest available operating report dated 2026-05-14, Canfield Park is stable overall but Building B needs attention.

Occupancy:
Current occupancy is 86.2%, with 8 vacant units and 6 make-ready units.

Key risks:
1. Building B has a cluster of HVAC and water-related tickets.
2. Several leases expire in the next 60 days.
3. Monthly rent upside remains available in occupied and notice units.

Recommended actions:
1. Schedule a vendor inspection for Building B.
2. Prioritize renewal outreach for near-term expirations.
3. Review top upside units before finalizing renewal offers.

Confidence:
High for structured metrics. Medium for maintenance root cause because vendor inspection data is not included.

Sources used:
canfield_weekly_report_2026_05_14.txt, report date 2026-05-14
rent_roll.csv
maintenance_tickets.csv
renewals.csv
```

## Tests

```bash
python -m pytest backend/tests
```

Current local result: `26 passed`.

## Design Decisions and Tradeoffs

- Structured and unstructured data are separated because they need different reliability treatment.
- Metrics are deterministic because operational and investor-facing numbers must be auditable.
- RAG is used for qualitative report context, not arithmetic.
- OpenAI function calling chooses tools, but deterministic backend functions still calculate exact business metrics.
- The backend validates and executes only allowlisted tools from the registry.
- The system does not assume there is always a report for the current calendar week. For current-status questions, it uses the latest available operating report for the selected property.
- Local embeddings avoid OpenAI embedding API cost.
- ChromaDB is lightweight and easy to run locally for a prototype.
- The agent uses OpenAI function calling for tool selection, with a deterministic fallback tool plan for reliability.
- SQLite keeps the demo portable; production would likely use Postgres or a warehouse.

## Production Extensions

- Connect to Yardi, RealPage, Entrata, SharePoint, Juniper Square, Slack, Fireflies, Gmail, Microsoft 365, and monday.com
- Add auth, RBAC, audit logging, and tenant isolation
- Replace SQLite with Postgres or Snowflake
- Add scheduled ingestion jobs and freshness checks
- Add eval datasets for answer grounding and risk classification
- Add human approval workflows for investor updates
- Add observability for retrieval quality, model latency, and prompt versions

## Interview Talking Points

- “I separated structured metrics from unstructured operating context.”
- “All business-critical numbers come from deterministic SQL/Pandas tools.”
- “RAG is used only for qualitative evidence from weekly reports.”
- "The first version used keyword routing for simplicity. I upgraded it to OpenAI function calling so the model can select tools based on natural language. The backend still validates every requested tool against an allowlist and executes only deterministic functions. This gives the flexibility of an agentic workflow while preserving reliability and safety."
- “I used local sentence-transformer embeddings to avoid embedding API cost.”
- “OpenAI is only used for final language synthesis.”
- “The UI shows tool calls, sources, confidence, and metrics used so it feels like an internal platform.”
- “The diagnostics page proves the ingestion and retrieval pipeline are real.”
- “Data quality risks are first-class because bad source data should reduce confidence.”

## Latest-Report RAG Talking Points

- One RAG issue I noticed was that synthetic weekly reports were too similar, which can confuse semantic retrieval. I improved this by making reports more property-specific, filtering retrieval by property_id, attaching report_date metadata, and preferring the latest available report for current-status questions.
- The system does not assume there is always a report for the current calendar week. For current-status questions, it uses the latest available operating report for the selected property.

## Limitations

- Synthetic data only
- The fallback tool plan is intentionally simple and deterministic
- ChromaDB and SQLite are local single-node services
- No authentication or user-level permissions
- No streaming responses
- No production eval harness beyond unit/smoke tests
