# Task 04 — CleanerAgent + PreprocessorAgent + Encoding/Scaling + Download (M4)

## Goal
Add the cleaning and preprocessing pipeline stages. The CleanerAgent handles duplicate and outlier removal decisions (rule-based). The PreprocessorAgent applies encoding (one-hot, ordinal/frequency) and scaling (standard, min-max, robust) using the strategy pattern from `core/interfaces/`. The download endpoint streams the cleaned CSV back to the user.

## Scope
- `CleanerAgent` node (rule-based, no LLM)
- `PreprocessorAgent` node (rule-based strategy selection + application)
- `core/preprocessing/encoders.py` — one-hot and frequency encoders
- `core/preprocessing/scalers.py` — standard, min-max, robust scalers
- `core/preprocessing/strategy_selector.py` — decides which encoder/scaler per column
- `core/interfaces/encoder.py` — abstract base class
- `core/interfaces/scaler.py` — abstract base class
- `core/interfaces/outlier_strategy.py` — abstract base class
- Download endpoint (`GET /api/export/cleaned-csv/{run_id}`)
- Update LangGraph graph with new nodes
- Frontend: preprocessing suggestion cards + apply buttons + download button

## Assumptions
- M1-M3 profiling + graph infrastructure is complete
- User has already triggered a profiling run and has a run_id
- Cleaning strategies are deterministic rules (not ML-based)
- Preprocessing produces a new file (non-destructive), stored at `data/processed/{run_id}.csv`

## Relevant Files (need to be created or modified)

| # | File | Action | Purpose |
|---|------|--------|---------|
| 1 | `backend/app/core/preprocessing/__init__.py` | Create | Package init |
| 2 | `backend/app/core/preprocessing/encoders.py` | Create | OneHotEncoder, FrequencyEncoder classes |
| 3 | `backend/app/core/preprocessing/scalers.py` | Create | StandardScaler, MinMaxScaler, RobustScaler classes |
| 4 | `backend/app/core/preprocessing/strategy_selector.py` | Create | Strategy selection rules |
| 5 | `backend/app/core/interfaces/encoder.py` | Modify | Concrete abstract base |
| 6 | `backend/app/core/interfaces/scaler.py` | Modify | Concrete abstract base |
| 7 | `backend/app/core/interfaces/outlier_strategy.py` | Modify | Concrete abstract base |
| 8 | `backend/app/agents/cleaner_agent.py` | Create | LangGraph node for cleaning decisions |
| 9 | `backend/app/agents/preprocessor_agent.py` | Create | LangGraph node for preprocessing |
| 10 | `backend/app/agents/graph.py` | Modify | Add cleaner + preprocessor nodes |
| 11 | `backend/app/agents/state.py` | Modify | Update CleaningPlan, PreprocessingPlan models |
| 12 | `backend/app/api/routes/export.py` | Create | Download cleaned CSV endpoint |
| 13 | `backend/app/main.py` | Modify | Register export router |
| 14 | `backend/app/schemas/pipeline.py` | Modify | Add cleaning/preprocessing schemas |
| 15 | `frontend/src/components/preprocessing/` | Create | Suggestion cards, apply buttons |
| 16 | `frontend/src/pages/ProfilePage.tsx` | Modify | Add preprocessing tab |
| 17 | `frontend/src/hooks/usePipelineRun.ts` | Modify | Add apply/accept methods |
| 18 | `backend/tests/unit/test_encoders.py` | Create | Tests for encoder classes |
| 19 | `backend/tests/unit/test_scalers.py` | Create | Tests for scaler classes |
| 20 | `backend/tests/unit/test_strategy_selector.py` | Create | Tests for strategy selection |
| 21 | `backend/tests/unit/test_cleaner_agent.py` | Create | Tests for CleanerAgent |
| 22 | `backend/tests/unit/test_preprocessor_agent.py` | Create | Tests for PreprocessorAgent |
| 23 | `backend/tests/integration/test_export_endpoint.py` | Create | Download endpoint tests |

## File-by-File / Function-by-Function Audit

