# Task 08 — Counterfactual Reasoning, Confidence, and Real-Time Progress (M8)

## Goal
Three independent enhancements to the existing pipeline:

1. **Counterfactual reasoning in explanations** — Extend the `ColumnExplanation` schema with `alternative_considered` and `why_rejected` fields, and update the ExplainerAgent prompt so the LLM states why the chosen method was picked over the next-best alternative.
2. **Confidence values per preprocessing decision** — Surface a confidence score (0–1) for each encoding/scaling decision derived from existing intermediate statistics in `strategy_selector.py`. No new metrics — reuse outlier %, skew magnitude, and cardinality heuristics.
3. **Real-time progress via Server-Sent Events** — Replace the frontend's polling with an SSE stream (`GET /api/pipeline/run/{id}/stream`). Each LangGraph node emits `step-started` / `step-completed` events. The existing `RunStep` persistence is preserved (SSE is a transport layer on top, not a replacement).

**PRD sections satisfied:** §6.1 (Architecture diagram shows "JSON / SSE"), §6.2 (ExplainerAgent — the only LLM node), §4.4 (PydanticAI — structured output extended), §8.1 (Explanation Output Schema extended), §3 (Goals — "here's why this imputation method fits this column" deepened with counterfactuals).

## Scope
- Extend `ColumnExplanation` in `explanation_schema.py` with `alternative_considered` and `why_rejected`
- Extend `ExplanationResult` in `state.py` (no change needed — it stores `list[dict]`, which already carries any dict shape)
- Update ExplainerAgent prompt to request alternatives
- Add confidence derivation to `strategy_selector.py` (or a new helper in `core/preprocessing/confidence.py`)
- New SSE endpoint: `GET /api/pipeline/run/{id}/stream` using FastAPI's built-in `StreamingResponse`
- Modify background pipeline execution to emit SSE events (step-started, step-completed) with timestamps
- Frontend: new `usePipelineSSE` hook, fallback to polling if SSE unsupported, live step-progress UI
- Integration test: SSE events arrive in correct order, final event matches Run status

## Assumptions
- No new third-party dependency — SSE uses FastAPI/Starlette's native `StreamingResponse` with `media_type="text/event-stream"`
- `EventSource` API is available in modern browsers; fallback to existing polling for environments without it
- The existing `_run_pipeline_background()` in `pipeline.py` is the single place where pipeline execution happens — modify it to also push events to an in-memory queue that the SSE endpoint reads from
- Confidence values are derived from already-computed intermediate values in `strategy_selector.py` (skew, outlier %, cardinality heuristics) — not LLM-invented
- The `RunStep` table is still written to for persistence; SSE is an additional real-time transport

## Relevant Files (need to be created or modified)

| # | File | Action | Purpose |
|---|------|--------|---------|
| 1 | `backend/app/llm/explanation_schema.py` | Modify | Add `alternative_considered` and `why_rejected` to `ColumnExplanation` |
| 2 | `backend/app/agents/explainer_agent.py` | Modify | Update SYSTEM_PROMPT and USER_PROMPT to request alternatives; add counterfactual fields to prompt |
| 3 | `backend/app/core/preprocessing/strategy_selector.py` | Modify | Return confidence values alongside strategy selections |
| 4 | `backend/app/core/preprocessing/confidence.py` | Create | Confidence derivation formulas (pure functions, no new deps) |
| 5 | `backend/app/agents/state.py` | Modify | Add `confidence` field to `PreprocessingPlan` strategies |
| 6 | `backend/app/api/routes/pipeline.py` | Modify | Add `GET /api/pipeline/run/{id}/stream` SSE endpoint; modify background task to emit events |
| 7 | `backend/app/schemas/pipeline.py` | Modify | Add SSE event schemas |
| 8 | `frontend/src/hooks/usePipelineSSE.ts` | Create | EventSource-based hook with polling fallback |
| 9 | `frontend/src/hooks/usePipelineRun.ts` | Modify | Add SSE mode with fallback; update to handle live step-progress |
| 10 | `frontend/src/components/pipeline/StepProgress.tsx` | Create | Live step progress indicator (shows which agent is running, completed steps) |
| 11 | `frontend/src/pages/ProfilePage.tsx` | Modify | Wire step progress into the page (during pipeline execution) |
| 12 | `frontend/src/types/pipeline.ts` | Modify | Add SSE event types, confidence types |
| 13 | `backend/tests/unit/test_confidence.py` | Create | Tests for confidence formulas |
| 14 | `backend/tests/integration/test_sse_endpoint.py` | Create | Integration tests for SSE event stream |

