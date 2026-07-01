# Task 01 — Backend Skeleton: FastAPI + SQLite + Upload + Core Profiling (M1)

## Goal
Create the complete backend skeleton for DataPilot. This includes the FastAPI application entrypoint, SQLite database via SQLAlchemy, the upload endpoint for CSV files, and the entire `core/profiling/` module (dtype inference, null detection, duplicate detection, outlier detection, correlation computation) with unit tests. No UI yet — everything is API-accessible and testable.

## Scope
- FastAPI app with config, CORS, and route registration
- SQLite database (`data/runs.db`) with SQLAlchemy models for `Dataset`, `Run`, `RunStep`
- Repository pattern for database access
- Upload endpoint (`POST /api/datasets/upload`) with file validation
- Core profiling module (`core/profiling/`) with 5 sub-modules
- Pydantic schemas for API request/response
- Unit tests for every profiling function
- `.env.example` and gitignore updates

## Assumptions
- Python 3.11+ is available
- No LangGraph or AI layer yet (M2+)
- Profiling is pure Pandas/NumPy/SciPy — no LLM calls
- SQLite is the only database; no PostgreSQL or Neo4j
- Uploaded CSVs are stored in `data/uploads/`
- Maximum file size: 200MB (configurable via `config.py`)

## Relevant Files (all need to be created)

| # | File | Purpose |
|---|------|---------|
| 1 | `backend/app/main.py` | FastAPI entrypoint, CORS, router registration |
| 2 | `backend/app/config.py` | Pydantic Settings: model name, DB path, upload limits |
| 3 | `backend/app/api/routes/datasets.py` | Upload, list, delete dataset endpoints |
| 4 | `backend/app/api/dependencies.py` | DB session dependency |
| 5 | `backend/app/schemas/dataset.py` | Dataset Pydantic request/response schemas |
| 6 | `backend/app/schemas/pipeline.py` | Pipeline Pydantic schemas (stub for later) |
| 7 | `backend/app/db/models.py` | SQLAlchemy models: Dataset, Run, RunStep |
| 8 | `backend/app/db/session.py` | SQLAlchemy engine + session factory |
| 9 | `backend/app/db/repository.py` | Repository class for Dataset/Run CRUD |
| 10 | `backend/app/core/profiling/dtype_inference.py` | Column type inference logic |
| 11 | `backend/app/core/profiling/null_detector.py` | Null percentage per column |
| 12 | `backend/app/core/profiling/duplicate_detector.py` | Full-row duplicate detection |
| 13 | `backend/app/core/profiling/outlier_detector.py` | IQR-based outlier detection |
| 14 | `backend/app/core/profiling/correlation.py` | Correlation matrix computation |
| 15 | `backend/app/core/__init__.py` | Make core a package |
| 16 | `backend/app/core/interfaces/__init__.py` | Package init |
| 17 | `backend/app/core/interfaces/encoder.py` | Abstract Encoder base class (stub) |
| 18 | `backend/app/core/interfaces/scaler.py` | Abstract Scaler base class (stub) |
| 19 | `backend/app/core/interfaces/outlier_strategy.py` | Abstract OutlierStrategy (stub) |
| 20 | `backend/app/agents/__init__.py` | Package init (stub for M2) |
| 21 | `backend/app/agents/state.py` | PipelineState Pydantic models (stub for M2) |
| 22 | `backend/app/llm/__init__.py` | Package init (stub for M6) |
| 23 | `backend/data/.gitkeep` | Ensure data/ directory exists |
| 24 | `backend/data/uploads/.gitkeep` | Ensure uploads/ subdirectory exists |
| 25 | `backend/pyproject.toml` | Python project metadata + dependencies |
| 26 | `backend/.env.example` | Environment variable template |
| 27 | `backend/tests/__init__.py` | Test package init |
| 28 | `backend/tests/unit/__init__.py` | Unit test package init |
| 29 | `backend/tests/unit/test_dtype_inference.py` | Tests for dtype_inference.py |
| 30 | `backend/tests/unit/test_null_detector.py` | Tests for null_detector.py |
| 31 | `backend/tests/unit/test_duplicate_detector.py` | Tests for duplicate_detector.py |
| 32 | `backend/tests/unit/test_outlier_detector.py` | Tests for outlier_detector.py |
| 33 | `backend/tests/unit/test_correlation.py` | Tests for correlation.py |
| 34 | `backend/tests/integration/__init__.py` | Integration test package init |
| 35 | `backend/tests/integration/test_upload_endpoint.py` | Upload endpoint integration test |
| 36 | `backend/tests/conftest.py` | Shared test fixtures (test DB, test client) |

