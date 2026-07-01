# Task 02 — ProfilerAgent + LangGraph Graph (M2)

## Goal
Wire up the LangGraph orchestration layer for the profiling pipeline. Create the `PipelineState` Pydantic models, the `ProfilerAgent` node, and the compiled `StateGraph` that executes profiling. The API should trigger the graph instead of running profiling inline, and return run status + results asynchronously.

## Scope
- LangGraph dependency in pyproject.toml
- `agents/state.py` with PipelineState and all sub-models
- `agents/profiler_agent.py` — LangGraph node that calls core/profiling/*
- `agents/graph.py` — builds and compiles the StateGraph
- Update API to trigger graph run and poll for results
- Background task execution for runs (not blocking HTTP)
- Unit tests for ProfilerAgent and graph compilation

## Assumptions
- LangGraph is installed and available
- Core profiling from M1 is complete and tested
- SQLite session management works with async graph execution
- Only the ProfilerAgent node exists in the graph (CleanerAgent + others come in M4+)
- Graph runs synchronously within a background thread (FastAPI background task)

## Relevant Files (need to be created or modified)

| # | File | Action | Purpose |
|---|------|--------|---------|
| 1 | `backend/app/agents/__init__.py` | Create | Package init |
| 2 | `backend/app/agents/state.py` | Create | PipelineState + ProfileResult + all Pydantic models |
| 3 | `backend/app/agents/profiler_agent.py` | Create | LangGraph node for profiling |
| 4 | `backend/app/agents/graph.py` | Create | StateGraph builder + compiler |
| 5 | `backend/app/api/routes/pipeline.py` | Create | POST trigger run, GET run status/result |
| 6 | `backend/app/schemas/pipeline.py` | Modify | Add run status/response schemas |
| 7 | `backend/app/main.py` | Modify | Register pipeline router |
| 8 | `backend/tests/unit/test_profiler_agent.py` | Create | Tests for ProfilerAgent |
| 9 | `backend/tests/unit/test_graph.py` | Create | Tests for graph compilation |
| 10 | `backend/tests/integration/test_pipeline_endpoint.py` | Create | Integration tests for pipeline API |

## File-by-File / Function-by-Function Audit

### `backend/app/agents/state.py`
Pydantic models (all inherit from `BaseModel`):

```python
class ProfileResult(BaseModel):
    shape: tuple[int, int]
    dtypes: dict[str, str]
    nulls: dict[str, dict]  # {col: {null_count, null_pct}}
    duplicates: dict  # {duplicate_count, duplicate_rows}
    outliers: dict[str, dict]  # {col: {lower_bound, upper_bound, outlier_count, outlier_indices}}
    correlation_matrix: dict[str, dict[str, float]] | None

class CleaningPlan(BaseModel):
    # Stub for M4
    duplicate_strategy: str | None = None
    outlier_strategy: str | None = None

class PreprocessingPlan(BaseModel):
    # Stub for M4
    encoding_strategies: dict[str, str] = {}
    scaling_strategies: dict[str, str] = {}

class FeatureImportanceResult(BaseModel):
    # Stub for M5
    pass

class ExplanationResult(BaseModel):
    # Stub for M6
    pass

class PipelineState(BaseModel):
    dataset_id: str
    raw_df_path: str
    profile: ProfileResult | None = None
    cleaning_plan: CleaningPlan | None = None
    cleaned_df_path: str | None = None
    preprocessing_plan: PreprocessingPlan | None = None
    processed_df_path: str | None = None
    feature_importance: FeatureImportanceResult | None = None
    explanation: ExplanationResult | None = None
    errors: list[str] = []
```

### `backend/app/agents/profiler_agent.py`
```python
def profiler_agent(state: PipelineState) -> dict:
    """LangGraph node: reads raw CSV, runs all profiling, returns ProfileResult."""
```
Logic:
1. Read CSV from `state.raw_df_path`
2. Call each core profiling function
3. Assemble ProfileResult
4. Return `{"profile": profile_result}` dict (LangGraph state update)

### `backend/app/agents/graph.py`
```python
def build_pipeline_graph() -> CompiledStateGraph:
    """Build the LangGraph StateGraph for M2 (profiling only)."""
```
Steps:
1. Create `StateGraph(PipelineState)`
2. Add `profiler_agent` node
3. Set entry point to `profiler_agent`
4. Compile graph

### `backend/app/api/routes/pipeline.py`
- `POST /api/pipeline/run` — accepts `{"dataset_id": "..."}`, creates Run record in DB, starts LangGraph execution in background task, returns `{"run_id": "..."}`
- `GET /api/pipeline/run/{run_id}` — returns run status + step results
- `GET /api/pipeline/run/{run_id}/steps` — returns list of RunStep objects

## Backend Dataflow (M2)

```
User uploads CSV via POST /api/datasets/upload
  → Returns dataset_id

User triggers run via POST /api/pipeline/run {dataset_id}
  → Creates Run record (status=pending)
  → Creates RunStep record for profiler (status=pending)
  → Starts background task:
      → Load CSV → run ProfilerAgent → update RunStep result_json
      → Update Run status to completed
  → Returns run_id immediately

User polls GET /api/pipeline/run/{run_id}
  → Returns status + profile results
```

## Database Impact
- Existing `dataset`, `run`, `run_step` tables are reused
- No schema changes needed for M2

## Neo4j Impact
None.

## Frontend Impact
None in M2. API is the deliverable.

## API Endpoints Involved

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/api/pipeline/run` | Trigger profiling run for a dataset |
| GET | `/api/pipeline/run/{run_id}` | Get run status + results |
| GET | `/api/pipeline/run/{run_id}/steps` | Get step-by-step results |

## Implementation Plan

### Step 1: Add LangGraph dependency
**What changes:** Update `backend/pyproject.toml` to include `langgraph`
**What to verify:** `pip install -e .` installs langgraph without errors

### Step 2: Create PipelineState models
**What changes:** Write `backend/app/agents/state.py` with all Pydantic models
**What to verify:** Pydantic validation works; nested models serialize/deserialize correctly

### Step 3: Create ProfilerAgent
**What changes:** Write `backend/app/agents/profiler_agent.py`
**What to verify:** Unit test with a sample CSV produces correct ProfileResult matching M1 profiling output

### Step 4: Create graph builder
**What changes:** Write `backend/app/agents/graph.py`
**What to verify:** Unit test: graph compiles, running with sample state produces expected profile

### Step 5: Create pipeline API routes
**What changes:** Write `backend/app/api/routes/pipeline.py`, update schemas
**What to verify:** POST run returns run_id; GET run returns status + profile results

### Step 6: Register pipeline router in main.py
**What changes:** Edit `backend/app/main.py` to include pipeline router
**What to verify:** `uvicorn` starts, POST/GET endpoints respond correctly

### Step 7: Integration tests for pipeline endpoints
**What changes:** Write `backend/tests/integration/test_pipeline_endpoint.py`
**What to verify:** Full flow: upload → trigger run → poll → verify profile JSON shape

## Test Plan

### Unit Tests (4 tests)

| Test File | Test Functions | Coverage |
|-----------|---------------|----------|
| `test_profiler_agent.py` | `test_profiler_agent_with_csv`, `test_profiler_agent_empty_df` | Normal + edge case |
| `test_graph.py` | `test_graph_compiles`, `test_graph_runs_profiler` | Graph compiles + executes |

### Integration Tests (3 tests)

| Test File | Test Functions | Coverage |
|-----------|---------------|----------|
| `test_pipeline_endpoint.py` | `test_trigger_run`, `test_get_run_status`, `test_run_nonexistent_dataset` | Happy path + error |

## Logging / Debugging Notes
- Add INFO log in ProfilerAgent: "ProfilerAgent: profiling {path} ({rows} rows × {cols} cols)"
- Add INFO log in graph.py: "Pipeline graph: node {node_name} completed in {elapsed:.2f}s"
- Add ERROR log if CSV read fails: "ProfilerAgent: failed to read {path}: {error}"
- Add DEBUG log for each profiling sub-step timing

## Tracker Table

| # | Step | Code | UT | IT | E2E | Docs | Done |
|---|---|---|---|---|---|---|---|
| 1 | Add LangGraph dependency to pyproject.toml | [x] | [x] | [x] | [ ] | [x] | [x] |
| 2 | Create PipelineState Pydantic models (state.py) | [x] | [x] | [x] | [ ] | [x] | [x] |
| 3 | Create ProfilerAgent (profiler_agent.py) | [x] | [x] | [x] | [ ] | [x] | [x] |
| 4 | Create graph builder (graph.py) | [x] | [x] | [x] | [ ] | [x] | [x] |
| 5 | Create pipeline API routes (routes/pipeline.py) | [x] | [x] | [x] | [ ] | [x] | [x] |
| 6 | Register pipeline router in main.py | [x] | [x] | [x] | [ ] | [x] | [x] |
| 7 | Integration tests for pipeline endpoints | [x] | [x] | [x] | [ ] | [x] | [x] |

## Open Questions / Risks
- Background task execution: use FastAPI `BackgroundTasks` or a thread pool? `BackgroundTasks` is simpler and sufficient for MVP since profiling is fast. If long-running, switch to a task queue (v2).
- How does the background task access the DB session? Create a new session per background task — FastAPI dependency injection won't work outside request scope.
- Graph state persistence: for M2, graph runs in-memory. Persisting state to DB (checkpointing) is a v2 concern.
- Edge case: what if the CSV file was deleted between upload and run? ProfilerAgent should catch FileNotFoundError and add to state.errors.
