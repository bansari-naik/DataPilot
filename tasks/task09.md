# Task 09 — Expanded Visualizations + Exportable Analysis Report (M9)

## Goal
Add new frontend visualization components for deeper dataset insight, and implement an exportable analysis report in Markdown (with equivalent HTML rendering). The report aggregates all pipeline results — health score, leakage warnings, preprocessing decisions with reasoning, feature importance, and the LLM explanation — into a single downloadable document. No new backend data computation is needed; all data already exists in the API response.

**PRD sections satisfied:** §3 (Goals — "auto-generated visualizations for the dataset's shape" and "download the cleaned CSV" extended with report export), §8 (#10 Auto visualization extended with 5 new chart types, #11 Download cleaned CSV extended with report download), §6.2 (Visualization is a frontend-only concern — not a LangGraph node).

## Scope
- New frontend charts: missing value matrix, target distribution, class imbalance (categorical targets only), per-column boxplots, data quality issues per column bar chart
- Report generation: Markdown (`.md`) and HTML rendering per run, aggregated from existing API data
- New endpoint: `GET /api/export/report/{run_id}` returning the rendered report
- Frontend: "Export Report" button alongside the existing CSV download button
- All charts derive from data already present in the API response — no new backend computation needed

## Assumptions
- All required data is already present in the `RunStep.result_json` for profiler, cleaner, preprocessor, insight, and explainer steps
- No new third-party dependencies — Markdown generation is string concatenation (Python `io.StringIO`), HTML is Markdown converted via a simple regex transform or the existing `mistune`/`markdown` library if already present (check `pyproject.toml`); if not, use pure string concatenation for a minimal HTML template
- Plotly.js is already available for the new chart components
- The existing `GET /api/export/cleaned-csv/{run_id}` pattern is reused for the report endpoint
- No PDF generation — Markdown/HTML only; users can print-to-PDF from the browser

## New Chart Specifications

### 1. Missing Value Matrix
- **Component:** `MissingValueMatrix.tsx` in `frontend/src/charts/`
- **Data source:** `profile.nulls` (existing)
- **Rendering:** Plotly heatmap where rows = columns, columns = row samples (or transposed: columns as x, rows as y with binary null indicator). Each cell is colored: blue = present, white = null.
- **Purpose:** Quickly visualize the pattern of missing values across the dataset.

### 2. Target Distribution
- **Component:** `TargetDistributionChart.tsx` in `frontend/src/charts/`
- **Data source:** Requires the raw CSV path from run metadata. The backend does NOT currently return per-column value distributions. This chart requires a **lightweight backend helper** — add `GET /api/datasets/{dataset_id}/column/{column_name}/distribution` returning value counts (top 50 values for categorical, 20-bin histogram for numeric). This is a new endpoint but uses existing pandas capabilities, no new dependency.
- **Rendering:** Histogram (numeric target) or bar chart (categorical target).
- **Purpose:** Understand target variable distribution before modeling.

### 3. Class Imbalance Chart (Categorical Targets Only)
- **Component:** `ClassImbalanceChart.tsx` in `frontend/src/charts/`
- **Data source:** Same distribution endpoint as above (only for categorical targets).
- **Rendering:** Pie chart + bar chart showing class frequencies with percentage labels. Highlights minority classes.
- **Purpose:** Visualize class balance for classification tasks.

### 4. Per-Column Boxplots (Numeric Columns)
- **Component:** `BoxplotChart.tsx` in `frontend/src/charts/`
- **Data source:** Requires a new lightweight backend helper: `GET /api/datasets/{dataset_id}/column/{column_name}/stats` returning min, Q1, median, Q3, max, outliers (already computed in profiling). Or use the existing profile outliers data to draw simplified boxplots.
- **Rendering:** Plotly box plot per numeric column. For datasets with many columns, show in a scrollable grid.
- **Purpose:** Visualize distribution and outliers per numeric column.

### 5. Data Quality Issues Per Column
- **Component:** `DataQualityBarChart.tsx` in `frontend/src/charts/`
- **Data source:** `profile.nulls`, `profile.outliers`, `leakage_warnings`, `cleaning_plan.outlier_actions` (all existing)
- **Rendering:** Grouped bar chart where each column gets bars for: null %, outlier %, and whether it has a leakage warning (binary). Color-coded by severity.
- **Purpose:** One-glance view of which columns have the most quality issues.

> **Note on new endpoints:** The distribution and stats endpoints are NOT part of the LangGraph pipeline. They are thin helper endpoints that read the raw CSV file and compute lightweight statistics on the fly. This is explicitly allowed per constraint #1 — they are pure functions in `core/` called from the API layer, not new agents.

## Report Specification

### Report Format
- Generated server-side in Python
- Primary format: **Markdown** (`.md`)
- Also rendered as **HTML** (simple template with inline CSS for printing)
- Report is returned as a downloadable file via `GET /api/export/report/{run_id}`

### Report Sections (in order)

1. **Header:** Dataset name, upload date, row/column count, file size
2. **Health Score:** Overall score (0–100) with color indicator, sub-scores table
3. **Leakage Warnings:** List of warnings with type and severity (if any)
4. **Missing Values:** Table of columns with null % and count
5. **Duplicate & Outlier Summary:** Duplicate count, outlier count per column
6. **Correlation:** Strongest positive/negative correlations (top 5 each)
7. **Preprocessing Decisions:** Per column — chosen encoder/scaler, reasoning from cleaning_plan, confidence score
8. **Feature Importance:** If target column was provided — ranked list of top features with SHAP-based importance values
9. **LLM Explanation:** Dataset summary, per-column explanations, overall recommendation (if LLM was available)
10. **Footer:** Generated date, DataPilot version

### Backend Report Generator

**New file:** `backend/app/core/report_generator.py`

```python
def generate_markdown_report(
    dataset_name: str,
    dataset_metadata: dict,
    profile: dict,
    health_score: dict | None,
    leakage_warnings: list[dict] | None,
    cleaning_plan: dict | None,
    preprocessing_plan: dict | None,
    feature_importance: dict | None,
    explanation: dict | None,
) -> str:
    """Generate a Markdown report string from all pipeline results.
    
    Each section is a Markdown heading + table/list.
    No external dependencies — pure string formatting.
    """
    ...

def generate_html_report(markdown_content: str) -> str:
    """Wrap Markdown content in a minimal HTML template with inline CSS.
    
    Simple conversion: headings, tables, bold/italic, code blocks, lists.
    No external Markdown parser — uses simple regex for basic conversion,
    or uses Python's built-in `html` module for escaping.
    Returns a complete HTML document string.
    """
    ...
```

**Alternative:** If a Markdown-to-HTML library is desired, check whether `mistune` or `markdown` is already in `pyproject.toml` (they are not in the MVP deps). The constraint says "prefer zero new dependencies." Use simple string-based conversion with regex for the basic Markdown subset needed (headings, tables, lists, bold, code blocks).

### API Endpoint

**File:** `backend/app/api/routes/export.py` (modified)

```python
@router.get("/report/{run_id}")
def download_report(
    run_id: str,
    run_repo: RunRepository = Depends(get_run_repo),
    step_repo: RunStepRepository = Depends(get_run_step_repo),
    dataset_repo: DatasetRepository = Depends(get_dataset_repo),
    format: str = "md",  # "md" or "html"
):
    """Download an analysis report for a completed pipeline run.
    
    Accepts ?format=md (default) or ?format=html query parameter.
    Returns the report as a downloadable file.
    """
    ...
```

### Frontend — Export Report Button

Modify the existing disabled "Report" button in `ProfilePage.tsx` (line 246):
```tsx
<a
  href={`${API_BASE}/export/report/${runId}?format=md`}
  download
  className="..."
>
  <FileText size={14} />
  Report
</a>
```

Add a dropdown or toggle for format (Markdown / HTML). The button downloads the report directly.

**Alternative:** Add both buttons or a dropdown menu next to the CSV download in the Preprocessing tab.

## Backend Dataflow (M9)

```
User clicks "Export Report"
  → GET /api/export/report/{run_id}?format=html
  → export.py:
      1. Look up run + associated dataset
      2. Fetch all RunStep results (profile, cleaning, preprocessing, insight, explainer)
      3. Pass to report_generator.py
      4. Return generated content as downloadable file
  → Browser downloads the report
```

## Database Impact
- No new tables or schema changes. The report is generated on-the-fly from existing `RunStep.result_json` data.
- No new file storage — reports are not cached on disk (regeneration is fast).

## Neo4j Impact
None.

## Frontend Impact

### New chart components (5 files)
- `charts/MissingValueMatrix.tsx` — Heatmap of null presence
- `charts/TargetDistributionChart.tsx` — Histogram or bar chart of target values
- `charts/ClassImbalanceChart.tsx` — Pie/bar chart for categorical target balance
- `charts/BoxplotChart.tsx` — Per-column box plots
- `charts/DataQualityBarChart.tsx` — Grouped bar chart of quality metrics per column

### New page/section components
- `components/report/ReportsTab.tsx` — Tab content aggregating all new charts (optional; charts could instead be added to existing tabs)

### Modified components
- `ProfilePage.tsx` — Add new charts to appropriate tabs (Missing Value Matrix to Nulls tab, Boxplots to Outliers tab, Target Distribution and Class Imbalance to Insights tab, Data Quality Bar to Overview tab); replace disabled "Report" button with functional download link
- `pages/ProfilePage.tsx` — Add `?format=md` and `?format=html` links for report download
- `types/pipeline.ts` — No new types needed (all data shapes already exist)

### Modified backend files
- `api/routes/export.py` — Add `GET /api/export/report/{run_id}` endpoint
- `api/routes/datasets.py` — Add `GET /api/datasets/{id}/column/{name}/distribution` and `GET /api/datasets/{id}/column/{name}/stats` endpoints (lightweight helpers)
- `core/report_generator.py` — New file for Markdown/HTML report generation

## API Endpoints Involved

| Method | Path | Purpose | Change |
|--------|------|--------|--------|
| GET | `/api/export/report/{run_id}` | Download analysis report (NEW) | New endpoint |
| GET | `/api/datasets/{id}/column/{name}/distribution` | Get value distribution for a column (NEW) | New endpoint |
| GET | `/api/datasets/{id}/column/{name}/stats` | Get summary stats for a column (NEW) | New endpoint |

## Implementation Plan

### Step 1: Create column distribution and stats endpoints
**What changes:** Add `GET /api/datasets/{id}/column/{name}/distribution` and `GET /api/datasets/{id}/column/{name}/stats` in `datasets.py`
**What to verify:** Distribution returns correct value counts (top 50); stats returns min, Q1, median, Q3, max, null count; returns 404 for nonexistent dataset/column

### Step 2: Build MissingValueMatrix chart
**What changes:** Create `MissingValueMatrix.tsx` using Plotly heatmap
**What to verify:** Renders correctly with null data; handles all-present and all-null datasets

### Step 3: Build TargetDistribution chart
**What changes:** Create `TargetDistributionChart.tsx` using Plotly histogram/bar
**What to verify:** Renders numeric distributions as histogram; categorical as bar chart

### Step 4: Build ClassImbalance chart
**What changes:** Create `ClassImbalanceChart.tsx` using Plotly pie + bar
**What to verify:** Shows class percentages; renders only for categorical targets; handles many classes

### Step 5: Build BoxplotChart
**What changes:** Create `BoxplotChart.tsx` using Plotly box traces
**What to verify:** Shows correct quartiles; renders multiple columns in scrollable grid

### Step 6: Build DataQualityBarChart
**What changes:** Create `DataQualityBarChart.tsx` using Plotly grouped bars
**What to verify:** Shows null%, outlier%, leakage flags per column; color-coded by severity

### Step 7: Wire new charts into ProfilePage tabs
**What changes:** Add MissingValueMatrix to Nulls tab, Boxplots to Outliers tab, TargetDistribution + ClassImbalance to Insights tab, DataQualityBarChart to Overview tab
**What to verify:** Charts render and update with live profile data

### Step 8: Create report generator (Markdown)
**What changes:** Write `backend/app/core/report_generator.py` with `generate_markdown_report()`
**What to verify:** Report includes all 10 sections; handles missing data gracefully (e.g., no target_column → skip feature importance section); valid Markdown output

### Step 9: Create report generator (HTML)
**What changes:** Add `generate_html_report()` to `report_generator.py`
**What to verify:** HTML renders correctly in browser; inline CSS produces readable print layout; handles same edge cases as Markdown

### Step 10: Add report download endpoint
**What changes:** Add `GET /api/export/report/{run_id}?format=md|html` to `export.py`
**What to verify:** Returns correct Content-Type (text/markdown or text/html); downloads with proper filename; returns 404 for nonexistent run

### Step 11: Wire "Export Report" button in frontend
**What changes:** Replace disabled "Report" button with download link (or dropdown) in `ProfilePage.tsx`
**What to verify:** Clicking downloads the report in selected format

### Step 12: Integration tests for new endpoints
**What changes:** Add tests in `test_export_endpoint.py` for report download; add tests in `test_upload_endpoint.py` for column distribution/stats
**What to verify:** Report endpoint returns valid content for completed runs; returns 404/400 for nonexistent/incomplete runs; distribution endpoint returns correct data shape

## Test Plan

### Unit Tests (4 tests minimum)

| Test File | Test Functions | Coverage |
|-----------|---------------|----------|
| `test_report_generator.py` | `test_generate_markdown_full_report`, `test_generate_markdown_no_target`, `test_generate_markdown_no_llm`, `test_generate_html_renders_valid_dom` | All report content branches |

### Integration Tests (4 tests)

| Test File | Test Functions | Coverage |
|-----------|---------------|----------|
| `test_export_endpoint.py` (extend) | `test_download_report_markdown`, `test_download_report_html`, `test_download_report_nonexistent_run`, `test_download_report_incomplete_run` | Happy path + error |
| `test_upload_endpoint.py` (extend) | `test_column_distribution`, `test_column_stats`, `test_column_nonexistent` | New helper endpoints |

## Logging / Debugging Notes
- Log report generation: "ReportGenerator: generating report for run {run_id} ({n} sections)"
- Log report download: "Export: report downloaded for run {run_id} format={fmt}"
- Log column distribution request: "API: column distribution for {dataset_id}/{column} ({n} distinct values)"
- If report generation is slow (>1s), log a warning

## Tracker Table

| # | Step | Code | UT | IT | E2E | Docs | Done |
|---|---|---|---|---|---|---|---|
| 1 | Create column distribution + stats helper endpoints | [ ] | [ ] | [ ] | [ ] | [ ] | [ ] |
| 2 | Build MissingValueMatrix chart | [ ] | [ ] | [ ] | [ ] | [ ] | [ ] |
| 3 | Build TargetDistributionChart | [ ] | [ ] | [ ] | [ ] | [ ] | [ ] |
| 4 | Build ClassImbalanceChart | [ ] | [ ] | [ ] | [ ] | [ ] | [ ] |
| 5 | Build BoxplotChart | [ ] | [ ] | [ ] | [ ] | [ ] | [ ] |
| 6 | Build DataQualityBarChart | [ ] | [ ] | [ ] | [ ] | [ ] | [ ] |
| 7 | Wire new charts into ProfilePage tabs | [ ] | [ ] | [ ] | [ ] | [ ] | [ ] |
| 8 | Create report_generator.py (Markdown) | [ ] | [ ] | [ ] | [ ] | [ ] | [ ] |
| 9 | Add HTML rendering to report generator | [ ] | [ ] | [ ] | [ ] | [ ] | [ ] |
| 10 | Add GET /api/export/report/{run_id} endpoint | [ ] | [ ] | [ ] | [ ] | [ ] | [ ] |
| 11 | Wire "Export Report" button in frontend | [ ] | [ ] | [ ] | [ ] | [ ] | [ ] |
| 12 | Integration tests for report + column endpoints | [ ] | [ ] | [ ] | [ ] | [ ] | [ ] |

## Open Questions / Risks
- **Column distribution performance:** For datasets with >1M rows, computing value counts on every column could be slow. The endpoint reads the raw CSV each time. Mitigation: accept a `max_values` parameter (default 50), limit to numeric columns only for histograms. If latency becomes an issue, cache distribution results in the RunStep result_json during profiling (v2).
- **Report download button:** The existing "Report" button is in the ProfilePage header alongside "CSV" (both disabled). The user's instruction says to add the "Export Report" button alongside the existing CSV download. The CSV download is in the Preprocessing tab. The Report button should either: (a) replace the disabled header button, or (b) appear in the Preprocessing tab alongside the CSV button. Recommend option (a) — replace the disabled header button since the header is the most discoverable location.
- **No PDF generation:** Users who want PDF can use the browser's "Print to PDF" from the HTML report. The HTML template includes `@media print` CSS for clean printing. This is an explicit design choice per the hard constraints.
- **HistogramChart.tsx is currently unused:** This existing component can be reused for target distribution (numeric). The new TargetDistributionChart.tsx should either import or extend the existing `HistogramChart`.
- **No new data computation needed for charts 1, 5:** Missing Value Matrix and Data Quality Bar chart derive entirely from existing profile data. Charts 2, 3, 4 need new helper endpoints for value distributions — this is acceptable per constraint #1 (pure functions in API layer, not new agents).