### `backend/app/core/interfaces/encoder.py`
```python
class Encoder(ABC):
    @abstractmethod
    def fit(self, column: pd.Series) -> None: ...
    @abstractmethod
    def transform(self, column: pd.Series) -> pd.DataFrame: ...
    @abstractmethod
    def get_feature_names(self) -> list[str]: ...
```

### `backend/app/core/interfaces/scaler.py`
```python
class Scaler(ABC):
    @abstractmethod
    def fit(self, column: pd.Series) -> None: ...
    @abstractmethod
    def transform(self, column: pd.Series) -> pd.Series: ...
    @abstractmethod
    def get_params(self) -> dict: ...
```

### `backend/app/core/preprocessing/encoders.py`
- `class OneHotEncoder(Encoder)` — fits on column unique values, transforms to k binary columns with drop_first=False for transparency
- `class FrequencyEncoder(Encoder)` — replaces categories with their frequency in the training set (good for high-cardinality)
- Each encoder stores fitted state (mappings, feature names)

### `backend/app/core/preprocessing/scalers.py`
- `class StandardScaler(Scaler)` — (x - mean) / std
- `class MinMaxScaler(Scaler)` — (x - min) / (max - min)
- `class RobustScaler(Scaler)` — (x - median) / IQR
- Each uses scikit-learn internally but exposes a consistent interface

### `backend/app/core/preprocessing/strategy_selector.py`
```python
def select_strategies(profile: ProfileResult) -> PreprocessingPlan:
    """Rule-based strategy selection based on profile."""
```
Rules:
1. **Categorical columns:** if unique values < 10 → one-hot encode; else → frequency encode
2. **Numeric columns with outliers present:** → RobustScaler
3. **Numeric columns with high skew (>|1|):** → MinMaxScaler (preserves distribution shape better)
4. **Numeric columns normal distribution:** → StandardScaler
5. **Boolean columns:** leave as-is (or label encode)
6. **DateTime columns:** extract features (year, month, day, dayofweek) then drop original

### `backend/app/agents/cleaner_agent.py`
```python
def cleaner_agent(state: PipelineState) -> dict:
    """Rule-based: decide duplicate and outlier handling strategy."""
```
Logic:
1. If duplicates exist AND duplicate_count / row_count < 0.5 (not majority duplicates) → suggest "drop"
2. If duplicates are majority (>50%) → flag as unusual, suggest "review"
3. For outliers: per column, if outlier_count / column_count < 0.05 → suggest "drop rows"
4. For columns with >5% outliers → suggest "cap/floor" (winsorize)
5. Returns CleaningPlan with per-column decisions + reasoning string

### `backend/app/agents/preprocessor_agent.py`
```python
def preprocessor_agent(state: PipelineState) -> dict:
    """Apply cleaning + preprocessing to the raw dataset, save processed file."""
```
Logic:
1. Read raw CSV
2. Apply cleaning (drop duplicates, drop/cap outliers based on cleaning_plan)
3. Apply strategy_selector.select_strategies(profile) to get PreprocessingPlan
4. Fit encoders + scalers on cleaned data
5. Transform all columns
6. Save processed DataFrame to `data/processed/{dataset_id}.csv`
7. Return `{"cleaned_df_path": ..., "processed_df_path": ...}`

## Backend Dataflow (M4)

```
User triggers run via POST /api/pipeline/run
  → ProfilerAgent runs → profile stored in state
  → CleanerAgent runs → cleaning_plan stored in state
  → PreprocessorAgent runs:
      1. Applies cleaning
      2. Selects encoding/scaling strategies
      3. Fits + transforms
      4. Saves processed CSV
      5. Stores preprocessing_plan in state
  → Run marked completed

User GET /api/pipeline/run/{run_id}
  → Returns profile + cleaning_plan + preprocessing_plan

User views preprocessing suggestions in frontend
  → See per-column strategy + reasoning
  → Click "Apply" → triggers re-run with accepted plan (or plan auto-applies)

User downloads cleaned CSV via GET /api/export/cleaned-csv/{run_id}
  → Streams processed file from data/processed/{run_id}.csv
```

## Database Impact
- No new tables. Existing `run` and `run_step` store the cleaning/preprocessing results as JSON in `result_json`.
- Processed files stored on disk at `data/processed/{run_id}.csv`.

## Neo4j Impact
None.

