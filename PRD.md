# PRD: DataPilot — Autonomous Data Science Agent

**Version:** 1.0
**Status:** Draft — Binding Implementation Spec for MVP
**Owner:** You
**Last updated:** July 2026

---

## 1. What This Document Is

This is the single source of truth for building DataPilot. Every technology choice below has a stated reason. If you're implementing a feature and this doc doesn't answer "why," that's a bug in the doc — fix the doc before you write the code, so the PRD stays trustworthy as a guide for the whole build.

**Guiding principle for every decision in this PRD:** simplicity that scales, not features that impress. A judge (interviewer, recruiter, open-source reviewer) should be able to clone this repo, run three commands, upload a CSV, and understand exactly what happened and why — with clean code underneath that they'd be comfortable seeing you defend line by line.

---

## 2. Problem Statement

Every data scientist repeats the same first 30–60 minutes on a new dataset: load it, check shape/dtypes, find missing values, find duplicates, find outliers, decide on encoding/scaling, run a quick baseline model to see what matters, plot the obvious charts. It's mechanical, repetitive, and rarely differs enough between projects to justify redoing it by hand every time.

**DataPilot automates this first-hour workflow** as a set of coordinated agents, and — the part that makes it more than a profiling script — an LLM (running fully locally via Ollama) explains *why* each preprocessing decision was made, in plain language, so the output is not just a cleaned CSV but a taught lesson.

## 3. Goals / Non-Goals

**Goals (MVP):**
- Upload a CSV, get a full profile (types, nulls, duplicates, outliers, correlations) in seconds.
- Get concrete, justified preprocessing suggestions — not just "you have nulls" but "here's why this imputation method fits this column."
- Apply preprocessing (encoding, scaling) with one click / one command.
- See feature importance against a target column.
- Get auto-generated visualizations for the dataset's shape.
- Download the cleaned CSV.
- Get a natural-language explanation of every transformation, generated locally, with zero API cost.

**Non-Goals (explicitly out of scope for MVP — resist adding these early):**
- Multi-file / multi-table joins.
- AutoML / full model training pipelines (SHAP + feature importance is enough signal for MVP; a full AutoML layer is a v2 feature).
- User accounts, auth, teams, sharing.
- Cloud LLM fallback (OpenAI/Anthropic API) — stated as a v2 "bring your own key" option, not MVP.
- Real-time collaborative editing.
- Datasets that don't fit in memory (streaming/chunked processing is a v2 concern).

Keeping this list explicit matters as much as the feature list — it's what keeps the project shippable.

---

## 4. Tech Stack — With Reasoning

### 4.1 Frontend

| Choice | Reasoning |
|---|---|
| **React + TypeScript** | Correct default. TypeScript is non-negotiable for a project this data-shaped — you'll be passing profiling results, column schemas, and agent state across components, and untyped JS will silently break on edge-case dtypes. Keep it. |
| **Tailwind CSS** | Correct. Fast to build with, no context-switching to CSS files, and it composes well with shadcn/ui. Keep it. |
| **shadcn/ui** | Correct. You get accessible, unstyled-by-default primitives (tables, dialogs, tabs) that you own the code for — no black-box component library. This matters for a "profiling results" UI that's fundamentally a big data table with drill-downs. Keep it. |
| **Plotly.js** | Correct for this use case specifically. You need histograms, correlation heatmaps, box plots (for outliers), and bar charts (feature importance) — Plotly gives you all of these with minimal config and built-in interactivity (zoom/hover), which matters more here than raw rendering speed. Recharts would be lighter but you'd hand-roll heatmaps and box plots. Keep Plotly. |

**No changes recommended to the frontend stack.** It's well-matched to the problem.

### 4.2 Backend

| Choice | Reasoning |
|---|---|
| **FastAPI** | Correct. Native async, automatic OpenAPI docs (useful when your frontend and agent layer both need a stable contract), and Pydantic-based request/response validation — which pairs naturally with PydanticAI in the AI layer (same validation mental model end to end). Keep it. |
| **Python** | Obvious given the data science stack — no alternative makes sense here. |

