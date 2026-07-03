# Task 07 — Data Leakage Detection + Health/Readiness Scoring (M7)

## Goal
Add a data leakage detection module and an overall dataset health/readiness score. The leakage detector identifies common data-science pitfalls (ID-like columns, near-constant columns, near-duplicate column pairs, target leakage risks). The health score aggregates completeness, duplicate rate, outlier rate, and leakage flags into a single 0–100 score with transparent sub-scores. Both are wired into the ProfilerAgent — no new LangGraph node.

**PRD sections satisfied:** §3 (Goals — fuller profile), §6.2 (ProfilerAgent extended, no new agent), §8 (#2 Automatic dataset profiling extended), §9 (Reproducibility — scores are documented formulas over computed statistics).

## Scope
- `core/profiling/leakage_detector.py` — 5 detection functions
- `core/scoring/health_score.py` — weighted, documented 0–100 score + sub-scores
- Extend `ProfileResult` in `agents/state.py` with leakage info + health score
- Wire into `ProfilerAgent` (not a new agent) and inline profiling in `datasets.py`
- Extend API response schemas (no new endpoint needed — profile response already carries the full result)
- Frontend: health score header component + leakage warnings list
- Unit tests for every detector and scorer function

## Assumptions
- M1–M6 profiling infrastructure is complete and tested
- ProfilerAgent has access to `PipelineState.target_column` for target-dependent leakage checks
- All scores are deterministic mathematical formulas over existing computed statistics — no LLM involvement
- No new third-party dependencies needed (pandas, numpy, scipy are sufficient)
- The existing `UploadResponse.profile` dict and `RunStep.result_json` already carry the full profile; extending them with new fields requires no new API endpoint

## Relevant Files (need to be created or modified)

| # | File | Action | Purpose |
|---|------|--------|---------|
| 1 | `backend/app/core/profiling/leakage_detector.py` | Create | Target duplication, ID-like columns, near-constants, near-duplicate column pairs, high target correlation |
| 2 | `backend/app/core/scoring/__init__.py` | Create | Package init |
| 3 | `backend/app/core/scoring/health_score.py` | Create | Weighted 0–100 health score + sub-scores |
| 4 | `backend/app/agents/state.py` | Modify | Extend ProfileResult with `leakage` and `health_score` fields |
| 5 | `backend/app/agents/profiler_agent.py` | Modify | Call leakage_detector and health_score after existing profiling |
| 6 | `backend/app/api/routes/datasets.py` | Modify | Include leakage flags (target-independent) and health score in inline `_run_profiling()` |
| 7 | `backend/app/schemas/pipeline.py` | Modify | Add `LeakageWarning` and `HealthScore` response schemas |
| 8 | `frontend/src/types/profile.ts` | Modify | Add TypeScript types for leakage warnings and health score |
| 9 | `frontend/src/components/profile/HealthScoreCard.tsx` | Create | Health score gauge/display component |
| 10 | `frontend/src/components/profile/LeakageWarnings.tsx` | Create | Leakage warnings list component |
| 11 | `frontend/src/pages/ProfilePage.tsx` | Modify | Wire health score into existing header; add leakage warnings tab or inline section |
| 12 | `backend/tests/unit/test_leakage_detector.py` | Create | Tests for all 5 leakage detection functions |
| 13 | `backend/tests/unit/test_health_score.py` | Create | Tests for health score formula + edge cases |

## File-by-File / Function-by-Function Audit

### `backend/app/core/profiling/leakage_detector.py`

```python
def detect_id_like_columns(df: pd.DataFrame) -> list[dict]:
    """Identify columns that look like ID/primary keys.
    
    Heuristic: column name contains 'id', or column has all unique values
    and is integer/string type. Returns list of {column, reason}.
    """

def detect_near_constant_columns(df: pd.DataFrame, threshold: float = 0.95) -> list[dict]:
    """Detect columns where a single value dominates >= threshold% of rows.
    
    Returns list of {column, dominant_value, prevalence_pct}.
    """

def detect_near_duplicate_column_pairs(df: pd.DataFrame, threshold: float = 0.95) -> list[dict]:
    """Find column pairs with correlation >= threshold (near-duplicate columns).
    
    Uses correlation matrix for numeric pairs. For categorical pairs,
    uses Cramér's V or simple value-overlap ratio.
    Returns list of {col_1, col_2, similarity, metric}.
    """

def detect_target_leakage(df: pd.DataFrame, target_column: str) -> list[dict]:
    """Check for columns that might leak the target.
    
    1. Target duplication: is the target column duplicated as another column?
    2. High target correlation: is any column nearly perfectly correlated 
       with the target? (Pearson |r| > 0.95 for numeric, high Cramér's V for categorical)
    
    Requires target_column to be non-empty. Returns empty list if no target.
    Returns list of {column, target_column, risk_type, score, explanation}.
    """

def detect_target_duplication(df: pd.DataFrame, target_column: str) -> list[dict]:
    """Check if target_column values are duplicated elsewhere.
    
    Looks for columns that have the same unique values as the target
    (value-for-value match or near-match). Returns [{column, match_pct}].
    """
```

**Design notes:**
- `detect_id_like_columns` checks `col.lower()` for substrings "id", "key", "uuid", "hash", "code". Also flags any column where all values are unique AND the column is not the target (if target is known).
- `detect_near_constant_columns` uses `value_counts(normalize=True).max()` – if the top value frequency >= threshold, flag it.
- `detect_near_duplicate_column_pairs` for numeric columns uses the existing correlation matrix (built by `correlation.py`). For non-numeric pairs, compute overlap ratio: `(value matches / total rows) >= threshold`.
- `detect_target_leakage` and `detect_target_duplication` return empty lists when `target_column` is empty/falsy (safe for inline profiling on upload where no target is known).

### `backend/app/core/scoring/health_score.py`

```python
def compute_health_score(
    row_count: int,
    column_count: int,
    nulls: dict,
    duplicates: dict,
    outliers: dict,
    leakage_warnings: list[dict],
    memory_usage_bytes: int | None = None,
) -> dict:
    """Compute a 0–100 dataset health score with documented sub-scores.
    
    Formula (each sub-score is 0-100, final is weighted average):
    
    completeness_score = 100 * (1 - total_null_cells / total_cells)
        # total_null_cells = sum of null_count across all columns
        # total_cells = row_count * column_count
        # Weight: 25%
    
    duplicate_score = 100 * (1 - duplicate_count / row_count) if row_count > 0 else 100
        # Weight: 20%
    
    outlier_score = 100 * (1 - total_outlier_rows / (row_count * numeric_column_count))
        # total_outlier_rows = sum of outlier_count across columns with outliers
        # If no numeric columns, outlier_score = 100
        # Weight: 20%
    
    leakage_penalty = min(100, len(leakage_warnings) * 15)
        # Each leakage warning subtracts up to 15 points, capped at 100
        # Weight: 20%
    
    correlation_quality = 100  # baseline
        # If correlation_matrix has any NaN or constant columns, subtract
        # Weight: 15%
    
    final_score = (
        0.25 * completeness_score +
        0.20 * duplicate_score +
        0.20 * outlier_score +
        0.20 * (100 - leakage_penalty) +
        0.15 * correlation_quality
    )
    final_score = max(0, min(100, round(final_score, 1)))
    
    Returns:
        {
            "overall": float,        # 0-100 rounded to 1 decimal
            "completeness": float,    # 0-100
            "duplicate_rate": float,  # 0-100
            "outlier_rate": float,    # 0-100
            "leakage_risk": float,    # 0-100 (inverted: 100 = no risk)
            "correlation_quality": float,  # 0-100
            "weighted_breakdown": {
                "completeness_pct": 0.25,
                "duplicate_pct": 0.20,
                "outlier_pct": 0.20,
                "leakage_pct": 0.20,
                "correlation_pct": 0.15,
            }
        }
    """
```

The weights and formulas are documented in the file as a Python docstring and in this task's acceptance criteria. The formula is intentionally transparent so an interviewer can read it and verify the logic.

### `backend/app/agents/state.py` — Extended ProfileResult

```python
class LeakageWarning(BaseModel):
    column: str = ""
    warning_type: str  # "id_like" | "near_constant" | "near_duplicate_column" | "target_leakage" | "target_duplication"
    detail: str  # Human-readable explanation
    score: float = 0.0  # Severity 0-1 (1 = most severe)

class HealthScore(BaseModel):
    overall: float        # 0-100
    completeness: float
    duplicate_rate: float
    outlier_rate: float
    leakage_risk: float
    correlation_quality: float

class ProfileResult(BaseModel):
    # Existing fields unchanged
    shape: tuple[int, int]
    dtypes: dict[str, str]
    nulls: dict[str, dict]
    duplicates: dict
    outliers: dict[str, dict]
    correlation_matrix: dict[str, dict[str, float]] | None = None
    
    # New fields
    leakage_warnings: list[LeakageWarning] = []
    health_score: HealthScore | None = None
```

### `backend/app/agents/profiler_agent.py` — Modified

Add calls after existing profiling:
```python
from app.core.profiling.leakage_detector import (
    detect_id_like_columns,
    detect_near_constant_columns,
    detect_near_duplicate_column_pairs,
    detect_target_leakage,
)
from app.core.scoring.health_score import compute_health_score

# After existing profiling calls:
leakage_warnings = []
leakage_warnings.extend(detect_id_like_columns(df))
leakage_warnings.extend(detect_near_constant_columns(df))
leakage_warnings.extend(detect_near_duplicate_column_pairs(df))

# Target-dependent checks (safe: returns [] if no target)
target_column = state.target_column
if target_column and target_column in df.columns:
    leakage_warnings.extend(detect_target_leakage(df, target_column))

health = compute_health_score(
    row_count=n_rows,
    column_count=n_cols,
    nulls=nulls,
    duplicates=duplicates,
    outliers=outliers,
    leakage_warnings=leakage_warnings,
)
```

Helper functions `_build_profile_result()` should assemble the full `ProfileResult` including the new fields.

### `backend/app/core/scoring/health_score.py` — Full Spec

- Pure function: `compute_health_score(...) -> dict` with NO side effects (no DB, no IO, no logging)
- All sub-scores are 0–100 where 100 = perfect
- The formula and weights are documented in a module-level docstring and inline comments
- Edge cases: 0 rows → all scores default to 100; 0 columns → all scores default to 100; no numeric columns → outlier_rate = 100; no nulls → completeness = 100

## Backend Dataflow (M7)

```
Upload CSV → datasets.py inline profiling:
  → runs existing profiling (dtype, nulls, duplicates, outliers, correlation)
  → runs leakage detection (target-independent: ID columns, near-constants, near-duplicate pairs)
  → runs health scoring
  → returns UploadResponse with extended profile dict

Trigger pipeline → ProfilerAgent (inside LangGraph):
  → runs existing profiling
  → runs full leakage detection (including target-dependent checks if target_column set)
  → runs health scoring
  → stores extended ProfileResult in PipelineState

Frontend reads /api/pipeline/run/{id}:
  → parses profile from profiler step result_json
  → renders health score in header area
  → shows leakage warnings in the Overview tab or a dedicated section
```

## Database Impact
- No new tables. Existing `run_step.result_json` stores the extended profile (new fields serialized as JSON).
- No schema migration needed.

## Neo4j Impact
None.

## Frontend Impact

### New components
- `HealthScoreCard.tsx` — displays the overall 0–100 score with a color-coded gauge (red < 50, amber 50–75, green > 75). Shows sub-scores in a compact grid (completeness, duplicate rate, outlier rate, leakage risk, correlation quality).
- `LeakageWarnings.tsx` — renders a list of leakage warnings with type badges (ID-like, Near-constant, Duplicate column, Target leakage, Target duplication). Each warning has a severity indicator and detail text.

### Modified components
- `ProfilePage.tsx` — Replace the existing simple health score badge (lines 233-237) with the full `HealthScoreCard`. Add leakage warnings as a collapsible section in the Overview tab or as an inline warning list.
- `types/profile.ts` — Add `LeakageWarning`, `HealthScore` TypeScript interfaces.

## API Endpoints Involved

| Method | Path | Purpose | Change |
|--------|------|---------|--------|
| POST | `/api/datasets/upload` | Upload + profile (now includes leakage + health) | Extended response |
| GET | `/api/pipeline/run/{run_id}` | Get run results (now includes leakage + health in profile) | Extended response |

**No new endpoint.** The existing profile response is extended.

## Implementation Plan

### Step 1: Create leakage_detector.py
**What changes:** Write `backend/app/core/profiling/leakage_detector.py` with 5 detection functions
**What to verify:** Each function returns correct results for known inputs; handles edge cases (empty DF, single column, no target column)

### Step 2: Create scoring package + health_score.py
**What changes:** Write `backend/app/core/scoring/__init__.py` and `backend/app/core/scoring/health_score.py`
**What to verify:** Formula produces expected 0–100 range; edge cases (empty dataset, perfect dataset, worst-case dataset)

### Step 3: Extend state models
**What changes:** Add `LeakageWarning`, `HealthScore` models; extend `ProfileResult` with new fields
**What to verify:** Extended ProfileResult serializes correctly; backward-compatible with existing JSON

### Step 4: Wire into ProfilerAgent
**What changes:** Modify `profiler_agent.py` to call leakage detection and health scoring
**What to verify:** ProfilerAgent returns extended ProfileResult; target-dependent checks only run when target_column is set; no regression on existing profile fields

### Step 5: Wire into inline profiling in datasets.py
**What changes:** Modify `_run_profiling()` in `datasets.py` to include leakage (target-independent) and health scoring
**What to verify:** Upload response includes new fields; backward-compatible

### Step 6: Update API schemas
**What changes:** Add `LeakageWarning` and `HealthScore` to `schemas/pipeline.py`
**What to verify:** Response validation passes for new fields

### Step 7: Frontend types
**What changes:** Add `LeakageWarning`, `HealthScore` interfaces to `types/profile.ts`
**What to verify:** Types compile correctly

### Step 8: Build HealthScoreCard component
**What changes:** Create `HealthScoreCard.tsx` with gauge + sub-score grid
**What to verify:** Renders correctly for score ranges 0, 50, 100; handles missing sub-scores

### Step 9: Build LeakageWarnings component
**What changes:** Create `LeakageWarnings.tsx` with warning list + type badges
**What to verify:** Renders correctly for empty list, single warning, many warnings

### Step 10: Wire into ProfilePage
**What changes:** Replace existing health badge with `HealthScoreCard`; add leakage warnings section
**What to verify:** Health score renders from live profile data; leakage warnings display correctly

### Step 11: Unit tests for leakage_detector
**What changes:** Write `test_leakage_detector.py`
**What to verify:** All 5 detection functions tested with known inputs and edge cases

### Step 12: Unit tests for health_score
**What changes:** Write `test_health_score.py`
**What to verify:** Formula correctness; edge cases; weight verification

## Test Plan

### Unit Tests (14 tests minimum)

| Test File | Test Functions | Coverage |
|-----------|---------------|----------|
| `test_leakage_detector.py` | `test_detect_id_like_columns_by_name`, `test_detect_id_like_columns_all_unique`, `test_detect_id_like_columns_no_id`, `test_detect_near_constant_columns`, `test_detect_near_constant_all_unique`, `test_detect_near_duplicate_numeric`, `test_detect_near_duplicate_categorical`, `test_detect_near_duplicate_no_match`, `test_detect_target_leakage_high_corr`, `test_detect_target_leakage_no_target`, `test_detect_target_duplication` | All 5 functions + edge cases |
| `test_health_score.py` | `test_perfect_dataset`, `test_all_nulls`, `test_all_duplicates`, `test_many_outliers`, `test_many_leakage_warnings`, `test_empty_dataset`, `test_weight_verification` | All branches + formula verification |

### Integration Tests (no new files — existing tests verify the extended profile is returned)

## Logging / Debugging Notes
- Log each leakage detection pass at INFO: "LeakageDetector: found {n} ID-like columns, {n} near-constants, {n} near-duplicate pairs"
- Log health score at INFO: "HealthScore: overall={score} completeness={c} duplicates={d} outliers={o} leakage={l}"
- If target-dependent checks are skipped (no target_column), log at DEBUG: "LeakageDetector: target-dependent checks skipped (no target column)"
- Log each individual warning at DEBUG level

## Tracker Table

| # | Step | Code | UT | IT | E2E | Docs | Done |
|---|---|---|---|---|---|---|---|---|
| 1 | Create leakage_detector.py (5 functions) | [x] | [x] | [ ] | [ ] | [x] | [x] |
| 2 | Create scoring package + health_score.py | [x] | [x] | [ ] | [ ] | [x] | [x] |
| 3 | Extend state models (LeakageWarning, HealthScore, ProfileResult) | [x] | [ ] | [ ] | [ ] | [x] | [x] |
| 4 | Wire leakage + health into ProfilerAgent | [x] | [ ] | [ ] | [ ] | [x] | [x] |
| 5 | Wire into inline profiling in datasets.py | [x] | [ ] | [ ] | [ ] | [x] | [x] |
| 6 | Update API schemas | [x] | [ ] | [ ] | [ ] | [x] | [x] |
| 7 | Frontend types for LeakageWarning + HealthScore | [x] | [ ] | [ ] | [ ] | [x] | [x] |
| 8 | Build HealthScoreCard component | [x] | [ ] | [ ] | [ ] | [x] | [x] |
| 9 | Build LeakageWarnings component | [x] | [ ] | [ ] | [ ] | [x] | [x] |
| 10 | Wire health score + leakage into ProfilePage | [x] | [ ] | [ ] | [ ] | [x] | [x] |
| 11 | Unit tests for leakage_detector | [x] | [x] | [ ] | [ ] | [x] | [x] |
| 12 | Unit tests for health_score | [x] | [x] | [ ] | [ ] | [x] | [x] |

## Open Questions / Risks
- **Leakage detection with target_column during profiling:** The ProfilerAgent runs inside the LangGraph pipeline where `state.target_column` is set. However, the inline profiling in `datasets.py` on upload does NOT have a target column. Target-dependent checks (`detect_target_leakage`, `detect_target_duplication`) accept an optional `target_column` parameter and return empty lists when it's empty — safe for both contexts.
- **Performance on wide datasets:** Near-duplicate column pair detection is O(n²) in column count. For datasets with >200 columns, this could be slow. Mitigation: limit pair checks to columns of the same dtype (numeric vs numeric, categorical vs categorical) and skip if >300 columns (log a warning).
- **ID column detection false positives:** A column named "product_id" with all unique values is correctly flagged as ID-like. A column named "session_id" that happens to have all unique values is also correctly flagged. Users may disagree — the warning is informational, not prescriptive. The frontend shows the reason so the user can dismiss it.
- **No new ABCs needed:** Leakage detectors are functions, not classes. Health score is a single formula. No abstract base class is justified for a single implementation.

---
