# DataPilot — Frontend-Backend Connection & Interview Q&A

## Part 1: How the Frontend Connects to the Backend

### High-Level Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                        BROWSER (Client)                         │
│                                                                 │
│  ┌──────────────┐    ┌──────────────┐    ┌───────────────────┐ │
│  │  React Pages  │───▶│   Hooks      │───▶│   API Client      │ │
│  │  (ProfilePage │    │  (useDataset,│    │  (endpoints.ts)   │ │
│  │   UploadPage, │    │   useUpload, │    │   + client.ts)    │ │
│  │   etc.)       │    │   usePipeline│    │                   │ │
│  └──────────────┘    │   Run)       │    └────────┬──────────┘ │
│                      └──────────────┘             │            │
│                                                   │ HTTP/JSON  │
│                Vite Dev Server (port 5173)         │            │
│                ┌─────────────────────────┐        │            │
│                │  Proxy: /api → :8000   │◀───────┘            │
│                └─────────────────────────┘                     │
└────────────────────────────────────────────────────────────────┘
                            │
                            │ HTTP (fetch / XHR)
                            ▼
┌──────────────────────────────────────────────────────────────────┐
│                    FASTAPI BACKEND (port 8000)                   │
│                                                                  │
│  ┌────────────────┐    ┌────────────────┐    ┌────────────────┐ │
│  │  API Routes    │───▶│  Dependencies  │───▶│  Repositories  │ │
│  │  (datasets.py, │    │  (DB session   │    │  (CRUD ops)    │ │
│  │   pipeline.py, │    │   injection)   │    │                │ │
│  │   export.py)   │    └────────────────┘    └───────┬────────┘ │
│  └────────┬───────┘                                   │         │
│           │                                            ▼         │
│           │                                  ┌────────────────┐ │
│           │                                  │   SQLite DB    │ │
│           │                                  │  (runs.db)     │ │
│           │                                  └────────────────┘ │
│           ▼                                                      │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │           LangGraph Pipeline (Background Task)           │   │
│  │  ┌────────┐  ┌────────┐  ┌──────────┐  ┌───────────┐   │   │
│  │  │Profiler│→│Cleaner │→│Preprocess│→│Insight    │   │   │
│  │  │Agent   │  │Agent   │  │or Agent │  │Agent (opt)│   │   │
│  │  └────────┘  └────────┘  └──────────┘  └───────────┘   │   │
│  │                                          │              │   │
│  │                                          ▼              │   │
│  │                                   ┌──────────────┐      │   │
│  │                                   │  Explainer   │      │   │
│  │                                   │  Agent       │      │   │
│  │                                   │  (Ollama LLM)│      │   │
│  │                                   └──────────────┘      │   │
│  └──────────────────────────────────────────────────────────┘   │
└──────────────────────────────────────────────────────────────────┘
```

### The Connection Happens in 3 Layers

---

#### Layer 1: Vite Dev Server Proxy (Development Only)

**File:** `frontend/vite.config.ts`

```typescript
server: {
  proxy: {
    '/api': {
      target: 'http://localhost:8000',
      changeOrigin: true,
    },
  },
}
```

**What it does:** During development, when the browser makes a request to `http://localhost:5173/api/datasets`, the Vite dev server forwards it to `http://localhost:8000/api/datasets`. This solves CORS issues in development — the browser sees requests going to the same origin (localhost:5173).

> **In production:** The frontend would be built (`npm run build`) and served either by the FastAPI backend itself (static files) or via a reverse proxy like Nginx that handles the same `/api` → backend forwarding.

---

#### Layer 2: API Client (Frontend Side)

**File:** `frontend/src/api/client.ts`

```typescript
const API_BASE = import.meta.env.VITE_API_BASE || "/api";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const url = `${API_BASE}${path}`;
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json", ...options?.headers },
    ...options,
  });
  if (!res.ok) {
    const text = await res.text();
    throw new ApiError(res.status, text);
  }
  const contentType = res.headers.get("content-type");
  if (contentType?.includes("application/json")) return res.json();
  return undefined as T;
}
```