## Frontend Impact

### New components in `frontend/src/components/preprocessing/`
- `CleaningSuggestions.tsx` — displays duplicate/outlier handling options with reasoning
- `StrategyCards.tsx` — per-column strategy cards showing proposed encoder/scaler
- `ApplyButton.tsx` — triggers re-run with user-accepted strategies

### Modified components
- `ProfilePage.tsx` — add "Preprocessing" tab with suggestion cards
- `usePipelineRun.ts` — add `acceptPlan()` method to POST accepted strategies back to backend

## API Endpoints Involved

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/api/pipeline/run` | Trigger full pipeline (now includes cleaner + preprocessor) |
| GET | `/api/pipeline/run/{run_id}` | Get full run results including preprocessing plan |
| POST | `/api/pipeline/run/{run_id}/accept-plan` | Accept/modify preprocessing plan and re-execute |
| GET | `/api/export/cleaned-csv/{run_id}` | Download processed CSV |

## Implementation Plan

### Step 1: Create abstract interfaces (if not already concrete)
**What changes:** Flesh out `backend/app/core/interfaces/encoder.py`, `scaler.py`, `outlier_strategy.py` with full abstract methods
**What to verify:** Abstract classes cannot be instantiated; concrete classes must implement all methods

### Step 2: Implement encoder classes
**What changes:** Write `backend/app/core/preprocessing/encoders.py` with OneHotEncoder and FrequencyEncoder
**What to verify:** Fit → transform roundtrip produces correct output; handle unseen categories in transform

### Step 3: Implement scaler classes
**What changes:** Write `backend/app/core/preprocessing/scalers.py` with StandardScaler, MinMaxScaler, RobustScaler
**What to verify:** Fit → transform produces expected scaled values; inverse_transform roundtrip

### Step 4: Implement strategy selector
**What changes:** Write `backend/app/core/preprocessing/strategy_selector.py`
**What to verify:** Rule-based selection matches expected strategy for known profile inputs

### Step 5: Create CleanerAgent
**What changes:** Write `backend/app/agents/cleaner_agent.py`
**What to verify:** CleanerAgent produces correct CleaningPlan from profile; handles no-duplicates and no-outliers edge cases

### Step 6: Create PreprocessorAgent
**What changes:** Write `backend/app/agents/preprocessor_agent.py`
**What to verify:** Full apply pipeline: read → clean → encode → scale → save; verify output CSV has expected shape

### Step 7: Update graph with new nodes
**What changes:** Modify `backend/app/agents/graph.py` to add cleaner → preprocessor after profiler
**What to verify:** Full graph executes: profiler → cleaner → preprocessor → done

### Step 8: Update state models
**What changes:** Update `backend/app/agents/state.py` with richer CleaningPlan/PreprocessingPlan fields
**What to verify:** State serialization includes new fields

### Step 9: Create download endpoint
**What changes:** Write `backend/app/api/routes/export.py` — streams processed CSV with `StreamingResponse`
**What to verify:** Download returns correct file with proper Content-Disposition header

### Step 10: Update pipeline schemas
**What changes:** Update `backend/app/schemas/pipeline.py` with cleaning/preprocessing response models
**What to verify:** API responses include new plan fields

### Step 11: Frontend — Preprocessing suggestions UI
**What changes:** Create `CleaningSuggestions.tsx`, `StrategyCards.tsx`, `ApplyButton.tsx`
**What to verify:** Suggestions display correctly with mock data

### Step 12: Frontend — Add preprocessing tab to ProfilePage
**What changes:** Modify `ProfilePage.tsx` to include preprocessing tab
**What to verify:** Tab renders suggestions + strategy cards

### Step 13: Frontend — Download button
**What changes:** Add download button to ProfilePage that calls GET `/api/export/cleaned-csv/{run_id}`
**What to verify:** Clicking download triggers file save dialog

### Step 14: Unit tests for encoders, scalers, strategy selector
**What changes:** Write `test_encoders.py`, `test_scalers.py`, `test_strategy_selector.py`
**What to verify:** All tests pass with edge cases

### Step 15: Integration tests for download endpoint
**What changes:** Write `test_export_endpoint.py`
**What to verify:** Download returns CSV with expected headers and row count

## Test Plan

### Unit Tests (12 tests minimum)

| Test File | Test Functions | Coverage |
|-----------|---------------|----------|
| `test_encoders.py` | `test_onehot_fit_transform`, `test_onehot_unseen_category`, `test_frequency_encoder`, `test_frequency_encoder_unseen` | Normal + edge |
| `test_scalers.py` | `test_standard_scaler`, `test_minmax_scaler`, `test_robust_scaler`, `test_constant_column` | Normal + edge |
| `test_strategy_selector.py` | `test_low_cardinality_categorical`, `test_high_cardinality_categorical`, `test_outliers_present`, `test_high_skew`, `test_normal_distribution`, `test_boolean_column` | All rules |
| `test_cleaner_agent.py` | `test_duplicates_drop`, `test_no_duplicates`, `test_outliers_cap`, `test_no_outliers` | Logic branches |
| `test_preprocessor_agent.py` | `test_full_pipeline`, `test_handle_no_categoricals`, `test_handle_no_numerics` | Integration |

### Integration Tests (2 tests)

| Test File | Test Functions | Coverage |
|-----------|---------------|----------|
| `test_export_endpoint.py` | `test_download_cleaned_csv`, `test_download_nonexistent_run` | Happy + error |

## Logging / Debugging Notes
- Log strategy selection decisions at INFO level: "StrategySelector: col={col} type={dtype} → encoder={enc} scaler={sc}"
- Log cleaning decisions: "CleanerAgent: {col}: {action} ({reasoning})"
- Log preprocessing file writes: "PreprocessorAgent: saved processed file to {path} ({size} bytes)"
- Add DEBUG logging for fit/transform parameter values

## Tracker Table

| # | Step | Code | UT | IT | E2E | Docs | Done |
|---|---|---|---|---|---|---|---|
| 1 | Create abstract interfaces (encoder, scaler, outlier_strategy) | [x] | [x] | [x] | [ ] | [x] | [x] |
| 2 | Implement encoder classes (OneHotEncoder, FrequencyEncoder) | [x] | [x] | [x] | [ ] | [x] | [x] |
| 3 | Implement scaler classes (Standard, MinMax, Robust) | [x] | [x] | [x] | [ ] | [x] | [x] |
| 4 | Implement strategy_selector.py | [x] | [x] | [x] | [ ] | [x] | [x] |
| 5 | Create CleanerAgent | [x] | [x] | [x] | [ ] | [x] | [x] |
| 6 | Create PreprocessorAgent | [x] | [x] | [x] | [ ] | [x] | [x] |
| 7 | Update graph.py with new nodes | [x] | [x] | [x] | [ ] | [x] | [x] |
| 8 | Update state models with CleaningPlan/PreprocessingPlan | [x] | [x] | [x] | [ ] | [x] | [x] |
| 9 | Create download endpoint (export.py) | [x] | [x] | [x] | [ ] | [x] | [x] |
| 10 | Update pipeline schemas | [x] | [x] | [x] | [ ] | [x] | [x] |
| 11 | Frontend: preprocessing suggestions UI | [x] | [x] | [x] | [ ] | [x] | [x] |
| 12 | Frontend: add preprocessing tab to ProfilePage | [x] | [x] | [x] | [ ] | [x] | [x] |
| 13 | Frontend: download button | [x] | [x] | [x] | [ ] | [x] | [x] |
| 14 | Unit tests for encoders, scalers, strategy selector | [x] | [x] | [x] | [ ] | [x] | [x] |
| 15 | Integration tests for download endpoint | [x] | [x] | [x] | [ ] | [x] | [x] |

## Open Questions / Risks
- Strategy acceptance flow: for MVP, the preprocessing plan applies automatically. A "customize and apply" flow is v2. This simplifies both backend and frontend significantly.
- The processed CSV file is stored as a new file; each re-run creates a new version. This gives natural run history.
- Frequency encoder for high-cardinality categoricals may lose information. Consider target encoding if feature importance (M5) becomes unreliable. For MVP, frequency encoding is sufficient.
- Memory: the PreprocessorAgent loads the full CSV into memory. For MVP this is acceptable (200MB limit). Streaming preprocessing is v2.