## File-by-File / Function-by-Function Audit

### `backend/app/llm/explanation_schema.py` — Extended

```python
class ColumnExplanation(BaseModel):
    column: str
    issue_found: str  # e.g., "35% missing values", "5 outliers detected"
    action_taken: str  # e.g., "Dropped rows with missing values", "Capped at 1.5xIQR"
    reasoning: str  # Plain-language explanation of WHY this action was chosen
    
    # ── New fields ──
    alternative_considered: str = ""
        # e.g., "Mean imputation was considered"
    why_rejected: str = ""
        # e.g., "Mean imputation was rejected because the column has high skew (2.1), 
        #          which would bias the mean toward the tail. Median imputation preserves 
        #          the central tendency better for skewed distributions."

class StructuredExplanation(BaseModel):
    dataset_summary: str
    column_explanations: list[ColumnExplanation]
    overall_recommendation: str
```

The `alternative_considered` and `why_rejected` are **optional strings** — the LLM can leave them empty for straightforward decisions (e.g., "no issues found, column left as-is").

### Prompt Update (in explainer_agent.py)

Add to SYSTEM_PROMPT:
```
For each column, also include:
  "alternative_considered": "What alternative approach was considered (e.g., 'Mean imputation', 'Standard scaling', 'Dropping the column')"
  "why_rejected": "Why the alternative was NOT chosen over the selected action (e.g., 'Rejected because the data is highly skewed, making mean imputation biased')"

Be specific about why the chosen method fits better than the alternative. 
If no reasonable alternative exists (e.g., no issues found), set both to empty strings.
```

Add to USER_PROMPT_TEMPLATE:
```
For each column explanation, include what alternative was considered and why it was rejected.
```

### `backend/app/core/preprocessing/confidence.py` — New file

```python
def compute_encoding_confidence(column: str, dtype: str, profile) -> float:
    """Confidence that the chosen encoding strategy is appropriate.
    
    Formula (documented inline):
    - Frequency encoding: 
        base = 0.7
        bonus = min(0.3, unique_ratio * 0.3)  # more unique values → more justification
        If unique count is not available from profile, default to 0.8
    - One-hot encoding:
        Not used in current implementation (all categoricals → frequency).
        Reserved for future.
    - None (not categorical):
        confidence = 1.0
    
    Returns: float in [0.0, 1.0]
    """
    ...

def compute_scaling_confidence(column: str, dtype: str, profile) -> float:
    """Confidence that the chosen scaling strategy is appropriate.
    
    Formula (documented inline):
    - Robust scaler (outliers present):
        outlier_rate = outlier_count / row_count
        confidence = max(0.3, 1.0 - outlier_rate * 10)
        # If 2% outliers → confidence 0.8; if 10% outliers → confidence 0.3
    - Standard scaler (no outliers):
        confidence = 0.9  # generally safe default
    - MinMax scaler:
        Not used in current implementation (reserved for future).
    - None (not numeric):
        confidence = 1.0
    
    Returns: float in [0.0, 1.0]
    """
    ...
```

### `backend/app/agents/state.py` — Extended PreprocessingPlan

```python
class PreprocessingPlan(BaseModel):
    encoding_strategies: dict[str, str] = {}  # {col: "onehot"|"frequency"|"none"}
    scaling_strategies: dict[str, str] = {}   # {col: "standard"|"minmax"|"robust"|"none"}
    datetime_features: dict[str, list[str]] = {}  # {col: ["year","month","day","dayofweek"]}
    
    # ── New field ──
    confidence: dict[str, dict] = {}  
        # {col: {"encoding": 0.8, "scaling": 0.9}} — one or both per column
```