### 4.3 Data Science Libraries

| Choice | Reasoning |
|---|---|
| **Pandas / NumPy** | Standard, correct, no debate. |
| **Scikit-learn** | Correct for preprocessing (encoders, scalers) and lightweight modeling for feature importance. Don't reach for anything heavier for MVP. |
| **SciPy** | Used specifically for statistical tests (e.g., skewness detection to decide log-transform suggestions, IQR-adjacent statistics). Justified, not bloat. |
| **XGBoost** | Used as the single model trained to compute feature importance / SHAP values. Reasoning: XGBoost handles mixed numeric/categorical-encoded data robustly without much tuning, which is what you want for an *automatic* importance signal, not a competition-grade model. |
| **SHAP** | Correct choice for explainability — this is what elevates "feature importance" from a bar chart to something you can defend in an interview ("I used SHAP because global feature_importances_ from a tree model can be misleading with correlated features; SHAP values are locally accurate and consistent"). Keep it, and say that sentence in interviews. |
| **ydata-profiling** | Good for a first pass, but see the caution below — recommend using it as one signal, not the only engine for the profiling report. |

**One recommended change:** don't let `ydata-profiling` be your only profiling engine. It's excellent for a quick HTML report but it's heavy (pulls in a large dependency tree, can be slow on wide datasets) and its output format is hard to make truly *interactive* in a custom React UI — you'd end up either embedding its static HTML (ugly, off-brand) or re-deriving the same stats yourself anyway. **Recommendation:** build your own lightweight profiling layer directly on Pandas/NumPy/SciPy (this is not much code — dtype inference, null %, duplicate detection, IQR outliers, correlation matrix — maybe 200–300 lines) so every number that hits your UI is something *you* computed and can explain, and optionally offer ydata-profiling's full HTML report as a downloadable "deep dive" extra. This also makes your resume story stronger: "built a custom profiling engine" reads better than "wired up a library."

### 4.4 AI Layer (Free / Local)

| Choice | Reasoning |
|---|---|
| **Ollama** | Correct choice for zero-cost, private, offline LLM inference. Don't hardcode one model — make the model name a config value (`.env` / settings). For a typical dev laptop, a `qwen2.5-coder` or `qwen3` class 7B–14B model is the right default; scale up if the machine has more VRAM. This keeps the project usable for anyone cloning it regardless of hardware. |
| **LangGraph** | Correct for the orchestration layer. Your workflow (upload → profile → suggest → preprocess → explain → visualize) is naturally a **directed graph with conditional edges** (e.g., skip the outlier-handling node if IQR finds none), which is exactly what LangGraph is built for — deterministic, stateful, inspectable multi-step execution, with checkpointing if you want to support "resume this run" later. |
| **PydanticAI (recommended: make this required, not optional)** | Bump this from "optional but nice" to **required**, and here's the concrete reasoning: your one AI-facing feature in the MVP — the natural-language explanation — needs to come back as *structured* output (e.g., `{summary: str, per_column_reasoning: dict[str, str], confidence: Literal[...]}`) so your React UI can render it predictably instead of parsing free text. This is precisely the production pattern used across the field in 2026: **PydanticAI defines the individual agent's typed input/output contract with the LLM, while LangGraph owns the graph-level orchestration between nodes.** Using both together is not overengineering — it removes an entire class of "the LLM changed its output format and broke my UI" bugs. |

### 4.5 Summary Verdict on Your Stack

Your stack is genuinely strong and shows good judgment already — the only real edits are (1) treat PydanticAI as required, not optional, (2) don't lean entirely on `ydata-profiling`, build a lean profiling core yourself and offer the library as an optional export. Everything else: keep as-is.

---

## 5. Database — Do You Need One? (With Reasoning)

**Short answer: yes, but the smallest possible one — SQLite. Not Postgres, not Redis, not a vector DB, for MVP.**

