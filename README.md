# DataPilot

Autonomous Data Science Agent — automated profiling, cleaning, preprocessing, and AI-powered explanations of all pipeline decisions.

## Prerequisites

- **Python** >= 3.11
- **Node.js** >= 18 (for frontend)
- **Ollama** (optional, for AI explanations — see [Ollama Setup](#ollama-setup-for-ai-explanations))

## Quick Start

### 1. Clone & enter the repo

```bash
git clone <repo-url>
cd DataPilot
```

### 2. Backend

```bash
cd backend

# (Recommended) Create a virtual environment
python -m venv .venv
.venv\Scripts\activate     # Windows
# source .venv/bin/activate  # macOS / Linux

# Copy environment config (edit if needed)
cp .env.example .env

# Install dependencies (with dev extras)
pip install -e ".[dev]"

# Start the API server
python -m app.main
```

The API server starts at `http://localhost:8000`.  
Database and upload directories are created automatically on first run.

> **Development mode** (hot reload):
> ```bash
> uvicorn app.main:app --reload
> ```

### 3. Frontend

In a **separate terminal**:

```bash
cd frontend
npm install
npm run dev
```

The UI starts at `http://localhost:5173` and proxies `/api` requests to the backend.

> **Production build:**
> ```bash
> npm run build      # builds to frontend/dist/
> npm run preview    # serves the production build locally
> ```

### 4. Verify

Open `http://localhost:5173` in your browser. You should see the DataPilot UI.

---

## Run Tests

### Backend tests

```bash
cd backend
pytest tests/
```

### Frontend tests

```bash
cd frontend
npm run test
```

## Ollama Setup (for AI Explanations)

DataPilot uses a local Ollama LLM to generate plain-language explanations of profiling, cleaning, and preprocessing decisions. This is optional — the application works gracefully without it (showing an "LLM unavailable" state).

### 1. Install Ollama

Download and install from [ollama.com](https://ollama.com/).

### 2. Pull a Model

```bash
ollama pull qwen2.5-coder:7b
```

This is the default model. You can use any OpenAI-compatible model. Smaller models like `llama3.2:3b` also work.

### 3. Start Ollama

```bash
ollama serve
```

By default Ollama listens on `http://localhost:11434`.

### 4. Configure (optional)

Edit `backend/.env` (created during [Quick Start](#2-backend)) to override defaults:

```
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL_NAME=qwen2.5-coder:7b
OLLAMA_TIMEOUT=120
```

### 5. Verify

Upload a CSV from the UI and trigger a pipeline run. If Ollama is running, the "Explanation" tab shows per-column reasoning cards. If unavailable, a yellow banner explains how to set it up.

> **Note:** The first LLM call after starting Ollama may be slow (model loading). Subsequent calls are fast. All data stays local — no data leaves your machine.

## Architecture

```
User uploads CSV → ProfilerAgent → CleanerAgent → PreprocessorAgent
  └─ if target_column → InsightAgent (SHAP-based feature importance)
  └─ always → ExplainerAgent (Ollama LLM → structured explanation)
```

Each agent is a LangGraph node. The graph is synchronous; the ExplainerAgent wraps async Ollama calls via `asyncio.run()`.

- **ProfilerAgent**: Shape, dtypes, nulls, duplicates, outliers, correlation
- **CleanerAgent**: Strategy selection for duplicates and outliers
- **PreprocessorAgent**: Encoding, scaling, datetime feature extraction
- **InsightAgent**: Baseline model (XGBoost) + SHAP feature importance
- **ExplainerAgent**: Ollama-powered plain-language explanation (graceful degradation)

## Project Layout

```
├── backend/
│   ├── app/
│   │   ├── agents/          # LangGraph nodes (profiler, cleaner, etc.)
│   │   ├── api/             # FastAPI routes
│   │   ├── core/            # Profiling, cleaning, preprocessing logic
│   │   ├── db/              # SQLAlchemy models, session, repositories
│   │   └── llm/             # Ollama client + explanation schema
│   ├── tests/
│   │   ├── unit/            # Unit tests per agent/component
│   │   ├── integration/     # API endpoint tests
│   │   └── e2e/             # Full pipeline end-to-end tests
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── components/      # React components (including explanation/)
│   │   ├── hooks/           # Custom hooks (usePipelineRun, useDataset)
│   │   ├── pages/           # ProfilePage, etc.
│   │   └── types/           # TypeScript interfaces
│   └── package.json
└── tasks/                   # Implementation task plans
```

## Security

Since everything runs locally, data never leaves your machine. The prompt sent to Ollama includes column names, which could contain sensitive data — this is acceptable because Ollama runs on `localhost`.
