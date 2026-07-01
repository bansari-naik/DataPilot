# Task 05 — InsightAgent: XGBoost + SHAP + Feature Importance (M5)

## Goal
Add the InsightAgent that trains a baseline XGBoost model on the preprocessed dataset and computes SHAP values for feature importance. This enables the "Feature Importance" tab in the frontend with a SHAP summary plot and a ranked feature importance bar chart.

## Scope
- `InsightAgent` LangGraph node
- `core/modeling/baseline_model.py` — XGBoost training wrapper
- `core/modeling/shap_explainer.py` — SHAP value computation wrapper
- Target column selection: user must specify target column at run trigger time
- Frontend: Feature Importance tab with SHAP summary plot + importance bar chart
- Update pipeline state with FeatureImportanceResult

## Assumptions
- XGBoost and SHAP Python packages are installed
- Preprocessed dataset from M4 exists at `data/processed/{run_id}.csv`
- Target column is specified by the user via the API (not auto-detected)
- Dataset has at least 2 columns (1 feature + 1 target) and at least 10 rows
- Target column is suitable for supervised learning (numeric for regression, binary/categorical for classification)

## Relevant Files (need to be created or modified)

| # | File | Action | Purpose |
|---|------|--------|---------|
| 1 | `backend/app/core/modeling/__init__.py` | Create | Package init |
| 2 | `backend/app/core/modeling/baseline_model.py` | Create | XGBoost training wrapper |
| 3 | `backend/app/core/modeling/shap_explainer.py` | Create | SHAP value computation |
| 4 | `backend/app/agents/insight_agent.py` | Create | LangGraph node for modeling |
| 5 | `backend/app/agents/graph.py` | Modify | Add insight_agent node |
| 6 | `backend/app/agents/state.py` | Modify | Update FeatureImportanceResult model |
| 7 | `backend/app/api/routes/pipeline.py` | Modify | Accept target_column in trigger; return feature importance |
| 8 | `backend/app/schemas/pipeline.py` | Modify | Add feature importance schemas |
| 9 | `frontend/src/components/insights/` | Create | Feature importance components |
| 10 | `frontend/src/charts/ShapSummaryPlot.tsx` | Create | SHAP summary plot wrapper |
| 11 | `frontend/src/charts/FeatureImportanceBar.tsx` | Create | Importance bar chart |
| 12 | `frontend/src/pages/ProfilePage.tsx` | Modify | Add insights tab |
| 13 | `backend/tests/unit/test_baseline_model.py` | Create | Tests for model wrapper |
| 14 | `backend/tests/unit/test_shap_explainer.py` | Create | Tests for SHAP wrapper |
| 15 | `backend/tests/unit/test_insight_agent.py` | Create | Tests for InsightAgent |

## File-by-File / Function-by-Function Audit