**How it works:**
- A generic `request<T>()` function wraps `fetch()` with JSON headers, error handling, and typed responses.
- `API_BASE` defaults to `/api` (which hits Vite's proxy in dev) and is overridable via the `VITE_API_BASE` environment variable.
- Each API call is a typed function in `endpoints.ts` that calls `request()`.

**File:** `frontend/src/api/endpoints.ts` — Concrete API call functions:

| Function | HTTP Method | Path | Purpose |
|---|---|---|---|
| `uploadDataset(file, onProgress)` | `POST` | `/api/datasets/upload` | Upload CSV (uses XHR for progress tracking) |
| `listDatasets()` | `GET` | `/api/datasets/` | List all uploaded datasets |
| `getDataset(id)` | `GET` | `/api/datasets/{id}` | Get single dataset metadata |
| `deleteDataset(id)` | `DELETE` | `/api/datasets/{id}` | Delete a dataset |
| `triggerRun(datasetId, targetColumn?)` | `POST` | `/api/pipeline/run` | Start a pipeline run |
| `getRunStatus(runId)` | `GET` | `/api/pipeline/run/{runId}` | Poll run status + results |

**Special case — File Upload:**
`uploadDataset()` uses `XMLHttpRequest` instead of `fetch()` because `fetch()` doesn't natively support upload progress events. XHR allows tracking the percentage uploaded and displaying a progress bar.

---

#### Layer 3: FastAPI Backend (Server Side)

**File:** `backend/app/main.py`

```python
app = FastAPI(title="DataPilot API", version="0.1.0")

# CORS — allows the frontend dev server to make cross-origin requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict to your frontend domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(datasets.router)   # /api/datasets/*
app.include_router(pipeline.router)   # /api/pipeline/*
app.include_router(export.router)     # /api/export/*
```

**Three router modules:**

| Router | Base Path | Endpoints | Purpose |
|---|---|---|---|
| `datasets.py` | `/api/datasets` | `POST /upload`, `GET /`, `GET /{id}`, `DELETE /{id}` | Upload, profile, list, get, delete datasets |
| `pipeline.py` | `/api/pipeline` | `POST /run`, `GET /run/{id}`, `GET /run/{id}/steps` | Trigger & poll pipeline runs |
| `export.py` | `/api/export` | `GET /cleaned-csv/{run_id}` | Download processed CSV |

**Backend dependency injection pattern:**
```python
def get_db() -> Generator[Session, None, None]:
    yield from _get_session()  # SQLAlchemy session

def get_dataset_repo(db: Session = Depends(get_db)) -> DatasetRepository:
    return DatasetRepository(db)
```
Routes declare their dependencies (e.g., `dataset_repo: DatasetRepository = Depends(get_dataset_repo)`) and FastAPI injects them automatically. This keeps routes thin — they only handle HTTP concerns, not DB logic.

---

### The Full Request Flow (End-to-End Example)

Let's trace what happens when a user uploads a CSV and views the profiling report:

#### Step 1: Upload CSV
```
User drops file → FileDropZone.tsx
  → useUpload.ts hook calls uploadDataset(file, onProgress)
    → XMLHttpRequest POST /api/datasets/upload (multipart/form-data)
      → Vite proxy forwards to localhost:8000
        → datasets.py: validates .csv extension & file size
        → saves to data/uploads/{uuid}_{filename}.csv
        → reads CSV with pandas, runs 5 profiling functions
        → creates Dataset row in SQLite
        → creates Run + RunStep rows
        → returns { dataset_id, profile, message }
      ← 201 JSON response
    ← UploadResponse with dataset_id
  → navigates to /datasets/{dataset_id}
```

#### Step 2: Load Profile Page
```
ProfilePage mounts with dataset_id from URL
  → useDataset(datasetId) hook fires useEffect
    → calls getDataset(datasetId) → GET /api/datasets/{id}
      ← returns DatasetResponse (metadata)
    → calls startRun(datasetId) → POST /api/pipeline/run { dataset_id }
      ← returns { run_id }
    → calls pollStatus(runId):
      → GET /api/pipeline/run/{runId} every 2 seconds
      ← while running: { status: "running", steps: [...] }
      ← when done: { status: "completed", steps: [
           { step_name: "profiler", result_json: {...} },
           { step_name: "cleaner", result_json: {...} },
           { step_name: "preprocessor", result_json: {...} },
           { step_name: "explainer_agent", result_json: {...} }
         ]}
    → parses result_json from each step into typed objects
    → sets profile, cleaningPlan, preprocessingPlan, explanation state
  → ProfilePage re-renders with all data → tabs show charts & tables
```

#### Step 3: Download Cleaned CSV
```
User clicks "Download Processed CSV" in Preprocessing tab
  → PreprocessingTab calls window.open("/api/export/cleaned-csv/{runId}")
    → export.py: looks up run, checks status="completed"
    → streams data/processed/{dataset_id}.csv as FileResponse
      with Content-Disposition: attachment
  ← Browser downloads the file
```

---

### Data Serialization Contract

The frontend and backend share data shapes through **manually maintained TypeScript types** that mirror the backend's **Pydantic models**.

**Backend (Python/Pydantic):**
```python
class ProfileResult(BaseModel):
    shape: tuple[int, int]
    dtypes: dict[str, str]
    nulls: dict[str, dict]  # {col: {null_count, null_pct}}
    duplicates: dict
    outliers: dict[str, dict]
    correlation_matrix: dict | None
```

**Frontend (TypeScript) — manually mirrored:**
```typescript
export interface ProfileResult {
  shape: [number, number];
  dtypes: Record<string, string>;
  nulls: Record<string, { null_count: number; null_pct: number }>;
  duplicates: { duplicate_count: number; duplicate_rows: number[] };
  outliers: Record<string, { ... }>;
  correlation_matrix: Record<string, Record<string, number>> | null;
}
```

> There is currently **no automated OpenAPI code generation** — the types are manually kept in sync. A future improvement would be to generate TS types from FastAPI's auto-generated OpenAPI schema using `openapi-typescript` or similar.

---

### Background Pipeline Execution

A key architectural detail: **pipeline runs are asynchronous**.

1. `POST /api/pipeline/run` creates a `Run` record in SQLite and schedules a **background task** via FastAPI's `BackgroundTasks`
2. It returns the `run_id` immediately — the frontend does NOT wait for the response
3. The frontend polls `GET /api/pipeline/run/{run_id}` every 2 seconds
4. On the backend, `_run_pipeline_background()`:
   - Creates fresh DB sessions (since it runs outside the request scope)
   - Executes the full LangGraph pipeline: profiler → cleaner → preprocessor → [insight] → explainer
   - Persists each step's result to `RunStep.result_json` as it completes
   - Updates the Run status to `completed` or `failed`

```
Frontend                          Backend
   │                                │
   │  POST /api/pipeline/run        │
   │───────────────────────────────>│
   │   ← 201 { run_id }            │  (creates Run, schedules background task)
   │                                │
   │  GET /api/pipeline/run/{id}    │  ─── Background: LangGraph executing ───
   │───────────────────────────────>│
   │   ← { status: "running" }     │
   │                                │
   │  (wait 2 seconds)              │
   │                                │
   │  GET /api/pipeline/run/{id}    │
   │───────────────────────────────>│
   │   ← { status: "completed",    │  ─── Pipeline done ───
   │        steps: [...] }         │
   │                                │
```

**Why polling instead of WebSocket?**
- Simplicity — polling is trivial to implement and debug
- For a local tool with sub-30-second runs, the latency is imperceptible
- WebSockets would add complexity (connection management, reconnection logic) with no user-visible benefit for MVP

---

---

## Part 2: Interview Questions & Answers

### Section A: Architecture & Design

---

#### Q1: Explain the overall architecture of DataPilot.

**Answer:**

DataPilot follows a **two-tier architecture** with a clear separation of concerns:

**Frontend (React + TypeScript + Vite):**
- Single-page application with 3 pages: Upload, Datasets list, and Profile (with 8 tabs)
- Hooks layer (`useDataset`, `usePipelineRun`, `useUpload`) encapsulate all state management and API calls
- Components are purely presentational — they receive data via props and render UI
- Charts are rendered using Plotly.js (histograms, correlation heatmaps, SHAP summary plots, bar charts)
- Styled with Tailwind CSS v4

**Backend (FastAPI + Python):**
- RESTful API with 3 router modules (datasets, pipeline, export)
- LangGraph-powered pipeline of 5 agents (Profiler → Cleaner → Preprocessor → Insight → Explainer)
- Core business logic lives in `core/` — pure functions with no framework dependencies
- SQLite persistence via SQLAlchemy ORM with repository pattern
- Optional LLM integration via Ollama (local, no data leaves the machine)

**Connection:** The frontend communicates with the backend exclusively via HTTP/JSON. During development, Vite's dev server proxies `/api` requests to the FastAPI server. The upload endpoint uses `XMLHttpRequest` for progress tracking; all other endpoints use `fetch()`.

**Key design decisions:**
- Async pipeline: The frontend triggers a run and polls for results (not blocking HTTP)
- Graceful LLM degradation: If Ollama is unavailable, the pipeline still returns all profiling/preprocessing results with an "LLM unavailable" flag
- SQLite for persistence: Zero setup, single-file DB, appropriate for a single-user local tool

---

#### Q2: Why did you choose polling over WebSockets for pipeline status updates?

**Answer:**

For this specific use case, polling is the pragmatic choice:

1. **Pipeline runs are short** — a typical profiling run completes in under 30 seconds. The user's experience is: click "Analyze" → see a spinner → see results. Polling every 2 seconds gives at most 15 poll cycles, which is negligible overhead.

2. **Simpler implementation** — Polling is a `setTimeout` + `fetch` loop. WebSockets require connection management, reconnection logic, and a stateful server. For an MVP/portfolio project, complexity needs to justify itself.

3. **No real-time requirement** — The user doesn't need millisecond updates. A 2-second polling interval feels instantaneous for this use case.

4. **Stateless is easier to debug** — With polling, every request is independent. You can open the network tab, see exactly what's happening, and replay requests. WebSocket frames are harder to inspect.

**When would I switch to WebSockets?** If we add real-time collaboration, streaming logs, or very long-running pipelines (minutes, not seconds). For MVP, polling is correct.

---

#### Q3: Walk me through the LangGraph pipeline — why use LangGraph instead of a simple function chain?

**Answer:**

LangGraph adds value in three specific ways:

1. **Conditional routing** — The pipeline has a branch: after preprocessing, we either go to the InsightAgent (if the user specified a target column) or skip directly to the ExplainerAgent. With a simple function chain, this would be an `if/else` inside one function. With LangGraph, it's a declarative conditional edge in the graph — visible, testable, and separable.

2. **State management** — Each agent produces typed, validated state. The `PipelineState` Pydantic model ensures that the profiler's output matches what the cleaner expects. If a future agent changes its output schema, the type error is caught at compile time (or test time), not at runtime in production.

3. **Inspectability** — LangGraph's compiled graph can be serialized and visualized. For a portfolio project, you can show the interviewer: "Here's the graph structure — 5 nodes with conditional branching." It tells a story about the architecture that a function chain doesn't.

**That said**, I could have used a simple function chain for MVP. LangGraph was chosen because:
- The project explicitly needed to demonstrate orchestration patterns
- It pairs naturally with PydanticAI (both are from the same ecosystem)
- It makes the "add a new agent" story trivial — add a node, add an edge, done

---

#### Q4: Explain the design of the core/profiling module. Why build custom profiling instead of using ydata-profiling?

**Answer:**

The PRD explicitly recommends building a lightweight profiling layer rather than relying entirely on `ydata-profiling`. Here's the reasoning:

1. **Control and explainability** — Every number displayed in the UI is computed by code I wrote and can explain line-by-line. If an interviewer asks "how do you detect outliers?" I can say "we use the IQR method with a configurable multiplier" and point to `outlier_detector.py`. If I used a library, the answer would be "the library does it."

2. **Performance** — `ydata-profiling` pulls in a large dependency tree and can be slow on wide datasets. Our custom profiling runs in <5 seconds for 1M rows because it's just pandas/numpy operations with no overhead.

3. **Integration** — The profiling output is a plain dict/JSON that flows directly into the LangGraph state. With `ydata-profiling`, we'd need to parse its HTML output or run it separately and extract values.

4. **Modular testing** — Each profiling function (`dtype_inference.py`, `null_detector.py`, `duplicate_detector.py`, `outlier_detector.py`, `correlation.py`) is independently testable. We have comprehensive unit tests with hand-crafted DataFrames for each.

**The architecture follows the Strategy pattern via interfaces:**
```python
class Encoder(ABC):
    @abstractmethod
    def fit(self, column: pd.Series) -> None: ...
    @abstractmethod
    def transform(self, column: pd.Series) -> pd.DataFrame: ...
```

This means adding a new encoding method is just creating a new class that implements the `Encoder` interface — zero changes to the calling code in the agent.

---

#### Q5: How does the background task pipeline work? What happens if the server restarts mid-run?

**Answer:**

When the user triggers a pipeline run via `POST /api/pipeline/run`:

1. A `Run` record is created in SQLite with status `pending`
2. FastAPI's `BackgroundTasks` schedules `_run_pipeline_background()` to execute after the response is sent
3. The endpoint immediately returns `{ run_id }` to the frontend

Inside `_run_pipeline_background()`:
- It creates its own DB session (because the request session is no longer available)
- Creates `RunStep` records for each pipeline stage
- Calls `run_pipeline()` which builds and invokes the LangGraph graph
- After each agent completes, it persists the result as JSON in the corresponding `RunStep`
- On completion, updates Run status to `completed` or `failed`

**What happens if the server restarts mid-run?**
The run is lost. `BackgroundTasks` runs in-process — there's no persistence of the execution state. This is acceptable for MVP because:
- Pipeline runs complete in <30 seconds
- The frontend would see a "failed" status on the next poll (connection refused) and show an error
- The user can simply re-trigger the run

**For production:** I'd replace `BackgroundTasks` with a task queue like Celery or ARQ, with proper checkpointing of the LangGraph state so runs are resumable.

---

#### Q6: Why SQLite? Why not PostgreSQL?

**Answer:**

SQLite is the correct choice for this specific use case. The reasoning:

1. **Zero setup** — No server process to install, configure, or manage. Clone the repo, run the app, and SQLite just works. This matters enormously for a portfolio project — the interviewer should be able to run it in 3 commands.

2. **Single-user, local-first** — The MVP is explicitly single-user (no auth, no teams). PostgreSQL's concurrency and multi-user guarantees provide zero benefit here.

3. **Single file** — `data/runs.db` is one file. Backups, resets, and debugging are trivial. `rm data/runs.db && restart` gives you a clean slate.

4. **SQLAlchemy ORM** — The repository pattern abstracts the database. If the project ever needed PostgreSQL (e.g., multi-user support), the migration is a connection string change and one Alembic migration — not a rewrite.

**When would Postgres be needed?** If we add user accounts, concurrent multi-user access, or deploy to production with multiple server instances. For MVP, SQLite is correct and defendable.

---

### Section B: Backend Implementation

---

#### Q7: How does the CleanerAgent decide whether to drop or cap outliers?

**Answer:**

The CleanerAgent uses a simple rule-based system — no ML or LLM involved:

```python
# For duplicates:
if duplicate_rate < 0.5:    # Less than 50% duplicates
    action = "drop"          # Safe to drop
else:                        # Majority are duplicates
    action = "review"        # Unusual — flag for review

# For outliers (per column):
if outlier_rate < 0.05:      # Less than 5% outliers
    action = "drop_rows"     # Drop the outlier rows
else:                        # More than 5% outliers
    action = "cap"           # Winsorize / cap at bounds
```

The threshold values (50% for duplicates, 5% for outliers) are documented in code comments as reasoned defaults. The key design principle is **determinism and explainability** — the rules are simple enough that anyone reading the code can verify the logic.

Each decision includes a `reasoning` string (e.g., "5.2% outliers detected in column 'age' — capping at 1.5×IQR bounds") that feeds into the LLM's explanation prompt. This is the "explainable AI" story even before the LLM is involved.

---

#### Q8: Describe the InsightAgent's implementation. How do you handle both regression and classification?

**Answer:**

The InsightAgent:
1. Loads the preprocessed CSV
2. Separates features (X) and target (y) based on the user-selected target column
3. **Auto-detects** the task type: if the target has <10 unique values and is categorical/boolean → classification; else → regression
4. Trains an XGBoost model with sensible defaults (100 trees, depth 6, 80/20 train-test split)
5. Computes SHAP values using `shap.TreeExplainer` (sampled to 100 rows for performance)
6. Returns a `FeatureImportanceResult` with metrics, SHAP values, and ranked feature importance

**Why XGBoost?**
- Handles mixed data types robustly
- Good default performance without hyperparameter tuning
- Native feature importance + SHAP compatibility

**Why SHAP?**
- `feature_importances_` from tree models can be misleading with correlated features
- SHAP values are locally accurate and consistent
- The `mean(|SHAP|)` per feature is the correct importance metric

**Performance consideration:** SHAP computation on 100 rows × N features is fast. The 100-row sample limit is hardcoded as a constant and could be made configurable. For datasets with very high feature counts (>100), the SHAP values in the response could be large — we return them for the frontend to render a summary plot.

---

#### Q9: How does the ExplainerAgent gracefully degrade when Ollama is unavailable?

**Answer:**

Graceful degradation is a first-class design requirement, not an afterthought. The ExplainerAgent follows this logic:

```python
async def explainer_agent(state):
    try:
        client = OllamaClient(...)
        if not await client.is_available():
            return {"explanation": ExplanationResult(
                llm_available=False,
                overall_recommendation="Local LLM (Ollama) is not available...",
                ...
            )}
        # ... call LLM ...
    except Exception as e:
        logger.error(f"ExplainerAgent failed: {e}")
        return {"explanation": ExplanationResult(llm_available=False, ...)}
```

The key design decisions:
1. **The LLM is optional** — The pipeline completes without it. All profiling, cleaning, preprocessing, and insights are returned regardless.
2. **The `llm_available` flag** — The frontend checks this flag. If `false`, it renders a yellow warning banner with setup instructions instead of blank space or an error.
3. **The graph continues** — The ExplainerAgent never raises an exception up to the graph. It always returns a valid `ExplanationResult`, just with `llm_available=false`.
4. **Frontend handles both states** — The `ExplanationPanel` component checks `llm_available` and renders either explanation cards or the `LlmUnavailableBanner`.

This means someone can clone the repo, run the backend, and see full profiling results without ever installing Ollama. The AI explanations are a value-add, not a dependency.

---

#### Q10: How do you handle file uploads? What validations are in place?

**Answer:**

The upload flow (`/api/datasets/upload`) has multiple layers of validation:

1. **File extension check** — Only `.csv` files are accepted. Returns 400 for any other extension.
2. **File size check** — Configurable via `config.py` (`max_upload_size_mb`, default 200MB). Returns 413 if exceeded.
3. **SHA-256 hashing** — The file content is hashed using streaming `hashlib.sha256()` to avoid loading the entire file into memory. This enables deduplication in the future.
4. **Profiling validation** — After saving, the CSV is read with pandas. If parsing fails (e.g., corrupted file, encoding issues), the saved file is cleaned up and a 422 error is returned.
5. **UUID-based filenames** — Files are stored as `{uuid}_{original_filename}.csv` to prevent collisions and path-traversal attacks.

The upload flow is:
```
Validate extension → Validate size → Save to disk → Compute hash → 
Read with pandas → Profile → Create DB records → Return response
```

---

### Section C: Frontend Implementation

---

#### Q11: How does the frontend handle the asynchronous pipeline execution?

**Answer:**

The `usePipelineRun` hook manages the full lifecycle:

```typescript
const startRun = async (datasetId, targetColumn?) => {
  // Clear previous state
  // Call POST /api/pipeline/run
  const { run_id } = await triggerRun(datasetId, targetColumn);
  setRunId(run_id);
  return run_id;
};

const pollStatus = async (runId) => {
  const poll = async () => {
    const response = await getRunStatus(runId);
    if (response.status === "completed") {
      // Parse each step's result_json into typed objects
      // Set profile, cleaningPlan, preprocessingPlan, etc.
      return;
    }
    if (response.status === "failed") {
      setError(response.steps.find(s => s.error_message)?.error_message);
      return;
    }
    // Still running — poll again in 2 seconds
    pollingRef.current = window.setTimeout(poll, 2000);
  };
  poll();
};
```

The `useDataset` hook composes this with dataset fetching:
```typescript
const fetch = async () => {
  const ds = await getDataset(datasetId);  // Fetch metadata
  const rid = await startRun(datasetId);    // Trigger pipeline
  await pollStatus(rid);                    // Wait for completion
};
```

Key patterns:
- **Typed result extraction** — Each pipeline step's `result_json` is parsed into a specific TypeScript interface based on `step_name`
- **Cleanup via refs** — The polling timer uses `useRef` so it can be cleared if the component unmounts
- **Error propagation** — Errors bubble from the API layer → hook → page component → toast notification

---

#### Q12: How did you handle the Plotly.js integration? What about bundle size?

**Answer:**

We use `plotly.js-dist-min` (the minimal distribution) and `react-plotly.js` for React integration. Three chart components were created:

1. **`HistogramChart.tsx`** — Per-numeric-column distribution (20 bins, indigo color)
2. **`CorrelationHeatmap.tsx`** — Correlation matrix visualization (Viridis colorscale, value annotations)
3. **`BarChart.tsx`** — General-purpose bar charts (used for null percentages, feature importance)
4. **`ShapSummaryPlot.tsx`** — Custom scatter plot of SHAP values per feature

**Bundle size consideration:** `plotly.js-dist-min` is ~3MB minified. For a portfolio project this is acceptable because:
- The visualizations are a core feature, not a nice-to-have
- Plotly provides interactivity (zoom, hover, tooltips) out of the box
- The rest of the application is lightweight (React, Tailwind, no heavy frameworks)

If bundle size became a concern, we could:
- Lazy-load chart components with `React.lazy()`
- Use `plotly.js-dist` with tree-shaking
- Replace with a lighter library like Recharts (but we'd lose heatmap and box plot support)

---

#### Q13: How are the TypeScript types kept in sync with the backend Pydantic models?

**Answer:**

Currently, they are **manually maintained** — the TypeScript interfaces in `frontend/src/types/` mirror the Pydantic models in `backend/app/schemas/` and `backend/app/agents/state.py`.

For example, the `ProfileResult` interface in TypeScript:
```typescript
export interface ProfileResult {
  shape: [number, number];
  dtypes: Record<string, string>;
  nulls: Record<string, { null_count: number; null_pct: number }>;
  ...
}
```

Is a manual mirror of the Python Pydantic model:
```python
class ProfileResult(BaseModel):
    shape: tuple[int, int]
    dtypes: dict[str, str]
    nulls: dict[str, dict]
    ...
```

**The risk:** If the backend schema changes, the frontend types silently go out of sync until a runtime error occurs.

**How I'd improve it:** Use FastAPI's auto-generated OpenAPI schema. FastAPI automatically produces an OpenAPI 3.0 spec at `/openapi.json`. I'd use `openapi-typescript` to generate TypeScript types from this spec automatically as part of the build process. This was intentionally deferred for MVP because:
- It adds a build step dependency
- For an MVP with a single developer, manual sync is manageable
- The schema is relatively stable (5-6 core models)

---

### Section D: Database & Data Flow

---

#### Q14: Describe the database schema and the reasoning behind each table.

**Answer:**

Three tables in SQLite, all with UUID primary keys:

**`dataset`** — Represents an uploaded file:
- `id` (UUID PK), `filename` (UUID-prefixed storage name), `original_filename`, `file_path`
- `uploaded_at`, `row_count`, `column_count`, `file_size_bytes`, `file_hash` (SHA-256)

**`run`** — Represents one execution of the pipeline against a dataset:
- `id` (UUID PK), `dataset_id` (FK → dataset), `status` (pending/running/completed/failed)
- `created_at`, `completed_at`

**`run_step`** — Represents one agent's execution within a run:
- `id` (UUID PK), `run_id` (FK → run), `step_name` (e.g., "profiler", "cleaner")
- `status`, `started_at`, `completed_at`
- `result_json` (TEXT — stores the agent's full output as JSON)
- `error_message` (nullable TEXT)

**Why this schema?**
- **Separation of concerns** — Dataset metadata is separate from execution data. A dataset can have many runs
- **Step-level granularity** — Each agent's output is stored independently. The frontend can show "profiling complete, preprocessing running" by checking individual step statuses
- **JSON for results** — Rather than creating 5+ tables for each agent's output schema, we store results as JSON. This is pragmatic for MVP — the JSON is consumed by the frontend and the LLM, not queried relationally
- **Run history for free** — Every execution creates new `run` + `run_step` records. The dataset list UI can show "last analyzed" timestamps

---

#### Q15: The PRD mentions not using Neo4j — why was this considered and rejected?

**Answer:**

The PRD explicitly addresses this in the "Database — Do You Need One?" section. Neo4j (or any graph database) was considered because:
- A data profiling pipeline naturally involves relationships between columns, datasets, transformations, and explanations
- Graph databases excel at traversing such relationships

**Why it was rejected for MVP:**
1. **No multi-hop queries needed** — The MVP queries are simple: "give me the profile for this dataset" or "show me runs for this dataset." No recursive traversal needed.
2. **Operational overhead** — Neo4j requires a server process, configuration, and maintenance. SQLite is zero-setup. For a "clone and run in 3 commands" project, every additional service is a barrier.
3. **SQLite + JSON is sufficient** — The `result_json` column in `run_step` stores arbitrary nested data. For the MVP's query patterns (fetch by run_id, display results), this is both simpler and faster than a graph query.
4. **The PRD's verdict** — "No Neo4j in MVP." This was an explicit design decision to keep the project shippable.

**When would Neo4j make sense?** If we added features like "show me all columns across all datasets that had high null rates and were imputed with mean" or "find similar datasets based on profile shape." These are v2 concerns.

---

### Section E: Testing & Quality

---

#### Q16: How do you test the LLM-dependent ExplainerAgent without requiring a running Ollama instance?

**Answer:**

Through **mocking** — the `conftest.py` provides two fixtures:

```python
@pytest.fixture
def mock_ollama_available():
    """Mock OllamaClient to return available=True and a valid response."""
    with patch("app.agents.explainer_agent.OllamaClient") as mock:
        client = mock.return_value
        client.is_available = AsyncMock(return_value=True)
        client.generate_structured = AsyncMock(return_value=json.dumps({
            "dataset_summary": "Test dataset with 100 rows...",
            "column_explanations": [...],
            "overall_recommendation": "Key insight..."
        }))
        yield

@pytest.fixture
def mock_ollama_unavailable():
    """Mock OllamaClient to return available=False."""
    with patch("app.agents.explainer_agent.OllamaClient") as mock:
        client = mock.return_value
        client.is_available = AsyncMock(return_value=False)
        yield
```

Tests then use these fixtures to test both paths:
```python
async def test_explainer_with_mocked_llm(mock_ollama_available):
    state = PipelineState(dataset_id="test", raw_df_path="test.csv", ...)
    result = await explainer_agent(state)
    assert result["explanation"].llm_available == True
    assert len(result["explanation"].column_explanations) > 0

async def test_explainer_llm_unavailable(mock_ollama_unavailable):
    state = PipelineState(dataset_id="test", raw_df_path="test.csv", ...)
    result = await explainer_agent(state)
    assert result["explanation"].llm_available == False
```

This means:
- CI tests never depend on a running Ollama instance
- Both code paths (LLM available / unavailable) are tested
- Malformed responses, timeouts, and connection errors are also mocked and tested

**E2E tests** use the same mocking approach to test the full pipeline flow without Ollama.

---

#### Q17: What edge cases did you handle in the profiling functions?

**Answer:**

Each profiling function handles specific edge cases:

**`dtype_inference.py`:**
- Empty DataFrame (no columns)
- Columns with all nulls → classified as "text"
- Mixed-type columns (e.g., numbers stored as strings)
- Boolean columns (detected via pandas dtype or unique values)
- Datetime columns (tried via `pd.to_datetime()` with error handling)
- Low-cardinality strings (<5% unique ratio) → categorical vs high-cardinality → text

**`null_detector.py`:**
- 0% nulls, 100% nulls, partial nulls
- Empty DataFrame (no columns)

**`duplicate_detector.py`:**
- No duplicates, some duplicates, all rows are duplicates
- Single row (no duplicates possible)
- Empty DataFrame

**`outlier_detector.py`:**
- Constant column (std=0, no outliers)
- Fewer than 4 values (IQR is meaningless)
- Non-numeric columns (skipped)
- Boolean columns (skipped — outliers in binary data don't make sense)
- Custom IQR multiplier (configurable via settings)

**`correlation.py`:**
- Single numeric column (returns None — can't correlate one column)
- Non-numeric columns (ignored in the matrix)
- Constant columns (NaN correlation — handled gracefully)
- Empty DataFrame (returns None)
- Invalid method (returns Pearson as default)

---

### Section F: Deployment & DevOps

---

#### Q18: How would you deploy this to production?

**Answer:**

For a production deployment of a single-user tool:

**Backend:**
- Use `uvicorn` with Gunicorn as a process manager, or a production ASGI server like `daphne`
- Restrict CORS to the specific frontend domain
- Replace the dev SQLite with a managed PostgreSQL database
- Add a reverse proxy (Nginx or Caddy) for SSL termination and static file serving
- Containerize with Docker for reproducible deployments

**Frontend:**
- Build with `npm run build` (produces static files in `dist/`)
- Serve via Nginx or include in the FastAPI app as static files
- Set `VITE_API_BASE` to the production API URL

**Pipeline execution:**
- Replace `BackgroundTasks` with a task queue (Celery with Redis or ARQ) for reliable async execution
- Add LangGraph checkpointing for resumable runs

**Infrastructure:**
- Single VM (DigitalOcean, Hetzner, or AWS EC2) — no need for Kubernetes
- Docker Compose for local production simulation
- Health check endpoint (`/api/health`) for monitoring

**What I wouldn't do for a single-user tool:**
- Microservices (overkill for one user running one pipeline)
- Redis cache (no concurrent load to justify it)
- Auto-scaling (one user doesn't need it)

---

#### Q19: How does the Vite proxy work, and what happens in production?

**Answer:**

**Development:**
Vite's dev server (port 5173) has a proxy configuration:
```typescript
proxy: {
  '/api': {
    target: 'http://localhost:8000',
    changeOrigin: true,
  },
}
```

When the frontend code calls `fetch("/api/datasets")`, the browser sends the request to `http://localhost:5173/api/datasets`. Vite intercepts it and forwards to `http://localhost:8000/api/datasets`. The browser sees a same-origin request — no CORS issues.

**Production:**
The proxy doesn't exist in production. The built frontend is a set of static files. There are two options:

1. **Serve from FastAPI** — Mount the built frontend as static files in FastAPI. Both frontend and backend are served from the same port. The `/api` prefix still routes to backend endpoints.

2. **Reverse proxy (Nginx)** — A more flexible approach:
   ```nginx
   server {
       listen 80;
       server_name datapilot.example.com;
       
       location / {
           root /var/www/datapilot/frontend/dist;
           try_files $uri $uri/ /index.html;
       }
       
       location /api/ {
           proxy_pass http://localhost:8000;
       }
   }
   ```

Both approaches eliminate CORS entirely since everything is served from the same origin.

---

### Section G: Design Decisions & Trade-offs

---

#### Q20: What would you add or change if you had more time?

**Answer:**

**High priority:**
1. **OpenAPI type generation** — Auto-generate TypeScript types from FastAPI's OpenAPI schema to eliminate manual sync
2. **Task queue** — Replace `BackgroundTasks` with Celery/ARQ for reliable async execution and resumable runs
3. **Download button parity** — Wire up the disabled "CSV" button in the ProfilePage header (the PreprocessingTab already has a working download)
4. **Demo dataset** — Include a sample CSV for immediate testing

**Medium priority:**
5. **LangGraph checkpointing** — Persist graph state so runs can survive server restarts
6. **Custom preprocessing plan** — Let users customize which encoder/scaler to apply per column (currently auto-applies)
7. **Lazy-load charts** — Reduce initial bundle size by lazy-loading Plotly chart components
8. **SHAP config** — Make the 100-row sampling limit configurable

**Lower priority (v2 features):**
9. **Multi-file support** — Upload multiple CSVs, join datasets
10. **"Chat with your data"** — Natural language Q&A over the dataset (this is where vector search would be added)
11. **Export report** — Generate a PDF/HTML report (the button exists but is disabled)
12. **User authentication** — If multi-user support is needed

**What I wouldn't change:**
- The core architecture (React + FastAPI + SQLite + LangGraph) is well-suited to the problem
- The custom profiling engine (beats relying on a library)
- Graceful LLM degradation (correct design decision)
- Polling over WebSockets (correct for MVP)

---

#### Q21: How do you handle CORS in development vs production?

**Answer:**

**Development:**
- The Vite dev server proxies `/api` requests to the backend
- Since the browser talks only to localhost:5173 (same origin), no CORS issues arise
- The backend's CORS middleware (`allow_origins=["*"]`) acts as a safety net

**Production:**
Two approaches, both of which **eliminate CORS entirely**:

1. **Serve frontend from FastAPI** — The built static files are served from the same FastAPI process. Everything is same-origin.
2. **Reverse proxy** — Nginx or Caddy serves the frontend and proxies `/api` to the backend. Again, same-origin from the browser's perspective.

If for some reason CORS is still needed, the backend's `allow_origins` would be restricted to the specific production domain (not `*`).

---

#### Q22: What's the most interesting technical challenge you solved?

**Answer:**

The most interesting challenge was **graceful LLM degradation** — ensuring the entire pipeline works without the LLM while still providing value.

The naive approach would be: "If Ollama is down, the pipeline fails." But that makes the LLM a single point of failure for a tool whose core value is data science, not chat text.

The solution required coordination across all layers:

1. **Backend** — The ExplainerAgent catches every possible failure mode (Ollama not installed, model not pulled, connection refused, timeout, malformed JSON response) and returns a valid `ExplanationResult` with `llm_available=false`

2. **State machine** — The LangGraph graph continues executing even if the LLM fails. Other agents' results are preserved.

3. **API** — The run status endpoint always returns a 200 with full results. The `llm_available` flag tells the frontend what to render.

4. **Frontend** — The `ExplanationPanel` component has three states: loading, explanation cards (LLM available), and informational banner (LLM unavailable). The user always sees profiling/preprocessing results regardless.

5. **Documentation** — The README explicitly explains the optional nature of Ollama and how to set it up.

This cross-cutting concern — touching the agent, the graph, the API, the frontend, and the docs — is exactly the kind of architectural thinking that distinguishes a well-designed system from a prototype.
