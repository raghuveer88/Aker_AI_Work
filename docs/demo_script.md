# 3-Minute Interview Demo Script

Audience: Head of AI & Platforms at a real estate company

## Script

I built this as an internal AI platform for multifamily operations, not as a generic chatbot. The business problem is that asset managers need fast answers across rent roll, maintenance, renewals, renovations, and weekly operating commentary, but the numbers have to be reliable enough for real decisions.

The core architectural decision is separating structured and unstructured data. Rent roll, renewals, maintenance tickets, and renovation tracker data are loaded into SQLite and analyzed with deterministic Pandas tools. Operating reports are chunked, embedded locally with `sentence-transformers/all-MiniLM-L6-v2`, and indexed in ChromaDB.

That means occupancy, rent upside, expiring leases, maintenance counts, and risk flags are never calculated by the LLM. OpenAI function calling is used for tool selection, but the backend validates every requested tool against an allowlist and executes only deterministic functions. The final LLM call receives already-computed metrics, deterministic risk outputs, and retrieved report snippets, then writes the final business explanation.

In the UI, I start on Diagnostics because it proves the system is real. You can see row counts, ChromaDB chunk counts, the local embedding model, the OpenAI model, and a retrieval test. The retrieval endpoint filters by `property_id`, so a Canfield Park question cannot accidentally use Harbor Ridge context.

One RAG issue I noticed was that synthetic weekly reports were too similar, which can confuse semantic retrieval. I improved this by making reports more property-specific, filtering retrieval by property_id, attaching report_date metadata, and preferring the latest available report for current-status questions.

Next, on Overview, the dashboard shows operational metric cards, a deterministic executive summary, top risk cards, and recommended actions. Canfield Park surfaces Building B HVAC and water-related maintenance clustering. Harbor Ridge shows renewal exposure. Brookline Hall shows rent upside in renovated 2BR units. Cedar Run shows renovation delay and data-quality concerns.

On Ask AI, the agent uses OpenAI function calling as the primary planner. A question like "What are the top risks from the latest available report?" lets the model select tools such as risk_summary and latest_report_context, but the backend validates those against the registry before executing anything. The first version used keyword routing for simplicity. I upgraded it to OpenAI function calling so the model can select tools based on natural language. The backend still validates every requested tool against an allowlist and executes only deterministic functions. This gives the flexibility of an agentic workflow while preserving reliability and safety.

A deterministic fallback tool plan remains if tool planning fails or returns no valid allowlisted tools. The system does not assume there is always a report for the current calendar week; it uses the latest available operating report for the selected property. The response includes the answer, confidence, report-dated source snippets, selected tools, executed tools, fallback status, and metrics used, so the user can inspect grounding.

The Rent Roll page shows unit-level rent upside from deterministic calculations. The Risks page groups rule-based risk cards by severity. The Investor Update page turns the grounded operating context into a professional update that an asset manager could review before sending.

From a deployment standpoint, the backend is FastAPI, the frontend is Angular, and the whole project can run through Docker Compose. Tests cover metrics, risk rules, retriever property filtering, API smoke paths, and the missing OpenAI key behavior.

The main production tradeoffs are that this uses SQLite and local ChromaDB for portability, and rule-based routing for transparency. In production I would add auth, audit logs, scheduled ingestion, data freshness SLAs, a stronger eval harness, and connectors to Yardi, SharePoint, Juniper Square, Slack, Gmail, Microsoft 365, Fireflies, and monday.com.

The key point is that this demonstrates the platform pattern I would use in a real estate AI product: deterministic tools for trusted numbers, RAG for qualitative context, source grounding for trust, and OpenAI for synthesis rather than unsupported calculation.