## File-by-File / Function-by-Function Audit

### `backend/app/config.py`
- Class `Settings(BaseSettings)`
- Fields: `ollama_model_name: str = "qwen2.5-coder:7b"`, `database_url: str = "sqlite:///./data/runs.db"`, `upload_dir: str = "data/uploads"`, `max_upload_size_mb: int = 200`, `iqr_multiplier: float = 1.5`, `null_threshold_pct: float = 50.0`
- Nested `Config` class with `env_file = ".env"`

### `backend/app/db/models.py`
- Class `Dataset`: `id` (UUID, PK), `filename`, `original_filename`, `file_path`, `uploaded_at` (datetime), `row_count`, `column_count`, `file_size_bytes`, `file_hash` (SHA256)
- Class `Run`: `id` (UUID, PK), `dataset_id` (FK → Dataset), `status` (enum: pending/running/completed/failed), `created_at`, `completed_at`
- Class `RunStep`: `id` (UUID, PK), `run_id` (FK → Run), `step_name` (str), `status` (enum: pending/running/completed/failed), `started_at`, `completed_at`, `result_json` (JSON text), `error_message` (nullable)

### `backend/app/db/session.py`
- Function `get_engine()` — creates SQLAlchemy engine with `check_same_thread=False` for SQLite
- Function `get_session()` — yields a session for FastAPI dependency injection
- Function `init_db()` — creates all tables via `Base.metadata.create_all`

### `backend/app/db/repository.py`
- Class `DatasetRepository`:
  - `create_dataset(db, filename, original_filename, file_path, row_count, column_count, file_size, file_hash) → Dataset`
  - `get_dataset(db, dataset_id) → Dataset | None`
  - `list_datasets(db) → list[Dataset]`
  - `delete_dataset(db, dataset_id) → bool`
- Class `RunRepository`:
  - `create_run(db, dataset_id) → Run`
  - `get_run(db, run_id) → Run | None`
  - `update_run_status(db, run_id, status) → Run`
- Class `RunStepRepository`:
  - `create_step(db, run_id, step_name) → RunStep`
  - `update_step_status(db, step_id, status, result_json=None, error_message=None) → RunStep`

### `backend/app/core/profiling/dtype_inference.py`
- Function `infer_dtypes(df: pd.DataFrame) -> dict[str, str]` — returns dict mapping column name to dtype category: "numeric", "categorical", "datetime", "text", "boolean"
- Logic: check `pd.api.types` for numeric, boolean, datetime; if object, check unique ratio: low → categorical, high → text

### `backend/app/core/profiling/null_detector.py`
- Function `detect_nulls(df: pd.DataFrame) -> dict[str, dict]` — returns `{col_name: {"null_count": int, "null_pct": float}}` for every column

### `backend/app/core/profiling/duplicate_detector.py`
- Function `detect_duplicates(df: pd.DataFrame) -> dict` — returns `{"duplicate_count": int, "duplicate_rows": list[int]}` (row indices)

### `backend/app/core/profiling/outlier_detector.py`
- Function `detect_outliers_iqr(df: pd.DataFrame, multiplier: float = 1.5) -> dict[str, dict]` — per numeric column: `{"lower_bound": float, "upper_bound": float, "outlier_count": int, "outlier_indices": list[int]}`

### `backend/app/core/profiling/correlation.py`
- Function `compute_correlation_matrix(df: pd.DataFrame, method: str = "pearson") -> dict` — returns correlation matrix for numeric columns as nested dict (JSON-serializable)

### `backend/app/api/routes/datasets.py`
- `POST /api/datasets/upload` — accepts `UploadFile`, validates CSV extension and file size, saves to `data/uploads/`, computes row/column count and file hash, creates Dataset record in DB, triggers profiling (inline for M1, will be via LangGraph in M2), returns dataset_id + profile JSON
- `GET /api/datasets/` — list all datasets
- `GET /api/datasets/{dataset_id}` — get dataset metadata + cached profile
- `DELETE /api/datasets/{dataset_id}` — delete dataset + file

### `backend/app/api/dependencies.py`
- Function `get_db()` — yields a DB session
- Function `get_dataset_repo()` — returns DatasetRepository instance

### `backend/app/schemas/dataset.py`
- `class DatasetResponse(BaseModel)` — id, filename, uploaded_at, row_count, column_count, file_size_bytes
- `class DatasetListResponse(BaseModel)` — list of DatasetResponse
- `class UploadResponse(BaseModel)` — dataset_id, message, profile (optional)

