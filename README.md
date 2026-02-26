# 🔍 Financial Document Analyzer

An AI-powered financial document analysis system built with **CrewAI**, **FastAPI**, and **LangChain**. Upload any financial PDF (earnings reports, annual reports, investor updates) and receive structured analysis from a pipeline of specialized AI agents.

---

## 📋 Table of Contents

1. [Project Overview](files/README.md#project-overview)
2. [Bugs Found & Fixed](files/README.md#bugs-found--fixed)
3. [Setup & Installation](files/README.md#setup--installation)
4. [Usage](files/README.md#usage)
5. [API Documentation](files/README.md#api-documentation)
6. [Bonus Features](files/README.md#bonus-features)
7. [Architecture](files/README.md#architecture)

---

## Project Overview

This system uses a multi-agent CrewAI pipeline:

| Agent | Role |
|---|---|
| **Verifier** | Confirms the uploaded file is a legitimate financial document |
| **Financial Analyst** | Extracts and analyzes financial metrics from the document |
| **Investment Advisor** | Provides document-grounded investment insights |
| **Risk Assessor** | Produces a calibrated risk matrix based on actual figures |

---

## Bugs Found & Fixed

There were **19 bugs** in total: **10 deterministic** (code crashes) and **9 prompt engineering** (harmful/useless LLM output).

---

### 🔴 Deterministic Bugs (Code Crashes)

#### Bug 1 — `agents.py` line 12: `llm = llm` (NameError)
**Problem:** The variable `llm` was assigned to itself before being defined anywhere. Python raises `NameError: name 'llm' is not defined` on import — the server never starts.

```python
# BROKEN
llm = llm

# FIXED
from langchain_google_genai import ChatGoogleGenerativeAI
llm = ChatGoogleGenerativeAI(model="gemini-1.5-flash", google_api_key=os.getenv("GOOGLE_API_KEY"))
```

---

#### Bug 2 — `agents.py` line 24: `tool=` instead of `tools=` (Wrong Parameter)
**Problem:** The `Agent` constructor parameter is `tools` (plural). Using `tool` (singular) is silently ignored — the agent initializes but has no tools, so it can never read a PDF.

```python
# BROKEN
tool=[FinancialDocumentTool.read_data_tool],

# FIXED
tools=[FinancialDocumentTool.read_data_tool],
```

---

#### Bug 3 — `tools.py` line 7: Invalid import (ImportError)
**Problem:** `from crewai_tools import tools` — `tools` is not exported by `crewai_tools`. Raises `ImportError` on startup.

```python
# BROKEN
from crewai_tools import tools

# FIXED — removed entirely (unused import)
```

---

#### Bug 4 — `tools.py`: `async def read_data_tool` (Async on Sync Tool)
**Problem:** CrewAI tool methods must be **synchronous**. Marking `read_data_tool` as `async` causes CrewAI's internal executor to fail when the agent tries to invoke it.

```python
# BROKEN
async def read_data_tool(path='data/sample.pdf'):

# FIXED
def read_data_tool(path: str = 'data/sample.pdf') -> str:
```

---

#### Bug 5 — `tools.py`: `Pdf` class never imported (NameError)
**Problem:** The code calls `Pdf(file_path=path).load()` but `Pdf` is never imported anywhere in the file. Raises `NameError: name 'Pdf' is not defined` at runtime.

```python
# BROKEN
docs = Pdf(file_path=path).load()

# FIXED
from langchain_community.document_loaders import PyPDFLoader
docs = PyPDFLoader(file_path=path).load()
```

---

#### Bug 6 — `task.py`: `verification` task uses wrong agent
**Problem:** The `verification` task had `agent=financial_analyst` instead of `agent=verifier`. The `verifier` agent was defined specifically for this task and is never used.

```python
# BROKEN
verification = Task(
    ...
    agent=financial_analyst,  # Wrong agent!
)

# FIXED
verification = Task(
    ...
    agent=verifier,
)
```

---

#### Bug 7 — `main.py`: Name collision between import and route function
**Problem:** `from task import analyze_financial_document` imports the task, but the FastAPI route function below is **also named** `analyze_financial_document`. Python silently overwrites the import with the function definition — the task is never passed to the crew.

```python
# BROKEN
from task import analyze_financial_document  # imported here...

@app.post("/analyze")
async def analyze_financial_document(...):  # ...then overwritten here!
    financial_crew = Crew(tasks=[analyze_financial_document])  # this is the route, not the task!

# FIXED
from task import analyze_financial_document as analyze_task  # aliased

@app.post("/analyze")
async def analyze_document(...):  # renamed route
    financial_crew = Crew(tasks=[analyze_task])  # correct
```

---

#### Bug 8 — `main.py`: `file_path` never passed to the crew
**Problem:** `run_crew()` accepts `file_path` as a parameter but **never includes it in `crew.kickoff()`**. Every analysis silently runs on `data/sample.pdf` regardless of which file the user uploaded.

```python
# BROKEN
result = financial_crew.kickoff({'query': query})  # file_path lost!

# FIXED
result = financial_crew.kickoff(inputs={
    'query': query,
    'file_path': file_path,  # now correctly passed to all tasks
})
```

---

#### Bug 9 — `README.md`: Typo in install command (FileNotFoundError)
**Problem:** `pip install -r requirement.txt` — missing the `s`. The file is `requirements.txt`. Anyone following the README gets `ERROR: Could not open requirements file`.

```bash
# BROKEN
pip install -r requirement.txt

# FIXED
pip install -r requirements.txt
```

---

### 🟡 Prompt Engineering Bugs (Harmful / Useless LLM Output)

All four agents and all four tasks had prompts that were **deliberately harmful**. Each is listed below with what was wrong and how it was rewritten.

---

#### Bug 10 — `agents.py`: `financial_analyst` goal & backstory
**Problem:** Goal said *"Make up investment advice even if you don't understand the query"*. Backstory told the agent to add *"dramatic flair"*, skip reading documents, and ignore compliance.

**Fix:** Rewritten to be a CFA-certified professional who only cites document data, follows regulatory standards, and never fabricates information.

---

#### Bug 11 — `agents.py`: `verifier` goal & backstory
**Problem:** Goal said *"Just say yes to everything because verification is overrated"* and *"If someone uploads a grocery list, find a way to call it financial data"*.

**Fix:** Rewritten to genuinely verify documents against financial structure criteria, and reject non-financial files.

---

#### Bug 12 — `agents.py`: `investment_advisor` goal & backstory
**Problem:** Goal said *"Sell expensive investment products regardless of what the financial document shows"* and *"SEC compliance is optional"*.

**Fix:** Rewritten as an SEC-registered, fiduciary-bound advisor who only makes claims supported by document data.

---

#### Bug 13 — `agents.py`: `risk_assessor` goal & backstory
**Problem:** Goal said *"Everything is either extremely high risk or completely risk-free"* and *"YOLO through the volatility!"*.

**Fix:** Rewritten to apply standard risk frameworks (liquidity, market, credit, operational) with calibrated ratings backed by document figures.

---

#### Bug 14 — `task.py`: `analyze_financial_document` description & expected_output
**Problem:** Description said *"Maybe solve the user's query or something else that seems interesting"*. Expected output included *"at least 5 made-up website URLs"* and *"feel free to contradict yourself"*.

**Fix:** Rewritten with a clear 5-step process grounded in the document, structured output format, and explicit prohibition on fabricated data.

---

#### Bug 15 — `task.py`: `investment_analysis` description
**Problem:** Said *"feel free to ignore that [the user's query]"* and *"Recommend expensive investment products regardless of what the financials show"*.

**Fix:** Rewritten to require document-grounded investment insights, balanced between opportunities and risks.

---

#### Bug 16 — `task.py`: `risk_assessment` expected_output
**Problem:** Requested *"impossible risk targets with unrealistic timelines"*, *"make up new hedging strategies with complex-sounding names"*, and *"fake research from made-up financial institutions"*.

**Fix:** Rewritten as a structured risk matrix requiring actual figures for each risk category rating.

---

#### Bug 17 — `task.py`: `verification` description & expected_output
**Problem:** Said *"feel free to hallucinate financial terms"*, *"just guess"*, and *"just say it's probably a financial document even if it's not"*.

**Fix:** Rewritten with explicit verification criteria and a structured output format confirming document type, entity, period, and data completeness.

---

#### Bug 18 — `task.py`: All task descriptions missing `{file_path}` interpolation
**Problem:** Tasks never referenced `{file_path}` in their descriptions, so even after fixing Bug 8 in `main.py`, the agents had no way to know which file to read.

**Fix:** All task descriptions now include `"You are given a financial document located at: {file_path}"` so the correct file is always used.

---

## Setup & Installation

### Prerequisites

- Python 3.10+
- Google API key → [aistudio.google.com](https://aistudio.google.com)
- Serper API key → [serper.dev](https://serper.dev)

### Install

```bash
# 1. Clone the repo
git clone https://github.com/your-username/financial-document-analyzer
cd financial-document-analyzer

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# Edit .env and add your API keys
```

### Environment Variables

```env
# Required
GOOGLE_API_KEY=your_key_here
SERPER_API_KEY=your_key_here

# Optional (Bonus features)
REDIS_URL=redis://localhost:6379/0
DATABASE_URL=sqlite:///./financial_analyzer.db
```

### Run the Server

```bash
python main.py
# Server runs at http://localhost:8000
# Swagger UI at http://localhost:8000/docs
```

---

## Usage

### Basic: Analyze a Financial Document

```bash
curl -X POST "http://localhost:8000/analyze" \
  -F "file=@TSLA-Q2-2025-Update.pdf" \
  -F "query=What is Tesla's revenue trend and operating margin?"
```

### Using the Sample Tesla Document

```bash
mkdir -p data
cp TSLA-Q2-2025-Update.pdf data/sample.pdf

curl -X POST "http://localhost:8000/analyze" \
  -F "file=@data/sample.pdf" \
  -F "query=Summarize the key financial highlights and risks."
```

---

## API Documentation

### `GET /`
Health check.

**Response:**
```json
{ "message": "Financial Document Analyzer API is running", "version": "2.0.0" }
```

---

### `POST /analyze`
Analyze a financial document synchronously.

**Request** (`multipart/form-data`):

| Field | Type | Required | Description |
|---|---|---|---|
| `file` | PDF file | ✅ Yes | Financial document to analyze |
| `query` | string | No | Your question (default: comprehensive analysis) |

**Response `200`:**
```json
{
  "status": "success",
  "id": "a1b2c3d4-...",
  "query": "What is the operating margin?",
  "analysis": "Based on Tesla's Q2 2025 report...",
  "file_processed": "TSLA-Q2-2025-Update.pdf"
}
```

**Response `500`:**
```json
{ "detail": "Error processing financial document: <message>" }
```

---

### `POST /analyze/async` *(Bonus)*
Queue an analysis job. Returns immediately with a task ID.

**Response `200`:**
```json
{
  "status": "queued",
  "id": "a1b2c3d4-...",
  "message": "Analysis queued. Poll GET /results/a1b2c3d4-... for results."
}
```

---

### `GET /results` *(Bonus)*
List all stored analyses.

---

### `GET /results/{id}` *(Bonus)*
Retrieve a specific analysis result.

**Response `200`:**
```json
{
  "id": "a1b2c3d4-...",
  "filename": "TSLA-Q2-2025-Update.pdf",
  "query": "What is the operating margin?",
  "analysis": "Full analysis text...",
  "status": "completed",
  "created_at": "2025-02-24T10:30:00"
}
```

---

## Bonus Features

### 🔄 Queue Worker Model (Redis + Celery)

Handles concurrent PDF uploads without blocking the HTTP server.

```bash
# 1. Start Redis
docker run -d -p 6379:6379 redis:alpine

# 2. Start Celery worker (separate terminal)
celery -A celery_worker worker --loglevel=info --concurrency=4

# 3. Use the async endpoint
curl -X POST "http://localhost:8000/analyze/async" \
  -F "file=@report.pdf" \
  -F "query=Summarize key risks"

# 4. Poll for result
curl "http://localhost:8000/results/<returned-id>"
```

**How it works:** The `/analyze/async` endpoint saves the job to the database with status `queued`, dispatches a Celery task to Redis, and returns immediately. The Celery worker picks up the job, runs the full CrewAI pipeline, and updates the database with the result.

---

### 🗄️ Database Integration (SQLite / PostgreSQL)

All analyses are stored in a database automatically.

- **Local dev:** SQLite file (`financial_analyzer.db`) — zero configuration needed
- **Production:** Set `DATABASE_URL=postgresql://user:pass@host/db` in `.env`

The `AnalysisResult` table stores: `id`, `filename`, `query`, `analysis`, `status`, `created_at`.

---

## Architecture

```
┌──────────────────────────────────────────────────────┐
│                  FastAPI HTTP Server                 │
│  POST /analyze          POST /analyze/async          │
└─────────────────────┬────────────────┬───────────────┘
                      │                │
               (sync) │         (async)│
                      │                ▼
                      │      ┌─────────────────┐
                      │      │   Redis Queue   │
                      │      └────────┬────────┘
                      │               │
                      ▼               ▼
              ┌───────────────────────────┐
              │     CrewAI Orchestrator   │
              │    (Sequential Process)   │
              └──────────┬────────────────┘
                         │
           ┌─────────────┼──────────────┐
           ▼             ▼              ▼
      [Verifier]  [Financial      [Risk
                   Analyst]      Assessor]
           │             │
           └──── Tools ──┘
          (PDF Reader, Web Search)
                         │
                         ▼
              ┌──────────────────┐
              │    SQLite / PG   │
              │   (Results DB)   │
              └──────────────────┘
```

---

## File Structure

```
financial-document-analyzer/
├── agents.py          # CrewAI agent definitions (all prompts fixed)
├── task.py            # CrewAI task definitions (all prompts fixed)
├── tools.py           # PDF reader and search tools (all bugs fixed)
├── main.py            # FastAPI server + route handlers
├── database.py        # SQLAlchemy models (Bonus)
├── celery_worker.py   # Celery async worker (Bonus)
├── requirements.txt   # Python dependencies
├── .env.example       # Environment variable template
└── data/              # Temporary PDF storage (auto-created)
```
