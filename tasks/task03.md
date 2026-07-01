# Task 03 — React Frontend: Upload + Profiling Report with Plotly Charts (M3)

## Goal
Create the React + TypeScript frontend with Vite, Tailwind CSS, and shadcn/ui. Build the upload flow, dataset list page, and profiling report view with interactive Plotly.js charts (histograms, correlation heatmap, bar charts). The frontend must call the FastAPI backend from M1/M2 and display the profile results.

## Scope
- Vite + React + TypeScript project initialization
- Tailwind CSS + shadcn/ui configuration
- Typed API client (fetch-based, matching backend schemas)
- Upload page: drag-and-drop CSV upload with progress indicator
- Dataset list page: table of uploaded datasets
- Profiling report page: tabs for Overview, Missing Values, Duplicates, Outliers, Correlations
- Plotly charts: histogram per numeric column, correlation heatmap, bar chart for null/duplicate/outlier counts
- React hooks: `useDataset`, `usePipelineRun`, `useUpload`
- Frontend tests for key components

## Assumptions
- Backend from M1+M2 is running at `http://localhost:8000`
- API endpoints return JSON matching the Pydantic schemas
- No authentication is needed (local-only tool)
- Node.js 20+ and npm/pnpm are available
- shadcn/ui components are installed via `npx shadcn@latest add`

## Relevant Files (all need to be created)

| # | File | Purpose |
|---|------|---------|
| 1 | `frontend/package.json` | NPM dependencies |
| 2 | `frontend/vite.config.ts` | Vite config with proxy to backend |
| 3 | `frontend/tsconfig.json` | TypeScript config |
| 4 | `frontend/tailwind.config.ts` | Tailwind config |
| 5 | `frontend/postcss.config.js` | PostCSS config |
| 6 | `frontend/index.html` | HTML entrypoint |
| 7 | `frontend/src/main.tsx` | React entrypoint |
| 8 | `frontend/src/App.tsx` | Root App component with routes |
| 9 | `frontend/src/types/dataset.ts` | TypeScript types matching backend schemas |
| 10 | `frontend/src/types/pipeline.ts` | Pipeline run types |
| 11 | `frontend/src/types/profile.ts` | Profile result types |
| 12 | `frontend/src/api/client.ts` | Fetch-based API client |
| 13 | `frontend/src/api/endpoints.ts` | Typed API calls (upload, list, get profile) |
| 14 | `frontend/src/hooks/useDataset.ts` | Hook for dataset operations |
| 15 | `frontend/src/hooks/usePipelineRun.ts` | Hook for triggering/polling runs |
| 16 | `frontend/src/hooks/useUpload.ts` | Hook for upload with progress |
| 17 | `frontend/src/pages/UploadPage.tsx` | Upload page |
| 18 | `frontend/src/pages/DatasetsPage.tsx` | Dataset list page |
| 19 | `frontend/src/pages/ProfilePage.tsx` | Profiling report page |
| 20 | `frontend/src/components/upload/FileDropZone.tsx` | Drag-and-drop upload area |
| 21 | `frontend/src/components/upload/UploadProgress.tsx` | Upload progress indicator |
| 22 | `frontend/src/components/profile/OverviewTab.tsx` | Dataset overview (shape, dtypes) |
| 23 | `frontend/src/components/profile/NullsTab.tsx` | Missing values table + chart |
| 24 | `frontend/src/components/profile/DuplicatesTab.tsx` | Duplicate detection results |
| 25 | `frontend/src/components/profile/OutliersTab.tsx` | Outlier detection per column |
| 26 | `frontend/src/components/profile/CorrelationTab.tsx` | Correlation heatmap |
| 27 | `frontend/src/charts/HistogramChart.tsx` | Plotly histogram wrapper |
| 28 | `frontend/src/charts/CorrelationHeatmap.tsx` | Plotly heatmap wrapper |
| 29 | `frontend/src/charts/BarChart.tsx` | Plotly bar chart wrapper |
| 30 | `frontend/src/components/ui/` | shadcn/ui components (button, card, table, tabs, etc.) |
| 31 | `frontend/src/lib/utils.ts` | cn() utility from shadcn |
| 32 | `frontend/tests/` | Test files |