### `backend/app/api/routes/pipeline.py` — SSE Endpoint

```python
import asyncio
from fastapi.responses import StreamingResponse

@router.get("/run/{run_id}/stream")
async def stream_run_events(run_id: str):
    """SSE endpoint that streams pipeline execution events.
    
    Events are SSE-format text lines:
    event: step-started
    data: {"step_name": "profiler", "timestamp": "2026-07-03T12:00:00Z", "message": "Profiling started"}
    
    event: step-completed
    data: {"step_name": "profiler", "timestamp": "2026-07-03T12:00:05Z", "message": "Profiling completed"}
    
    event: run-completed
    data: {"run_id": "...", "status": "completed"}
    
    event: run-failed
    data: {"run_id": "...", "status": "failed", "error": "..."}
    """
    async def event_generator():
        # Check run status first (already completed?)
        # If running, subscribe to an in-memory event queue
        # The background task pushes events to this queue
        # Read from queue and yield SSE-formatted strings
        # On completion/failure, yield final event and close
        ...
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # Disable Nginx buffering
        },
    )
```

**Event queue mechanism:** Use an `asyncio.Queue` per run, stored in a module-level `dict[str, asyncio.Queue]`. The background task (modified to be async-aware or use a thread-safe queue) pushes `{"event": ..., "data": ...}` dicts. The SSE endpoint reads from the queue. When the queue is empty and the run is complete, the generator exits.

**Thread safety:** The background task currently uses synchronous code (`def _run_pipeline_background`). To communicate with the async SSE endpoint, use a `queue.Queue` (thread-safe) bridged to an `asyncio.Queue` via a small helper. Alternatively, store events in the `RunStep` table and poll — but that defeats the purpose of SSE. Recommended approach: use `asyncio.Queue` and run the background pipeline in a separate thread that pushes events to the queue via `loop.call_soon_threadsafe()`.

### Backend Dataflow (M8 — SSE)

```
Frontend connects to GET /api/pipeline/run/{id}/stream
  → Backend checks run exists
  → If run already completed: immediately sends all step events + run-completed, then closes
  → If run pending/running: subscribes to event queue
  → Background task runs pipeline, after each node:
      1. Persists result to RunStep (as before)
      2. Pushes step-started / step-completed event to queue
  → SSE endpoint reads from queue, writes to response stream
  → When run completes, pushes run-completed event and closes

Frontend EventSource.onmessage:
  → Parses event type
  → On step-started: updates step progress UI (e.g., "Profiler running...")
  → On step-completed: stores result, updates UI (e.g., "Profiler done!")
  → On run-completed: stops listening, renders full results
  → On error or close: falls back to polling GET /api/pipeline/run/{id}
```

### Frontend — usePipelineSSE Hook

```typescript
interface UsePipelineSSEReturn {
  steps: RunStep[];           // Completed steps
  currentStep: string | null; // Name of currently running step, or null
  status: RunStatus;
  error: string | null;
  isLive: boolean;            // True if SSE connected, false if polling fallback
}

function usePipelineSSE(runId: string | null): UsePipelineSSEReturn {
  // 1. If EventSource is available, connect to /api/pipeline/run/{runId}/stream
  // 2. Parse SSE events, update state
  // 3. On error or unsupported browser, fall back to polling via existing usePipelineRun
  // 4. On unmount, close EventSource connection
}
```

The existing `usePipelineRun` hook is modified to:
- Accept an optional `useSSE: boolean` parameter
- When `useSSE = true`, delegate to `usePipelineSSE` 
- When SSE fails or unsupported, fall back to polling
- Both paths ultimately set the same state (`profile`, `cleaningPlan`, etc.) so the rest of the UI is unchanged

## Database Impact
- No new tables or schema changes. The `RunStep` table continues to store the canonical result.
- SSE events are ephemeral (in-memory queue). Historical SSE streams are not replayed — completed runs immediately return all events from the DB.

