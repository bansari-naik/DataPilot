# Task 06 — ExplainerAgent: PydanticAI + Ollama + Explanation UI (M6)

## Goal
Add the final agent — the ExplainerAgent — that calls a local Ollama LLM via PydanticAI to generate natural-language explanations of all profiling, cleaning, preprocessing, and modeling decisions. This is the only agent that touches the LLM. The frontend gains an AI-generated explanation panel with per-column reasoning cards. Include graceful degradation: if Ollama is unavailable, the app still returns all other results and shows a clear "LLM not available" state.

## Scope
- `ExplainerAgent` LangGraph node (PydanticAI + Ollama)
- `llm/ollama_client.py` — thin wrapper for Ollama API
- `llm/explanation_schema.py` — PydanticAI output models
- Prompt engineering for structured explanation generation
- Graceful degradation when Ollama is not running
- Frontend: Explanation panel with summary + per-column cards
- Frontend: "LLM not available" warning state
- Update LangGraph graph to include ExplainerAgent
- E2E tests with mocked Ollama

## Assumptions
- Ollama is installed and running locally (or mocked in tests)
- Model name is configurable via `.env` (default: `qwen2.5-coder:7b`)
- PydanticAI Python package is available
- If Ollama API call fails, the graph continues and marks the explanation as unavailable (non-fatal)
- The prompt context fits within the model's context window (<4K tokens for 7B models)

## Relevant Files (need to be created or modified)

| # | File | Action | Purpose |
|---|------|--------|---------|
| 1 | `backend/app/llm/__init__.py` | Create | Package init |
| 2 | `backend/app/llm/ollama_client.py` | Create | Thin Ollama HTTP client |
| 3 | `backend/app/llm/explanation_schema.py` | Create | PydanticAI output models |
| 4 | `backend/app/agents/explainer_agent.py` | Create | LangGraph node for LLM explanation |
| 5 | `backend/app/agents/graph.py` | Modify | Add explainer agent node |
| 6 | `backend/app/agents/state.py` | Modify | Update ExplanationResult model with richer fields |
| 7 | `backend/app/config.py` | Modify | Add Ollama settings (host, timeout) |
| 8 | `frontend/src/components/explanation/` | Create | Explanation panel components |
| 9 | `frontend/src/pages/ProfilePage.tsx` | Modify | Add explanation tab |
| 10 | `backend/tests/unit/test_ollama_client.py` | Create | Tests for Ollama client (mocked) |
| 11 | `backend/tests/unit/test_explainer_agent.py` | Create | Tests for ExplainerAgent (mocked LLM) |
| 12 | `backend/tests/e2e/__init__.py` | Create | E2E test package |
| 13 | `backend/tests/e2e/test_full_pipeline.py` | Create | Full pipeline E2E with mocked Ollama |
| 14 | `backend/tests/conftest.py` | Modify | Add mocked Ollama fixtures |

## File-by-File / Function-by-Function Audit

### `backend/app/llm/ollama_client.py`
```python
class OllamaClient:
    """Thin HTTP client for Ollama API."""
    
    def __init__(self, base_url: str = "http://localhost:11434", model: str = "qwen2.5-coder:7b", timeout: int = 60):
        ...
    
    async def generate(self, prompt: str, system_prompt: str | None = None, temperature: float = 0.1) -> str:
        """Call Ollama /api/generate endpoint. Returns raw text response."""
    
    async def is_available(self) -> bool:
        """Check if Ollama is running and the model is pulled."""
```

### `backend/app/llm/explanation_schema.py`
```python
# Using PydanticAI's BaseModel for structured output
from pydantic import BaseModel
from typing import Literal

class ColumnExplanation(BaseModel):
    column: str
    issue_found: str  # e.g., "35% missing values", "5 outliers detected"
    action_taken: str  # e.g., "Dropped rows with missing values", "Capped at 1.5×IQR"
    reasoning: str  # Plain-language explanation of WHY this action was chosen

class ExplanationResult(BaseModel):
    dataset_summary: str  # 2-3 sentence overview of the dataset
    column_explanations: list[ColumnExplanation]
    overall_recommendation: str  # What the user should do next / key takeaway
    llm_available: bool  # True if LLM responded; False if degraded
    llm_model: str | None  # Model name used
```

