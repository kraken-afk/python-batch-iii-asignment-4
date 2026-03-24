# 🪵 AI Log Analyzer

An agentic log analysis system built with **FastAPI + Celery + OpenAI Agents SDK**.

Upload a log file and get AI-powered analysis across **6 automated steps**.

## Tech Stack

- **FastAPI** — REST API
- **Celery** — Async task queue
- **Valkey** — Celery broker & backend (Redis-compatible)
- **OpenAI Agents SDK** — AI agent for each step
- **Pydantic v2** — Data validation
- **Scalar** — API docs UI
- **uv** — Package manager
- **Pyrefly** — Static type checker

---

## Agentic Workflow

```
POST /logs/analyze
       │
  [Step 1] Parse      → Ingest & structure raw log lines
       │
  [Step 2] Classify   → Label each entry: ERROR / WARN / INFO
       │
  [Step 3] Patterns   → Detect recurring patterns & anomalies
       │
  [Step 4] Root Cause → Reason about underlying causes
       │
  [Step 5] Severity   → Score system health (0-100) + HEALTHY/WARNING/CRITICAL
       │
  [Step 6] Summary    → Generate human-readable final report
       │
GET /logs/status/{task_id}
```

---

## Setup

### 1. Install dependencies

```bash
uv sync
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY
```

### 3. Start Valkey

```bash
docker compose up -d
```

### 4. Start Celery worker

```bash
uv run celery -A app.tasks.analyze worker --loglevel=info
```

### 5. Start FastAPI

```bash
uv run uvicorn app.main:app --reload
```

---

## Type Checking

```bash
uv run pyrefly check .
```

---

## API Usage

### Docs
Open **http://localhost:8000/docs** (Scalar UI)

### Analyze a log file

```bash
curl -X POST http://localhost:8000/logs/analyze \
  -F "file=@sample.log"
```

Response:
```json
{
  "task_id": "abc-123",
  "message": "Analysis started. Poll /logs/status/{task_id} for results."
}
```

### Poll for results

```bash
curl http://localhost:8000/logs/status/abc-123
```

Response when done:
```json
{
  "task_id": "abc-123",
  "status": "done",
  "report": {
    "parse": { "total_lines": 30, "entries": [...] },
    "classify": { "error_count": 10, "warn_count": 7, ... },
    "patterns": { "patterns": [...], "anomalies": [...] },
    "root_causes": { "root_causes": [...] },
    "severity": { "level": "CRITICAL", "score": 32, ... },
    "summary": "The system experienced critical instability..."
  }
}
```

---

## Project Structure

```
log-analyzer/
├── app/
│   ├── main.py          # FastAPI app + Scalar docs
│   ├── config.py        # Settings (pydantic-settings)
│   ├── api/
│   │   └── routes.py    # POST /analyze, GET /status
│   ├── agents/
│   │   └── analyzer.py  # 6 agent step functions
│   ├── models/
│   │   └── schemas.py   # Pydantic models
│   └── tasks/
│       ├── celery_app.py
│       └── analyze.py   # Celery task chaining all steps
├── docker-compose.yaml  # Valkey service
├── sample.log           # Sample log for testing
├── pyproject.toml
└── .env.example
```