Reasoning, working through the actual requirements instead of defaulting to "add Postgres because that's what production apps use":

**What actually needs to persist:**
1. Metadata about each uploaded dataset (filename, upload time, shape, a pointer to where the file lives on disk).
2. A record of each agent "run" — what steps executed, what suggestions were made, what the user accepted/rejected, and the generated explanation text. This is what makes the tool feel like an *assistant with history*, not a stateless script, and it's also what you'd screenshot for a portfolio ("here's a run history view").
3. Cached profiling results, so re-opening a dataset doesn't recompute everything.

**What does NOT justify a heavier database for MVP:**
- You are explicitly building a **single-user, local-first tool** (no auth, no teams — see Non-Goals). Postgres' concurrency and multi-user guarantees buy you nothing here.
- Redis is a caching/pub-sub layer for distributed systems handling concurrent load — DataPilot MVP is one user running one FastAPI process locally. Adding Redis here is complexity theater; it won't appear in an interview as a strength, it'll appear as "why does a CSV cleaner need a cache server."
- You don't need vector search for MVP — there's no RAG/embedding-retrieval feature in the MVP scope. If you add a "chat with your dataset" feature in v2, *that's* when a vector store (e.g., `sqlite-vec` as an extension of the same file, or a dedicated Chroma instance) earns its place.

**Why SQLite specifically, not "just use files/JSON":**
- Zero setup (no server process to run/manage — a single `.db` file), which matters a lot for a portfolio project someone else will `git clone` and run.
- Proper relational queries (e.g., "show me all runs where duplicates were found and rejected") beat hand-parsing JSON files the moment you have more than a handful of runs.
- SQLAlchemy gives you an ORM layer that can later swap SQLite for Postgres with minimal code changes **if** you ever do add multi-user support — so the door isn't closed, it's just not opened prematurely.
- It's genuinely the industry-correct choice for local-first single-user tools (this is the same reasoning tools like Obsidian, many VS Code extensions, and local-first apps use).

**Verdict:** SQLite + SQLAlchemy, one `runs.db` file in a `data/` directory, gitignored. This is a two-line reasoning any interviewer will nod at, versus a Postgres+Redis setup for a single-user CSV tool, which invites the fair follow-up question "why?"

---

## 6. Architecture Overview

### 6.1 High-Level Flow

```
┌─────────────┐      HTTP       ┌──────────────┐
│   React UI   │ ──────────────▶ │   FastAPI    │
│ (Vite + TS)  │ ◀────────────── │   Backend    │
└─────────────┘   JSON / SSE    └──────┬───────┘
                                        │
                                        ▼
                          ┌─────────────────────────┐
                          │   LangGraph Orchestrator  │
                          │  (StateGraph, checkpointed)│
                          └────────────┬────────────┘
                                        │
        ┌───────────────┬──────────────┼───────────────┬───────────────┐
        ▼               ▼              ▼               ▼               ▼
   ┌─────────┐    ┌───────────┐  ┌───────────┐  ┌───────────┐   ┌─────────────┐
   │ Profiler │    │  Cleaner  │  │Preprocessor│  │ Explainer │   │ Visualizer  │
   │  Agent   │    │  Agent    │  │  Agent     │  │  Agent    │   │  Agent      │
   └─────────┘    └───────────┘  └───────────┘  └─────┬─────┘   └─────────────┘
                                                        │
                                                        ▼
                                                 ┌─────────────┐
                                                 │  PydanticAI  │
                                                 │  + Ollama    │
                                                 │  (local LLM) │
                                                 └─────────────┘
```

### 6.2 The Agent Graph (LangGraph nodes)