## File-by-File / Function-by-Function Audit

### `frontend/src/types/dataset.ts`
```typescript
export interface DatasetResponse {
  id: string;
  filename: string;
  original_filename: string;
  uploaded_at: string;
  row_count: number;
  column_count: number;
  file_size_bytes: number;
}

export interface DatasetListResponse {
  datasets: DatasetResponse[];
}
```

### `frontend/src/types/profile.ts`
```typescript
export interface ProfileResult {
  shape: [number, number];
  dtypes: Record<string, string>;
  nulls: Record<string, { null_count: number; null_pct: number }>;
  duplicates: { duplicate_count: number; duplicate_rows: number[] };
  outliers: Record<string, { lower_bound: number; upper_bound: number; outlier_count: number; outlier_indices: number[] }>;
  correlation_matrix: Record<string, Record<string, number>> | null;
}
```

### `frontend/src/api/client.ts`
```typescript
// Base fetch wrapper with error handling
const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000/api";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) throw new ApiError(res.status, await res.text());
  return res.json();
}
```

### `frontend/src/api/endpoints.ts`
```typescript
export const uploadDataset = (file: File, onProgress?: (pct: number) => void) => { /* FormData upload */ };
export const listDatasets = () => request<DatasetListResponse>("/datasets/");
export const getDataset = (id: string) => request<DatasetResponse>(`/datasets/${id}`);
export const deleteDataset = (id: string) => request<void>(`/datasets/${id}`, { method: "DELETE" });
export const triggerRun = (datasetId: string) => request<{ run_id: string }>("/pipeline/run", { method: "POST", body: JSON.stringify({ dataset_id: datasetId }) });
export const getRunStatus = (runId: string) => request<RunStatusResponse>(`/pipeline/run/${runId}`);
```