### `backend/app/core/modeling/baseline_model.py`
```python
class BaselineModel:
    """Thin wrapper around XGBoost for automatic baseline training."""
    
    def __init__(self, task: Literal["regression", "classification"] = "regression"):
        self.model = None
        self.task = task
    
    def train(self, X: pd.DataFrame, y: pd.Series) -> dict:
        """Train XGBoost with reasonable defaults. Returns training metrics."""
    
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """Generate predictions."""
    
    def get_feature_importance(self) -> dict[str, float]:
        """Return native feature_importances_ as dict."""
```
Training defaults:
- `n_estimators=100`, `max_depth=6`, `learning_rate=0.1`
- For regression: `objective="reg:squarederror"`, eval_metric="rmse"
- For classification (binary): `objective="binary:logistic"`, eval_metric="logloss"
- 80/20 train/test split for basic validation metrics
- No hyperparameter tuning for MVP (that's a v2 refinement)

### `backend/app/core/modeling/shap_explainer.py`
```python
def compute_shap_values(model: BaselineModel, X: pd.DataFrame) -> dict:
    """Compute SHAP values using TreeExplainer. Returns SHAP matrix + expected_value."""
```
Logic:
1. Create `shap.TreeExplainer(model.model)`
2. Compute SHAP values for `X` (use a sample of 100 rows if dataset is large, for performance)
3. Return: `{"shap_values": list[list[float]], "expected_value": float, "feature_names": list[str], "feature_importance": dict[str, float]}`

The `feature_importance` in the return dict is computed as `mean(|SHAP_value|)` per feature — this is the correct SHAP-based importance, which is more reliable than XGBoost's native `gain` or `weight` importance.

### `backend/app/agents/insight_agent.py`
```python
def insight_agent(state: PipelineState) -> dict:
    """Train model, compute SHAP, return feature importance."""
```
Logic:
1. Load processed CSV from `state.processed_df_path`
2. Separate features (X) and target (y) based on target_column (stored in state — add field)
3. Train BaselineModel
4. Compute SHAP values
5. Return FeatureImportanceResult

### `backend/app/agents/state.py` — Updated
```python
class FeatureImportanceResult(BaseModel):
    target_column: str
    task: Literal["regression", "classification"]
    metrics: dict[str, float]  # {"rmse": ...} or {"logloss": ...}
    feature_importance: dict[str, float]  # SHAP-based, ranked
    shap_values: list[list[float]]  # Sampled for display
    shap_expected_value: float
    feature_names: list[str]
```

### `backend/app/api/routes/pipeline.py` — Updated
- `POST /api/pipeline/run` now accepts optional `target_column` field
- If target_column is provided, InsightAgent is included in the graph
- If omitted, pipeline runs profiling + preprocessing only

## Backend Dataflow (M5)

```
User triggers run with target_column="price"
  → POST /api/pipeline/run {dataset_id, target_column: "price"}
  → ProfilerAgent → CleanerAgent → PreprocessorAgent → InsightAgent
  → InsightAgent:
      1. Load processed CSV
      2. Split X (all except target_column) / y (target_column)
      3. Train XGBoost
      4. Compute SHAP values (sampled to 100 rows for performance)
      5. Store FeatureImportanceResult in state
  → Run marked completed

User GET /api/pipeline/run/{run_id}
  → Returns profile + preprocessing plan + feature importance + SHAP values

Frontend renders:
  - Feature importance bar chart (sorted, SHAP-based)
  - SHAP summary plot (beeswarm)
  - Training metrics card (RMSE or logloss)
```

## Database Impact
- No new tables. FeatureImportanceResult stored as JSON in `run_step.result_json`.
- No new file storage (SHAP values are included in API response, not persisted to disk beyond DB).

## Neo4j Impact
None.

## Frontend Impact

### New components in `frontend/src/components/insights/`
- `TargetSelector.tsx` — dropdown for user to pick target column before triggering run
- `FeatureImportanceChart.tsx` — horizontal bar chart of SHAP-based importance
- `ShapSummaryPlot.tsx` — Plotly-based beeswarm/beeswarm-like summary plot
- `MetricsCard.tsx` — displays RMSE/logloss + R²/accuracy

### Modified components
- `ProfilePage.tsx` — add "Insights" tab with target selector at the top
- Trigger run button moves from auto-trigger to explicit trigger with target selection

### `frontend/src/charts/FeatureImportanceBar.tsx`
- Props: `importance: Record<string, number>`
- Renders sorted horizontal bar chart via Plotly
- Color bars by importance magnitude

### `frontend/src/charts/ShapSummaryPlot.tsx`
- Props: `shapValues: number[][]`, `featureNames: string[]`, `expectedValue: number`
- Renders a simplified beeswarm/beeswarm-like scatter plot
- For MVP: render a dot plot where each dot is a SHAP value for a feature, colored by feature value (low/high)
- This is visually complex; for MVP a bar chart of `mean(|SHAP|)` is acceptable fallback

## API Endpoints Involved

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/api/pipeline/run` | Trigger run (now accepts target_column) |
| GET | `/api/pipeline/run/{run_id}` | Get results (now includes feature_importance) |

## Implementation Plan

### Step 1: Add XGBoost + SHAP dependencies
**What changes:** Update `backend/pyproject.toml` with `xgboost` and `shap`
**What to verify:** `import xgboost` and `import shap` work

### Step 2: Create baseline_model.py
**What changes:** Write `backend/app/core/modeling/baseline_model.py`
**What to verify:** Unit test: train on toy dataset, verify model trains, predict works, feature_importance returns dict

### Step 3: Create shap_explainer.py
**What changes:** Write `backend/app/core/modeling/shap_explainer.py`
**What to verify:** Unit test: compute SHAP on toy dataset, verify output shape matches input

### Step 4: Create InsightAgent
**What changes:** Write `backend/app/agents/insight_agent.py`
**What to verify:** Unit test: full agent flow with sample CSV produces FeatureImportanceResult

### Step 5: Update state.py with FeatureImportanceResult
**What changes:** Add fields to PipelineState for feature_importance
**What to verify:** State serialization includes new model

### Step 6: Update graph.py to include InsightAgent (conditional)
**What changes:** Add conditional edge: if target_column provided → insight_agent; else → done
**What to verify:** Graph runs with and without target_column

### Step 7: Update pipeline API route
**What changes:** Modify POST `/api/pipeline/run` to accept `target_column` field
**What to verify:** curl POST with/without target_column both work

### Step 8: Frontend — Target selector component
**What changes:** Create `TargetSelector.tsx` — reads column names from profile, shows dropdown
**What to verify:** Dropdown shows columns, selecting one enables "Run Insights" button

### Step 9: Frontend — Feature importance bar chart
**What changes:** Create `FeatureImportanceChart.tsx` (or reuse `BarChart.tsx`)
**What to verify:** Bar chart renders with correct sorting and labels

### Step 10: Frontend — SHAP summary plot (simplified)
**What changes:** Create `ShapSummaryPlot.tsx`
**What to verify:** Plot renders from mock SHAP data

### Step 11: Frontend — Metrics card
**What changes:** Create `MetricsCard.tsx`
**What to verify:** Displays RMSE/logloss correctly

### Step 12: Frontend — Add Insights tab to ProfilePage
**What changes:** Modify `ProfilePage.tsx` to add insights tab with target selector
**What to verify:** Full flow: select target → trigger → view importance chart + metrics

### Step 13: Unit tests for model and SHAP
**What changes:** Write `test_baseline_model.py`, `test_shap_explainer.py`, `test_insight_agent.py`
**What to verify:** All tests pass

## Test Plan

### Unit Tests (8 tests minimum)

| Test File | Test Functions | Coverage |
|-----------|---------------|----------|
| `test_baseline_model.py` | `test_train_regression`, `test_train_classification`, `test_predict_shape`, `test_feature_importance_keys` | Both tasks |
| `test_shap_explainer.py` | `test_shap_output_shape`, `test_shap_importance_matches`, `test_shap_with_single_feature` | Output validation |
| `test_insight_agent.py` | `test_insight_agent_regression`, `test_insight_agent_no_target` | Flow |

### Integration Tests (1 test)

| Test File | Test Functions | Coverage |
|-----------|---------------|----------|
| `test_pipeline_endpoint.py` (modify) | `test_full_pipeline_with_insights` | Upload → process → model |

## Logging / Debugging Notes
- Log training start: "InsightAgent: training XGBoost on {X_shape} with target={target}"
- Log training metrics: "InsightAgent: training complete — rmse={val:.4f}"
- Log SHAP computation: "InsightAgent: computing SHAP on {n_samples} samples"
- Log warning if dataset is too small (<10 rows): "InsightAgent: dataset too small ({n_rows} rows), skipping modeling"
- Log warning if target_column has too few unique values for classification

## Tracker Table

| # | Step | Code | UT | IT | E2E | Docs | Done |
|---|---|---|---|---|---|---|---|
| 1 | Add XGBoost + SHAP dependencies | [x] | [x] | [x] | [ ] | [x] | [x] |
| 2 | Create baseline_model.py | [x] | [x] | [x] | [ ] | [x] | [x] |
| 3 | Create shap_explainer.py | [x] | [x] | [x] | [ ] | [x] | [x] |
| 4 | Create InsightAgent | [x] | [x] | [x] | [ ] | [x] | [x] |
| 5 | Update state.py with FeatureImportanceResult | [x] | [x] | [x] | [ ] | [x] | [x] |
| 6 | Update graph.py (conditional insight_agent node) | [x] | [x] | [x] | [ ] | [x] | [x] |
| 7 | Update pipeline API route (accept target_column) | [x] | [x] | [x] | [ ] | [x] | [x] |
| 8 | Frontend: Target selector component | [x] | [x] | [x] | [ ] | [x] | [x] |
| 9 | Frontend: Feature importance bar chart | [x] | [x] | [x] | [ ] | [x] | [x] |
| 10 | Frontend: SHAP summary plot (simplified) | [x] | [x] | [x] | [ ] | [x] | [x] |
| 11 | Frontend: Metrics card | [x] | [x] | [x] | [ ] | [x] | [x] |
| 12 | Frontend: Add Insights tab to ProfilePage | [x] | [x] | [x] | [ ] | [x] | [x] |
| 13 | Unit tests for model, SHAP, and InsightAgent | [x] | [x] | [x] | [ ] | [x] | [x] |

## Open Questions / Risks
- SHAP computation time: on datasets with 100+ features, TreeExplainer can be slow. For MVP, sample to 100 rows for SHAP computation. This is a documented limitation.
- Target column type detection: should the backend auto-detect regression vs classification? Yes — if target has <10 unique values and is categorical → classification; else → regression.
- What if the target column has nulls? PreprocessorAgent should have already handled nulls. If not, InsightAgent should drop null rows with a warning.
- What if there's only one feature? XGBoost still works; SHAP values will be a single column. This is fine.
- Large SHAP response: SHAP values for 100 rows × 50 features = 5000 floats, ~40KB JSON. Acceptable.