## Neo4j Impact
None.

## Frontend Impact

### New components
- `StepProgress.tsx` — Visual step indicator showing pipeline progress. Renders a vertical timeline or horizontal stepper with agent names (Profiler, Cleaner, Preprocessor, Insight, Explainer). Completed steps show a checkmark, current step shows an animated spinner, pending steps are dimmed. Updates in real-time via SSE.

### Modified components
- `ProfilePage.tsx` — Show `StepProgress` during pipeline execution (between trigger and completion). Once complete, hide progress and show results as before.
- `usePipelineRun.ts` — Add SSE mode with transparent fallback. The hook's public interface remains the same so page components don't need conditional logic.
- `types/pipeline.ts` — Add `SseEvent`, `StepProgress` types.

## API Endpoints Involved

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/pipeline/run/{id}/stream` | SSE event stream (NEW) |
| POST | `/api/pipeline/run` | Trigger run (unchanged) |
| GET | `/api/pipeline/run/{id}` | Poll fallback (unchanged) |

## Implementation Plan

### Step 1: Extend explanation schema with counterfactual fields
**What changes:** Add `alternative_considered` and `why_rejected` to `ColumnExplanation` in `explanation_schema.py`
**What to verify:** Pydantic validation accepts new fields; existing serialization still works (new fields have defaults)

### Step 2: Update ExplainerAgent prompt
**What changes:** Modify SYSTEM_PROMPT and USER_PROMPT_TEMPLATE in `explainer_agent.py` to request alternatives
**What to verify:** LLM response parsing doesn't break if fields are missing (they have defaults); unit test with mocked LLM includes new fields

### Step 3: Create confidence derivation module
**What changes:** Write `backend/app/core/preprocessing/confidence.py` with `compute_encoding_confidence()` and `compute_scaling_confidence()`
**What to verify:** Formulas produce expected 0–1 range; edge cases (no outliers → 0.9, many outliers → low)

### Step 4: Wire confidence into strategy_selector and state
**What changes:** Modify `strategy_selector.py` to call confidence functions; add `confidence` field to `PreprocessingPlan` in `state.py`
**What to verify:** Strategy selection results include confidence values; PreprocessingPlan serializes correctly

### Step 5: Create SSE event queue infrastructure
**What changes:** Add `_event_queues: dict[str, asyncio.Queue]` module-level dict in `pipeline.py`; add `push_event()` and `pop_events()` helpers
**What to verify:** Queue is thread-safe; events can be pushed from background thread and read from async endpoint

### Step 6: Create SSE endpoint
**What changes:** Add `GET /api/pipeline/run/{id}/stream` route in `pipeline.py` with `StreamingResponse`
**What to verify:** SSE format is correct (`event:` / `data:` lines); completed runs immediately send all events; pending runs stream live events

### Step 7: Modify background pipeline to emit events
**What changes:** Update `_run_pipeline_background()` to push step-started/step-completed events to the queue after each node
**What to verify:** Events are emitted in correct order; final event matches run status; RunStep persistence still works

### Step 8: Frontend — usePipelineSSE hook
**What changes:** Create `usePipelineSSE.ts` with EventSource-based connection and polling fallback
**What to verify:** Events parse correctly; step progress updates in real-time; fallback works when SSE unavailable

### Step 9: Build StepProgress component
**What changes:** Create `StepProgress.tsx` with animated step indicator
**What to verify:** Correctly shows completed/running/pending states; animates smoothly on transitions

### Step 10: Wire into ProfilePage
**What changes:** Modify `ProfilePage.tsx` to show `StepProgress` during pipeline execution; auto-switch to results on completion
**What to verify:** Full flow: upload → trigger → see live progress → see results

### Step 11: Unit tests for confidence formulas
**What changes:** Write `test_confidence.py`
**What to verify:** Confidence values in [0,1]; edge cases (constant column, no outliers, high outlier rate)

### Step 12: Integration test for SSE endpoint
**What changes:** Write `test_sse_endpoint.py`
**What to verify:** Events arrive in correct step order; final event matches Run status; completed runs return events immediately; nonexistent run returns 404

## Test Plan

### Unit Tests (8 tests minimum)

| Test File | Test Functions | Coverage |
|-----------|---------------|----------|
| `test_confidence.py` | `test_encoding_confidence_frequency`, `test_encoding_confidence_none`, `test_scaling_confidence_robust_low_outliers`, `test_scaling_confidence_robust_high_outliers`, `test_scaling_confidence_standard`, `test_scaling_confidence_no_numeric` | All formula branches |

### Integration Tests (4 tests)

| Test File | Test Functions | Coverage |
|-----------|---------------|----------|
| `test_sse_endpoint.py` | `test_sse_streams_events_in_order`, `test_sse_completed_run_returns_immediately`, `test_sse_nonexistent_run_returns_404`, `test_sse_step_matches_persisted_run_step` | Happy path + error + consistency |

## Logging / Debugging Notes
- Log SSE connection: "SSE: client connected for run {run_id}"
- Log SSE disconnect: "SSE: client disconnected for run {run_id}"
- Log event emission: "SSE: pushing event {event_type} for run {run_id}"
- Log confidence computation: "Confidence: col={col} encoding={enc_conf:.2f} scaling={sc_conf:.2f}"
- Log fallback trigger: "SSE: connection failed, falling back to polling for run {run_id}"

## Tracker Table

| # | Step | Code | UT | IT | E2E | Docs | Done |
|---|---|---|---|---|---|---|---|---|
| 1 | Extend explanation schema (alternative_considered, why_rejected) | [x] | [ ] | [ ] | [ ] | [x] | [x] |
| 2 | Update ExplainerAgent prompt for counterfactuals | [x] | [ ] | [ ] | [ ] | [x] | [x] |
| 3 | Create confidence.py with derivation formulas | [x] | [x] | [ ] | [ ] | [x] | [x] |
| 4 | Wire confidence into strategy_selector + state | [x] | [x] | [ ] | [ ] | [x] | [x] |
| 5 | Create SSE event queue infrastructure | [x] | [ ] | [x] | [ ] | [x] | [x] |
| 6 | Create GET /api/pipeline/run/{id}/stream endpoint | [x] | [ ] | [x] | [ ] | [x] | [x] |
| 7 | Modify background pipeline to emit SSE events | [x] | [ ] | [x] | [ ] | [x] | [x] |
| 8 | Frontend: usePipelineSSE hook with polling fallback | [x] | [ ] | [ ] | [ ] | [x] | [x] |
| 9 | Build StepProgress component | [x] | [ ] | [ ] | [ ] | [x] | [x] |
| 10 | Wire StepProgress into ProfilePage | [x] | [ ] | [ ] | [ ] | [x] | [x] |
| 11 | Unit tests for confidence formulas | [x] | [x] | [ ] | [ ] | [x] | [x] |
| 12 | Integration test for SSE endpoint | [x] | [ ] | [x] | [ ] | [x] | [x] |

## Open Questions / Risks
- **SSE + background thread coordination:** The `_run_pipeline_background()` function runs in a FastAPI `BackgroundTasks` thread. Pushing events to an `asyncio.Queue` from a thread requires `loop.call_soon_threadsafe()`. Solution: store a reference to the event loop at connection time, or use a thread-safe `queue.Queue` bridged by a small async helper.
- **Event replay for late connections:** If a client connects after some steps have completed, those events are lost unless we check the DB. Solution: on SSE connection, first query the DB for completed steps and emit them immediately, then subscribe to the live queue for remaining steps.
- **Browser compatibility:** `EventSource` is supported in all modern browsers. For environments where it's unavailable (very old browsers, some test frameworks), the polling fallback is seamless.
- **Confidence formula caveat:** The confidence values are heuristics based on simple rules, not statistical guarantees. The formulas are fully documented inline so users and reviewers can judge their validity. Interviewers should appreciate the transparency.

---