## Backend Dataflow (M1)

```
User uploads CSV via POST /api/datasets/upload
  → FastAPI route validates file (.csv, <200MB)
  → Saves to data/uploads/{uuid}_{original_filename}.csv
  → Pandas reads CSV to get shape (row_count, column_count)
  → Computes SHA256 file hash
  → Creates Dataset record in SQLite
  → Runs inline profiling (dtype_inference, null_detector, duplicate_detector, outlier_detector, correlation)
  → Returns UploadResponse with dataset_id + profile JSON
  → Profile is stored in RunStep result_json (not cached in Dataset yet)
```

## Database Impact

### SQLite Tables Created
1. **dataset**: `id` (TEXT PK), `filename` (TEXT), `original_filename` (TEXT), `file_path` (TEXT), `uploaded_at` (TEXT ISO datetime), `row_count` (INTEGER), `column_count` (INTEGER), `file_size_bytes` (INTEGER), `file_hash` (TEXT)
2. **run**: `id` (TEXT PK), `dataset_id` (TEXT FK), `status` (TEXT), `created_at` (TEXT), `completed_at` (TEXT)
3. **run_step**: `id` (TEXT PK), `run_id` (TEXT FK), `step_name` (TEXT), `status` (TEXT), `started_at` (TEXT), `completed_at` (TEXT), `result_json` (TEXT), `error_message` (TEXT)

## Neo4j Impact
None. No Neo4j in MVP.

## Frontend Impact
None in M1. API is the deliverable.