### Prompt Design (in explainer_agent.py)
```python
SYSTEM_PROMPT = """You are a data science tutor explaining preprocessing decisions 
for a dataset. Given structured profiling data, cleaning decisions, preprocessing 
choices, and feature importance results, produce a clear, educational explanation 
in JSON format. Focus on WHY each decision was made, not just WHAT was done. 
Use simple language appropriate for a junior data scientist."""

USER_PROMPT_TEMPLATE = """Given the following data profiling results, explain the 
preprocessing decisions that were made:

DATASET: {dataset_summary_context}
PROFILE: {profile_json}
CLEANING PLAN: {cleaning_plan_json}
PREPROCESSING PLAN: {preprocessing_plan_json}
FEATURE IMPORTANCE: {feature_importance_json}

Respond with a JSON object containing:
1. dataset_summary: A 2-3 sentence plain-language overview
2. column_explanations: An array of objects, one per column that had any action taken
3. overall_recommendation: A sentence about the most important thing to know
"""
```

### `backend/app/agents/explainer_agent.py`
```python
async def explainer_agent(state: PipelineState) -> dict:
    """Generate structured explanation via Ollama + PydanticAI."""
```
Logic:
1. Check if Ollama is available via `client.is_available()`
2. If unavailable → return ExplanationResult(llm_available=False) with a message
3. If available → build prompt from state (profile, cleaning_plan, preprocessing_plan, feature_importance)
4. Call Ollama via PydanticAI with structured output parsing
5. Parse response into ExplanationResult
6. Return ExplanationResult
7. On any exception → log error, return degraded state

### Graceful Degradation
```python
try:
    if not await client.is_available():
        return {"explanation": ExplanationResult(
            dataset_summary="",
            column_explanations=[],
            overall_recommendation="Local LLM (Ollama) is not available. Install Ollama and pull a model to enable AI-powered explanations.",
            llm_available=False,
            llm_model=None
        )}
    # ... call LLM ...
except Exception as e:
    logger.error(f"ExplainerAgent: LLM call failed: {e}")
    return {"explanation": ExplanationResult(llm_available=False, ...)}
```

## Backend Dataflow (M6)

```
User triggers run (with or without target_column)
  → ProfilerAgent → CleanerAgent → PreprocessorAgent → [InsightAgent if target] → ExplainerAgent
  → ExplainerAgent:
      1. Check Ollama availability
      2. If available:
          a. Serialize profile + plans into prompt context
          b. Call PydanticAI with Ollama backend
          c. Parse structured ExplanationResult
      3. If unavailable: return degraded ExplanationResult
  → Run marked completed

User GET /api/pipeline/run/{run_id}
  → Returns all results including explanation

Frontend renders:
  - Explanation panel at the top or as a tab
  - Dataset summary text
  - Per-column explanation cards with icon/color coding
  - Overall recommendation highlighted
  - If LLM unavailable: yellow warning banner with setup instructions
```

## Database Impact
- No new tables. ExplanationResult stored as JSON in `run_step.result_json`.

## Neo4j Impact
None.

## Frontend Impact

### New components in `frontend/src/components/explanation/`
- `ExplanationPanel.tsx` — main wrapper for the explanation tab
- `DatasetSummaryCard.tsx` — renders the dataset_summary text
- `ColumnExplanationCard.tsx` — per-column card with issue, action, reasoning
- `RecommendationBanner.tsx` — highlighted overall_recommendation
- `LlmUnavailableBanner.tsx` — yellow warning when LLM is not available