### `frontend/src/hooks/useUpload.ts`
- `useUpload()` returns `{ upload, isUploading, progress, error, result }`
- `upload(file)` creates FormData, POSTs to `/datasets/upload`, tracks progress via `XMLHttpRequest` (since fetch doesn't support upload progress natively)

### `frontend/src/hooks/useDataset.ts`
- `useDataset(datasetId)` returns `{ dataset, profile, isLoading, error }`
- Fetches dataset metadata, then triggers run, polls until complete, returns profile

### `frontend/src/pages/UploadPage.tsx`
- Shows `FileDropZone` component
- On file drop/select, calls `useUpload().upload()`
- On success, navigates to `/datasets/{id}`
- Shows error toast on failure

### `frontend/src/pages/ProfilePage.tsx`
- Reads `datasetId` from URL params
- Uses `useDataset(datasetId)` hook
- Renders tabs: Overview, Missing Values, Duplicates, Outliers, Correlations
- Each tab renders the relevant profile data in tables + Plotly charts

### `frontend/src/charts/HistogramChart.tsx`
- Props: `columnName: string`, `values: number[]`
- Renders Plotly histogram with 20 bins
- Config: responsive, light theme

### `frontend/src/charts/CorrelationHeatmap.tsx`
- Props: `matrix: Record<string, Record<string, number>>`
- Renders Plotly heatmap with Viridis colorscale
- Annotations showing correlation values

## Backend Dataflow

```
User opens http://localhost:5173
  → React renders UploadPage with FileDropZone

User drops CSV file
  → useUpload hook POSTs FormData to /api/datasets/upload (with XHR progress)
  → Backend returns dataset_id
  → Navigate to /datasets/{dataset_id}

ProfilePage mounts
  → useDataset hook:
    1. GET /api/datasets/{dataset_id} → dataset metadata
    2. POST /api/pipeline/run {dataset_id} → run_id
    3. Poll GET /api/pipeline/run/{run_id} every 2s until status=completed
    4. Extract profile from run steps
  → Render profile tabs with Plotly charts
```

## Database Impact
None. Frontend consumes API only.

## Neo4j Impact
None.

## Frontend Impact
Full frontend application. This is the primary deliverable for M3.

## API Endpoints Involved

| Method | Path | Used By |
|--------|------|---------|
| POST | `/api/datasets/upload` | UploadPage via useUpload |
| GET | `/api/datasets/` | DatasetsPage |
| GET | `/api/datasets/{dataset_id}` | ProfilePage |
| DELETE | `/api/datasets/{dataset_id}` | DatasetsPage (delete action) |
| POST | `/api/pipeline/run` | ProfilePage (trigger profiling) |
| GET | `/api/pipeline/run/{run_id}` | ProfilePage (poll for results) |

## Implementation Plan

### Step 1: Initialize frontend project
**What changes:** Run `npm create vite@latest frontend -- --template react-ts`, install tailwind + shadcn/ui + plotly.js-dist-min
**What to verify:** `npm run dev` starts, shows default Vite page

### Step 2: Configure Tailwind + shadcn/ui
**What changes:** Run `npx tailwindcss init -p`, configure content paths, install shadcn/ui base components (button, card, table, tabs, badge, toast, progress)
**What to verify:** shadcn/ui components render correctly

### Step 3: Add Plotly dependency
**What changes:** Install `plotly.js-dist-min` and `react-plotly.js` (or use Plotly directly)
**What to verify:** Plotly renders a test chart

### Step 4: Create TypeScript types
**What changes:** Write `frontend/src/types/dataset.ts`, `profile.ts`, `pipeline.ts`
**What to verify:** Types compile without errors, match backend Pydantic schemas

### Step 5: Create API client + endpoints
**What changes:** Write `frontend/src/api/client.ts`, `frontend/src/api/endpoints.ts`
**What to verify:** Unit test with mocked fetch returns expected data shapes

### Step 6: Create hooks
**What changes:** Write `useDataset.ts`, `usePipelineRun.ts`, `useUpload.ts`
**What to verify:** Hook unit tests with mocked API calls pass

### Step 7: Build Upload page
**What changes:** Write `UploadPage.tsx`, `FileDropZone.tsx`, `UploadProgress.tsx`
**What to verify:** Manual test: drop CSV, see progress, navigate to profile page

### Step 8: Build Dataset list page
**What changes:** Write `DatasetsPage.tsx` with table of datasets + delete action
**What to verify:** List shows uploaded datasets, delete works

### Step 9: Build Profile page — Overview tab
**What changes:** Write `ProfilePage.tsx`, `OverviewTab.tsx` showing shape, dtypes table, memory usage
**What to verify:** Overview renders correctly with mock profile data

### Step 10: Build Profile page — Nulls tab
**What changes:** Write `NullsTab.tsx` with null % table + bar chart
**What to verify:** Nulls render correctly, bar chart shows

### Step 11: Build Profile page — Duplicates tab
**What changes:** Write `DuplicatesTab.tsx` showing duplicate count + row indices
**What to verify:** Duplicate info renders

### Step 12: Build Profile page — Outliers tab
**What changes:** Write `OutliersTab.tsx` per-column outlier table + box plot hint
**What to verify:** Outlier data displays correctly

### Step 13: Build Profile page — Correlations tab
**What changes:** Write `CorrelationTab.tsx` with correlation heatmap via `CorrelationHeatmap.tsx`
**What to verify:** Heatmap renders with correct colors and annotations

### Step 14: Build histogram chart component
**What changes:** Write `HistogramChart.tsx` for per-numeric-column histogram
**What to verify:** Histogram renders with correct binning

### Step 15: Routing, App shell, navigation
**What changes:** Update `App.tsx` with React Router (/) → UploadPage, (/datasets) → DatasetsPage, (/datasets/:id) → ProfilePage
**What to verify:** Navigation between pages works

### Step 16: Configure Vite proxy to backend
**What changes:** Update `vite.config.ts` with proxy `/api` → `http://localhost:8000`
**What to verify:** Frontend dev server proxies API calls correctly

### Step 17: Frontend component tests
**What changes:** Write tests for FileDropZone, UploadProgress, OverviewTab, NullsTab (using vitest + @testing-library/react)
**What to verify:** Tests pass

## Test Plan

### Unit Tests (8 tests minimum)

| Test File | Test Functions | Coverage |
|-----------|---------------|----------|
| `api/endpoints.test.ts` | Mocked fetch tests for uploadDataset, listDatasets, triggerRun | API calls succeed/fail |
| `hooks/useUpload.test.ts` | Test upload lifecycle (pending→ uploading→ success/error) | Hook state transitions |
| `hooks/useDataset.test.ts` | Test dataset fetch + run trigger + poll flow | Hook state transitions |
| `components/upload/FileDropZone.test.tsx` | Test file select, drag events | User interaction |
| `components/upload/UploadProgress.test.tsx` | Test progress bar rendering at 0%, 50%, 100% | Visual rendering |
| `components/profile/OverviewTab.test.tsx` | Test render with mock profile data | Data display |
| `components/profile/NullsTab.test.tsx` | Test null table + chart rendering | Data display |
| `charts/CorrelationHeatmap.test.tsx` | Test heatmap renders with mock matrix | Chart rendering |

### Integration Tests (manual for now — 1 test)

| Test | Coverage |
|------|----------|
| Upload CSV → see profile report end-to-end | Manual test with backend running |

## Logging / Debugging Notes
- Add `console.debug` in API client for every request URL + method
- Add React Query DevTools (if using React Query) or simple state logging in hooks
- Add error boundaries at page level to catch rendering errors
- Log upload progress events in useUpload
- Log poll attempts + responses in usePipelineRun

## Tracker Table

| # | Step | Code | UT | IT | E2E | Docs | Done |
|---|---|---|---|---|---|---|---|
| 1 | Initialize frontend project (Vite + React + TS) | [x] | [x] | [x] | [ ] | [x] | [x] |
| 2 | Configure Tailwind + shadcn/ui | [x] | [x] | [x] | [ ] | [x] | [x] |
| 3 | Add Plotly dependency | [x] | [x] | [x] | [ ] | [x] | [x] |
| 4 | Create TypeScript types (dataset, profile, pipeline) | [x] | [x] | [x] | [ ] | [x] | [x] |
| 5 | Create API client + endpoints | [x] | [x] | [x] | [ ] | [x] | [x] |
| 6 | Create hooks (useUpload, useDataset, usePipelineRun) | [x] | [x] | [x] | [ ] | [x] | [x] |
| 7 | Build Upload page (FileDropZone, UploadProgress) | [x] | [x] | [x] | [ ] | [x] | [x] |
| 8 | Build Dataset list page | [x] | [x] | [x] | [ ] | [x] | [x] |
| 9 | Build Profile page — Overview tab | [x] | [x] | [x] | [ ] | [x] | [x] |
| 10 | Build Profile page — Nulls tab | [x] | [x] | [x] | [ ] | [x] | [x] |
| 11 | Build Profile page — Duplicates tab | [x] | [x] | [x] | [ ] | [x] | [x] |
| 12 | Build Profile page — Outliers tab | [x] | [x] | [x] | [ ] | [x] | [x] |
| 13 | Build Profile page — Correlations tab + heatmap | [x] | [x] | [x] | [ ] | [x] | [x] |
| 14 | Build Histogram chart component | [x] | [x] | [x] | [ ] | [x] | [x] |
| 15 | Routing + App shell + navigation | [x] | [x] | [x] | [ ] | [x] | [x] |
| 16 | Configure Vite proxy to backend | [x] | [x] | [x] | [ ] | [x] | [x] |
| 17 | Frontend component tests | [x] | [x] | [x] | [ ] | [x] | [x] |

## Open Questions / Risks
- Plotly bundle size: `plotly.js-dist-min` is ~3MB. For a portfolio project this is acceptable. If bundle size becomes a concern, use `plotly.js-dist` with tree-shaking or lazy load charts.
- Drag-and-drop CSV upload may not work on mobile. Not a concern for MVP (desktop-only data science tool).
- Polling interval: 2 seconds is reasonable for a local tool. Could switch to WebSocket for real-time updates in v2.
- Error handling: what if the backend is not running? Show a clear "Cannot connect to backend" state with a retry button.
- CORS: Vite proxy handles this in dev; for production build, FastAPI CORS middleware must allow the frontend origin.
