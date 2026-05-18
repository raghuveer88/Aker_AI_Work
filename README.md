# Multifamily Operations Intelligence Agent

A full-stack AI dashboard for analyzing multifamily property operations. The app combines structured property data with weekly operating reports to help teams review occupancy, rent upside, renewal risk, maintenance issues, and property-level performance in one place.

## What It Does

Multifamily operations data is usually spread across rent rolls, maintenance trackers, renewal files, renovation updates, and weekly reports. This project brings those sources together and provides a grounded AI assistant that can answer property-specific questions about each property.

The system keeps important numbers deterministic and uses the LLM only to explain results in clear business language.

## Features

- Property overview dashboard with occupancy, vacancy, rent upside, and risk metrics
- AI assistant for asking questions about a selected property
- Retrieval over weekly operating reports using ChromaDB
- Property-filtered report search to avoid mixing context across properties
- Deterministic metrics using Pandas, SQL, and backend services
- Risk detection for maintenance clusters, renewal exposure, rent leakage, renovation delays, and data quality issues
- Investor update generation from structured metrics and report context
- Diagnostics page to inspect ingestion, retrieval, sources, confidence, and tool calls
- Docker Compose setup for local development

## Tech Stack

**Backend:** Python, FastAPI, SQLite, SQLAlchemy, Pandas, ChromaDB, sentence-transformers, OpenAI, pytest

**Frontend:** Angular, TypeScript, Angular Router, Angular services, custom CSS

**Infra:** Docker, Docker Compose

## Architecture

```text
CSV files                    Weekly reports
   |                               |
   v                               v
Pandas cleaning              Text chunking
   |                               |
   v                               v
SQLite tables                Local embeddings
   |                               |
   v                               v
Metrics and risk tools       ChromaDB
   |                               |
   +----------- AI assistant -------+
                  |
                  v
        Grounded business response
                  |
                  v
             Angular dashboard
```

## How It Works

1. CSV files are loaded from the `data/` folder.
2. Structured data is cleaned and stored in SQLite.
3. Weekly operating reports are chunked and embedded locally.
4. ChromaDB stores report chunks with property metadata.
5. The frontend lets the user select a property and ask questions.
6. Backend tools calculate metrics and risks deterministically.
7. The LLM receives grounded tool outputs and retrieved report snippets.
8. The final answer includes sources, confidence, and metrics used.

## Why Deterministic Metrics Matter

The LLM does not calculate occupancy, rent upside, expiring leases, maintenance counts, renovation counts, or risk flags.

Those values come from backend logic in the metrics and risk engine. This keeps business-critical numbers auditable while still allowing the AI assistant to explain the results clearly.

## Main Pages

- **Overview:** property health, key metrics, risks, and recommended actions
- **Ask AI:** grounded property Q&A with sources and confidence
- **Rent Roll:** unit-level rent data and rent upside
- **Risks:** risk cards grouped by severity
- **Investor Update:** generated property summary
- **Diagnostics:** ingestion status, retrieval test, and system checks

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

## Run Locally

### Prerequisites

Make sure you have these installed:

- Python 3.10+
- Node.js and npm
- Git

### 1. Clone the Repository

```bash
git clone <your-repo-url>
cd <your-project-folder>
```

### 2. Start the Backend

```bash
cd backend

python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
```

Create a `.env` file inside the `backend` folder:

```env
OPENAI_API_KEY=your_openai_api_key
OPENAI_MODEL=gpt-4o-mini
EMBEDDING_PROVIDER=local
LOCAL_EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
DATABASE_URL=sqlite:///./multifamily_ops.db
CHROMA_PERSIST_DIR=./chroma_db
```

Run the backend server:

```bash
uvicorn app.main:app --reload
```

The backend will run at:

```text
http://localhost:8000
```

You can check if it is running by opening:

```text
http://localhost:8000/health
```

### 3. Start the Frontend

Open a new terminal from the project root and run:

```bash
cd frontend
npm install
npm start
```

The frontend will run at:

```text
http://localhost:4200
```

### 4. Load the Data

After both backend and frontend are running:

1. Open `http://localhost:4200`
2. Go to the **Diagnostics** page
3. Click **Run Ingestion**

This loads the CSV files into SQLite and indexes the weekly operating reports into ChromaDB.

## Run with Docker

Create a `.env` file from `.env.example` and add your OpenAI key:

```env
OPENAI_API_KEY=your_openai_api_key
OPENAI_MODEL=gpt-4o-mini
EMBEDDING_PROVIDER=local
LOCAL_EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
DATABASE_URL=sqlite:///./multifamily_ops.db
CHROMA_PERSIST_DIR=./chroma_db
```

Then run:

```bash
docker compose up --build
```

Backend:

```text
http://localhost:8000
```

Frontend:

```text
http://localhost:4200
```