### `frontend/src/pages/ProfilePage.tsx` — Modified
- Add "Explanation" tab (shown last, after Insights)
- Tab shows loading state while explanation is generated
- If llm_available=false, shows LlmUnavailableBanner with setup instructions

## API Endpoints Involved

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/api/pipeline/run` | Trigger full pipeline (now includes ExplainerAgent) |
| GET | `/api/pipeline/run/{run_id}` | Get all results including explanation |

## Implementation Plan

### Step 1: Add PydanticAI dependency
**What changes:** Update `backend/pyproject.toml` with `pydantic-ai` and `httpx` (for Ollama HTTP calls)
**What to verify:** `import pydantic_ai` works

### Step 2: Create Ollama client
**What changes:** Write `backend/app/llm/ollama_client.py`
**What to verify:** Unit test with mocked HTTP responses; check `is_available()` returns correct boolean

### Step 3: Create explanation schema
**What changes:** Write `backend/app/llm/explanation_schema.py`
**What to verify:** Pydantic models validate correctly; serialize/deserialize roundtrip

### Step 4: Create ExplainerAgent
**What changes:** Write `backend/app/agents/explainer_agent.py`
**What to verify:** Unit test with mocked Ollama returns structured ExplanationResult; test with Ollama unavailable returns degraded result

### Step 5: Update config.py with Ollama settings
**What changes:** Add `ollama_base_url`, `ollama_model_name`, `ollama_timeout` to `Settings`
**What to verify:** Config loads from .env or defaults

### Step 6: Update state.py with richer ExplanationResult
**What changes:** Ensure ExplanationResult has `llm_available` and `llm_model` fields
**What to verify:** State serialization works

### Step 7: Update graph.py to include ExplainerAgent
**What changes:** Add explainer_agent as final node (after insight_agent or preprocessor)
**What to verify:** Graph compiles and runs with explainer

### Step 8: Frontend — Dataset summary card
**What changes:** Create `DatasetSummaryCard.tsx`
**What to verify:** Renders summary text correctly

### Step 9: Frontend — Column explanation card
**What changes:** Create `ColumnExplanationCard.tsx`
**What to verify:** Renders issue, action, reasoning in card layout

### Step 10: Frontend — LLM unavailable banner
**What changes:** Create `LlmUnavailableBanner.tsx`
**What to verify:** Banner shows setup instructions when llm_available=false

### Step 11: Frontend — Explanation panel assembly
**What changes:** Create `ExplanationPanel.tsx` combining all sub-components
**What to verify:** Full explanation tab renders with/without LLM

### Step 12: Frontend — Add Explanation tab to ProfilePage
**What changes:** Modify `ProfilePage.tsx` to add explanation tab as last tab
**What to verify:** Tab shows loading → explanation cards or unavailable banner

### Step 13: E2E tests with mocked Ollama
**What changes:** Write `tests/e2e/test_full_pipeline.py` — upload → full pipeline → verify all results including explanation
**What to verify:** Full flow passes with mocked LLM

### Step 14: Final polish
**What changes:** Update README with Ollama setup instructions; add demo dataset; verify all tracker items complete
**What to verify:** Fresh clone → `pip install` → run backend → run frontend → upload demo CSV → see full pipeline

## Test Plan

### Unit Tests (6 tests minimum)

| Test File | Test Functions | Coverage |
|-----------|---------------|----------|
| `test_ollama_client.py` | `test_generate_success`, `test_generate_failure`, `test_is_available_true`, `test_is_available_false` | All client paths |
| `test_explainer_agent.py` | `test_explainer_with_mocked_llm`, `test_explainer_llm_unavailable` | Both availability paths |

### E2E Tests (2 tests)

| Test File | Test Functions | Coverage |
|-----------|---------------|----------|
| `test_full_pipeline.py` | `test_full_pipeline_with_explanation`, `test_full_pipeline_llm_unavailable` | Full flow both paths |

## Logging / Debugging Notes
- Log Ollama availability check: "ExplainerAgent: Ollama available={True/False} (model={name})"
- Log prompt size: "ExplainerAgent: prompt context ~{token_estimate} tokens"
- Log LLM response timing: "ExplainerAgent: LLM responded in {elapsed:.2f}s"
- Log structured parse success/failure: "ExplainerAgent: parsed {n} column explanations"
- Log graceful degradation: "ExplainerAgent: LLM unavailable, returning degraded response"
- Log errors: "ExplainerAgent: LLM call failed: {error_type}: {error_msg}"

## Prompt Engineering Notes
- Keep the prompt structured with clear sections
- Use temperature=0.1 for consistent structured output
- Include a JSON format example in the prompt to guide output structure
- Truncate feature_importance to top 10 features to fit context window
- If context is too large, summarize profile stats (e.g., "5 columns with >10% nulls" instead of full per-column breakdown)

## Tracker Table

| # | Step | Code | UT | IT | E2E | Docs | Done |
|---|---|---|---|---|---|---|---|---|
| 1 | Add PydanticAI dependency | [x] | [x] | [x] | [x] | [ ] | [x] |
| 2 | Create Ollama client (ollama_client.py) | [x] | [x] | [x] | [x] | [ ] | [x] |
| 3 | Create explanation schema (explanation_schema.py) | [x] | [x] | [x] | [x] | [ ] | [x] |
| 4 | Create ExplainerAgent | [x] | [x] | [x] | [x] | [ ] | [x] |
| 5 | Update config.py with Ollama settings | [x] | [x] | [x] | [x] | [ ] | [x] |
| 6 | Update state.py with richer ExplanationResult | [x] | [x] | [x] | [x] | [ ] | [x] |
| 7 | Update graph.py to include ExplainerAgent | [x] | [x] | [x] | [x] | [ ] | [x] |
| 8 | Frontend: Dataset summary card | [x] | [x] | [x] | [x] | [ ] | [x] |
| 9 | Frontend: Column explanation card | [x] | [x] | [x] | [x] | [ ] | [x] |
| 10 | Frontend: LLM unavailable banner | [x] | [x] | [x] | [x] | [ ] | [x] |
| 11 | Frontend: Explanation panel assembly | [x] | [x] | [x] | [x] | [ ] | [x] |
| 12 | Frontend: Add Explanation tab to ProfilePage | [x] | [x] | [x] | [x] | [ ] | [x] |
| 13 | E2E tests with mocked Ollama | [x] | [x] | [x] | [x] | [ ] | [x] |
| 14 | Final polish (README, demo data, tracker cleanup) | [x] | [x] | [x] | [x] | [x] | [x] |

## Open Questions / Risks
- PydanticAI integration with Ollama: PydanticAI typically works with OpenAI-compatible APIs. Ollama provides an OpenAI-compatible endpoint at `/v1/chat/completions` (since Ollama 0.1.32+). Use this rather than the raw `/api/generate` endpoint for PydanticAI compatibility.
- If PydanticAI doesn't support Ollama directly, fall back to calling the Ollama API directly and parse the JSON response manually. The explanation_schema.py models are still useful for validation.
- Prompt token budgeting: for a dataset with 20 columns, the context might be ~3K tokens, which fits in most 7B models. For wider datasets (>50 columns), consider summarization heuristics (top-N most important columns).
- Non-English explanations: the prompt is in English. If the user wants other languages, that's a v2 feature (add `language` parameter to the request).
- Ollama startup latency: the first call after Ollama starts may be slow (model loading). The is_available() check and timeout should account for this.
- Security: the prompt includes column names which could contain sensitive data. Since everything runs locally, this is acceptable. Add a warning in the README.
- What if the LLM returns malformed JSON? ExplainerAgent should catch JSON parse errors and return a degraded response: "The LLM returned an unparseable response. Try again or check your Ollama setup."