## API Endpoints Involved

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/api/datasets/upload` | Upload CSV file |
| GET | `/api/datasets/` | List all datasets |
| GET | `/api/datasets/{dataset_id}` | Get dataset details |
| DELETE | `/api/datasets/{dataset_id}` | Delete dataset |

## Implementation Plan

### Step 1: Project scaffolding
**What changes:** Create `backend/pyproject.toml`, `backend/.env.example`, directory structure, `__init__.py` files
**What to verify:** `pip install -e .` works (or pip install -r requirements.txt), directory tree matches PRD spec

### Step 2: Configuration and database setup
**What changes:** Write `backend/app/config.py`, `backend/app/db/models.py`, `backend/app/db/session.py`
**What to verify:** SQLite file is created at `data/runs.db`, tables appear via `sqlite3 data/runs.db .schema`

### Step 3: Repository layer
**What changes:** Write `backend/app/db/repository.py` with DatasetRepository, RunRepository, RunStepRepository
**What to verify:** Unit test creates dataset, reads it back, lists, deletes

### Step 4: Core profiling — dtype_inference
**What changes:** Write `backend/app/core/profiling/dtype_inference.py`
**What to verify:** Unit test covers numeric, categorical, datetime, text, boolean columns; edge case: empty DataFrame

### Step 5: Core profiling — null_detector
**What changes:** Write `backend/app/core/profiling/null_detector.py`
**What to verify:** Unit test: 0% null, 100% null, mixed nulls; edge case: no columns

### Step 6: Core profiling — duplicate_detector
**What changes:** Write `backend/app/core/profiling/duplicate_detector.py`
**What to verify:** Unit test: no duplicates, some duplicates, all duplicates; edge case: single row

### Step 7: Core profiling — outlier_detector
**What changes:** Write `backend/app/core/profiling/outlier_detector.py`
**What to verify:** Unit test: known IQR bounds for a small numeric set; edge case: constant column (no outliers)

### Step 8: Core profiling — correlation
**What changes:** Write `backend/app/core/profiling/correlation.py`
**What to verify:** Unit test: perfect correlation = ±1, no correlation ≈ 0; edge case: single column, non-numeric columns

### Step 9: API schemas
**What changes:** Write `backend/app/schemas/dataset.py`, `backend/app/schemas/pipeline.py` (stub)
**What to verify:** Pydantic validation works for expected shapes

### Step 10: API routes — upload endpoint
**What changes:** Write `backend/app/api/dependencies.py`, `backend/app/api/routes/datasets.py`
**What to verify:** Upload CSV via curl/httpx returns 200 with dataset_id + profile; upload non-CSV returns 400; upload >200MB returns 413

### Step 11: FastAPI app entrypoint
**What changes:** Write `backend/app/main.py` — create FastAPI app, add CORS middleware, register routers
**What to verify:** `uvicorn backend.app.main:app` starts without error, health check endpoint returns 200

### Step 12: Integration tests
**What changes:** Write `backend/tests/conftest.py`, `backend/tests/integration/test_upload_endpoint.py`
**What to verify:** Full upload flow with test client and test DB passes

### Step 13: Update gitignore + .env.example
**What changes:** Update root `.gitignore` to exclude `data/`, `*.db`, `.env`; write `.env.example`
**What to verify:** `git status` shows no tracked secrets

## Test Plan

### Unit Tests (14 tests minimum)

| Test File | Test Functions | Coverage |
|-----------|---------------|----------|
| `test_dtype_inference.py` | `test_infer_dtypes_numeric`, `test_infer_dtypes_categorical`, `test_infer_dtypes_datetime`, `test_infer_dtypes_boolean`, `test_infer_dtypes_text`, `test_infer_dtypes_empty_df` | All type branches + empty edge case |
| `test_null_detector.py` | `test_no_nulls`, `test_all_nulls`, `test_partial_nulls`, `test_no_columns` | 0%, 100%, mixed, empty |
| `test_duplicate_detector.py` | `test_no_duplicates`, `test_some_duplicates`, `test_all_duplicates`, `test_single_row` | Normal + edge cases |
| `test_outlier_detector.py` | `test_known_iqr_bounds`, `test_constant_column`, `test_no_outliers` | Known values + edge |
| `test_correlation.py` | `test_perfect_positive`, `test_perfect_negative`, `test_no_correlation`, `test_single_column`, `test_non_numeric_ignored` | All branches |

### Integration Tests (3 tests minimum)

| Test File | Test Functions | Coverage |
|-----------|---------------|----------|
| `test_upload_endpoint.py` | `test_upload_valid_csv`, `test_upload_invalid_extension`, `test_upload_empty_file` | Happy path + error cases |

## Logging / Debugging Notes
- Add `loguru` or use Python's `logging` with structured format: `%(asctime)s | %(levelname)s | %(name)s | %(message)s`
- Log at INFO level: file upload start/completion, dataset creation, profiling start/completion
- Log at WARNING level: file too large, invalid extension, null columns above threshold
- Log at ERROR level: file write failures, DB connection failures
- Add `logging` configuration in `backend/app/config.py` via `setup_logging()` function called from `main.py`

## Tracker Table

| # | Step | Code | UT | IT | E2E | Docs | Done |
|---|---|---|---|---|---|---|---|
| 1 | Project scaffolding (pyproject.toml, dirs, __init__.py) | [x] | [x] | [x] | [ ] | [x] | [x] |
| 2 | Configuration and database setup (config.py, models.py, session.py) | [x] | [x] | [x] | [ ] | [x] | [x] |
| 3 | Repository layer (repository.py) | [x] | [x] | [x] | [ ] | [x] | [x] |
| 4 | Core profiling — dtype_inference.py | [x] | [x] | [x] | [ ] | [x] | [x] |
| 5 | Core profiling — null_detector.py | [x] | [x] | [x] | [ ] | [x] | [x] |
| 6 | Core profiling — duplicate_detector.py | [x] | [x] | [x] | [ ] | [x] | [x] |
| 7 | Core profiling — outlier_detector.py | [x] | [x] | [x] | [ ] | [x] | [x] |
| 8 | Core profiling — correlation.py | [x] | [x] | [x] | [ ] | [x] | [x] |
| 9 | API schemas (dataset.py, pipeline.py stub) | [x] | [x] | [x] | [ ] | [x] | [x] |
| 10 | API routes — upload/datasets (dependencies.py, routes/datasets.py) | [x] | [x] | [x] | [ ] | [x] | [x] |
| 11 | FastAPI app entrypoint (main.py) | [x] | [x] | [x] | [ ] | [x] | [x] |
| 12 | Integration tests (conftest.py, test_upload_endpoint.py) | [x] | [x] | [x] | [ ] | [x] | [x] |
| 13 | Update gitignore + .env.example | [x] | [x] | [x] | [ ] | [x] | [x] |

UT = Unit Test, IT = Integration Test, E2E = End-to-End Test

## Open Questions / Risks
- Should profiling be synchronous (blocking the upload response) or async (background task)? For M1, inline is acceptable since profiling is fast (<5s for 1M rows). Revisit if latency becomes an issue.
- How to handle non-CSV delimited files (TSV, etc.)? For MVP, accept only `.csv`. Can add format detection in v2.
- File naming collision: UUID prefix prevents overwrites. Safe.
- SHA256 hash computation on large files: use `hashlib.file_digest()` (Python 3.11+) with streaming to avoid loading entire file.
- SQLite concurrency: For single-user, `check_same_thread=False` is sufficient. No WAL mode needed for MVP.