Keep this to exactly the agents the MVP needs — five, not twelve. (Your other project, CodeSmith, needs 12 agents because it's a general coding assistant; DataPilot has a narrow, linear domain and should not copy that architecture. More agents than the problem requires is the single most common way "elite-level" projects turn into unfinished ones.)

1. **ProfilerAgent** — dtype inference, null %, duplicate count, IQR-based outlier detection, correlation matrix. Pure computation, no LLM call.
2. **CleanerAgent** — decides duplicate/outlier handling strategy based on profiler output (rule-based, not LLM — deterministic and explainable is the point).
3. **PreprocessorAgent** — applies encoding (one-hot for low-cardinality categorical, ordinal/target for high-cardinality) and scaling (standard/min-max/robust, chosen by distribution shape from SciPy).
4. **InsightAgent** — trains the XGBoost baseline, computes SHAP values, ranks feature importance.
5. **ExplainerAgent** — the only node that calls Ollama (via PydanticAI). Takes the structured output of nodes 1–4 as context and generates the plain-language explanation.

Visualization is **not** a LangGraph node — it's a pure frontend/Plotly concern driven by the JSON that nodes 1–4 already produced. Don't put chart-generation inside the agent graph; it doesn't need LLM reasoning or sequencing, and keeping it out keeps the graph honest (the graph should only contain steps that need orchestration).

### 6.3 State Shape (LangGraph `StateGraph`)

```python
class PipelineState(TypedDict):
    dataset_id: str
    raw_df_path: str
    profile: ProfileResult | None
    cleaning_plan: CleaningPlan | None
    cleaned_df_path: str | None
    preprocessing_plan: PreprocessingPlan | None
    processed_df_path: str | None
    feature_importance: FeatureImportanceResult | None
    explanation: ExplanationResult | None
    errors: list[str]
```

Each field is a Pydantic model, not a raw dict — this is where PydanticAI's discipline pays off even in the non-LLM nodes: every node's output is validated before the next node reads it.

---

## 7. Folder Structure (Modular, SOLID-Aligned)

```
datapilot/
├── backend/
│   ├── app/
│   │   ├── main.py                    # FastAPI app entrypoint, router registration
│   │   ├── config.py                  # Pydantic Settings — Ollama model name, DB path, upload limits
│   │   │
│   │   ├── api/                       # HTTP layer only — thin, no business logic
│   │   │   ├── routes/
│   │   │   │   ├── datasets.py        # upload, list, delete
│   │   │   │   ├── pipeline.py        # trigger run, get run status/result
│   │   │   │   └── export.py          # download cleaned CSV
│   │   │   └── dependencies.py        # DB session, shared FastAPI deps
│   │   │
│   │   ├── agents/                    # LangGraph orchestration + individual agents
│   │   │   ├── graph.py               # builds and compiles the StateGraph
│   │   │   ├── state.py               # PipelineState + all Pydantic sub-models
│   │   │   ├── profiler_agent.py
│   │   │   ├── cleaner_agent.py
│   │   │   ├── preprocessor_agent.py
│   │   │   ├── insight_agent.py
│   │   │   └── explainer_agent.py     # PydanticAI + Ollama call lives here only
│   │   │
│   │   ├── core/                      # Framework-agnostic business logic (SOLID: pure, testable)
│   │   │   ├── profiling/
│   │   │   │   ├── dtype_inference.py
│   │   │   │   ├── null_detector.py
│   │   │   │   ├── duplicate_detector.py
│   │   │   │   ├── outlier_detector.py    # IQR implementation
│   │   │   │   └── correlation.py
│   │   │   ├── preprocessing/
│   │   │   │   ├── encoders.py            # strategy pattern: each encoder implements a common interface
│   │   │   │   ├── scalers.py             # same pattern for scaling strategies
│   │   │   │   └── strategy_selector.py   # decides which encoder/scaler fits a column
│   │   │   ├── modeling/
│   │   │   │   ├── baseline_model.py      # XGBoost training
│   │   │   │   └── shap_explainer.py
│   │   │   └── interfaces/                # abstract base classes — the "D" in SOLID
│   │   │       ├── encoder.py             # Encoder(ABC): fit(), transform()
│   │   │       ├── scaler.py
│   │   │       └── outlier_strategy.py
│   │   │
│   │   ├── llm/
│   │   │   ├── ollama_client.py       # thin wrapper, model name from config
│   │   │   └── explanation_schema.py  # PydanticAI output models
│   │   │
│   │   ├── db/
│   │   │   ├── models.py              # SQLAlchemy models: Dataset, Run, RunStep
│   │   │   ├── session.py
│   │   │   └── repository.py          # repository pattern — routes never touch SQLAlchemy directly
│   │   │
│   │   └── schemas/                   # API request/response Pydantic models (separate from internal state)
│   │       ├── dataset.py
│   │       └── pipeline.py
│   │
│   ├── tests/
│   │   ├── unit/                      # core/ logic — no FastAPI, no LLM, fast
│   │   ├── integration/                # API routes with a test DB
│   │   └── e2e/                        # full upload → download flow, Ollama mocked
│   │
│   ├── data/                          # gitignored — uploaded CSVs, runs.db, cleaned outputs
│   ├── pyproject.toml
│   └── .env.example
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── upload/
│   │   │   ├── profile/               # profiling report views
│   │   │   ├── preprocessing/         # suggestion cards, apply buttons
│   │   │   ├── insights/              # feature importance + SHAP charts
│   │   │   ├── explanation/           # AI-generated explanation panel
│   │   │   └── ui/                    # shadcn/ui primitives
│   │   ├── charts/                    # Plotly wrapper components (one per chart type)
│   │   ├── hooks/                     # useDataset, usePipelineRun, etc.
│   │   ├── api/                       # typed API client (generated from FastAPI OpenAPI schema)
│   │   ├── types/                     # shared TS types mirroring backend Pydantic schemas
│   │   └── pages/
│   ├── package.json
│   └── vite.config.ts
│
├── docs/
│   └── PRD.md                         # this file
├── docker-compose.yml                 # optional, single-command local run
└── README.md
```

### 7.1 Why This Structure Satisfies SOLID

- **Single Responsibility:** `core/` contains pure, framework-free logic (no FastAPI, no LangGraph imports) — a profiling function doesn't know it's being called from an agent or a test. Each detector/encoder/scaler file does exactly one thing.
- **Open/Closed:** `core/interfaces/` defines abstract base classes for `Encoder`, `Scaler`, `OutlierStrategy`. Adding a new encoding method means adding a new class that implements the interface — zero changes to `strategy_selector.py`'s calling code.
- **Liskov Substitution:** Any concrete encoder/scaler can be swapped in wherever the interface is expected, because they all honor the same `fit()`/`transform()` contract.
- **Interface Segregation:** Encoder and Scaler are separate interfaces, not one bloated `Transformer` interface — a class implementing one doesn't need to stub methods it doesn't use.
- **Dependency Inversion:** `agents/` depends on the abstractions in `core/interfaces/`, not on concrete encoder classes directly. `api/routes/` depends on the `db/repository.py` abstraction, not on raw SQLAlchemy sessions — makes swapping SQLite → Postgres later a one-file change.

---

## 8. MVP Feature Breakdown

| # | Feature | Backend Component | Notes |
|---|---|---|---|
| 1 | Upload CSV | `api/routes/datasets.py`, `db/repository.py` | Validate file size/type at the route layer before it ever reaches pandas. |
| 2 | Automatic dataset profiling | `ProfilerAgent` + `core/profiling/*` | Shape, dtypes, memory usage, per-column stats. |
| 3 | Missing value detection | `core/profiling/null_detector.py` | Null % per column, flags columns above a configurable threshold. |
| 4 | Duplicate detection | `core/profiling/duplicate_detector.py` | Full-row and configurable subset-of-columns duplicate checks. |
| 5 | Outlier detection (IQR) | `core/profiling/outlier_detector.py` | Standard 1.5×IQR rule per numeric column; return row indices, not just counts. |
| 6 | Smart preprocessing suggestions | `CleanerAgent`, `PreprocessorAgent` | Rule-based decision tree — document the rules in code comments, this is your "explainable AI" story even before the LLM gets involved. |
| 7 | Encoding | `core/preprocessing/encoders.py` | One-hot (low cardinality), ordinal/frequency (high cardinality) — strategy pattern. |
| 8 | Scaling | `core/preprocessing/scalers.py` | Standard, MinMax, Robust — chosen by skew/outlier presence. |
| 9 | Feature importance | `InsightAgent` + `core/modeling/*` | XGBoost baseline + SHAP values; requires user to select a target column. |
| 10 | Auto visualization | Frontend `charts/` + profile JSON | Histogram per numeric column, bar chart per categorical, correlation heatmap, SHAP summary plot. |
| 11 | Download cleaned CSV | `api/routes/export.py` | Streams the processed file, doesn't hold it fully in memory for large files. |
| 12 | AI-generated explanation | `ExplainerAgent` + PydanticAI + Ollama | Structured output — see schema below. |

### 8.1 Explanation Output Schema (PydanticAI)

```python
class ColumnExplanation(BaseModel):
    column: str
    issue_found: str
    action_taken: str
    reasoning: str

class ExplanationResult(BaseModel):
    dataset_summary: str
    column_explanations: list[ColumnExplanation]
    overall_recommendation: str
```

This is the concrete reason PydanticAI is required, not optional — the frontend renders this deterministically into cards, one per column, without ever parsing raw LLM text.

---

## 9. Non-Functional Requirements

- **Performance:** MVP target — datasets up to ~200MB / ~1M rows process end-to-end in under 30 seconds on a mid-range laptop (excluding LLM explanation latency, which depends on the local model).
- **Privacy:** No data ever leaves the machine. This is a headline feature, not a footnote — say it explicitly in the README and the UI.
- **Reproducibility:** Every run is logged (dataset hash, steps taken, timestamps) in SQLite so results are auditable.
- **Graceful LLM degradation:** If Ollama isn't running or the model isn't pulled, the app still returns full profiling/preprocessing/visualization — the explanation panel shows a clear "local LLM not available" state instead of failing the whole pipeline. This is an important design decision: don't let the AI layer become a single point of failure for a tool whose core value is the data science, not the chat text.

---

## 10. Testing Strategy

- **Unit tests** (`tests/unit/`) — every function in `core/` gets tests with hand-crafted DataFrames covering edge cases (all-null column, single unique value, mixed types). These should not require the API or Ollama running.
- **Integration tests** (`tests/integration/`) — API routes against a temporary SQLite DB.
- **E2E tests** (`tests/e2e/`) — full pipeline with Ollama mocked (don't make CI depend on a running local LLM).
- Target: core profiling/preprocessing logic at high coverage, since that's the part most defensible in a technical interview walkthrough.

---

## 11. Delivery Roadmap

| Milestone | Scope |
|---|---|
| M1 | Backend skeleton: FastAPI + SQLite + upload endpoint + `core/profiling/*` with unit tests. No UI yet. |
| M2 | ProfilerAgent + LangGraph graph wired for profiling only; return JSON via API. |
| M3 | React frontend: upload flow + profiling report view with Plotly charts. |
| M4 | CleanerAgent + PreprocessorAgent + encoding/scaling + download endpoint. |
| M5 | InsightAgent: XGBoost + SHAP + feature importance charts. |
| M6 | ExplainerAgent: PydanticAI + Ollama integration + explanation UI panel. Polish, README, demo dataset. |

Ship M1–M3 first and get a working, demoable slice before touching the AI layer — this is the single highest-leverage sequencing decision in this roadmap.

---

## 12. Open Decisions (Resolve Before M4)

- Exact IQR multiplier and null-percentage threshold defaults — put these in `config.py`, not hardcoded in logic, so they're one visible, tunable place.
- Default Ollama model name and fallback behavior if the configured model isn't pulled locally.
- Whether "apply preprocessing" is destructive (mutates the working dataset) or always produces a new versioned file — recommend the latter, it's safer and gives you a natural "run history" feature almost for free.