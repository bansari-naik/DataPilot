"""API routes for dataset upload, list, detail, and deletion."""

import hashlib
import json
import logging
import os
import uuid

import numpy as np
import pandas as pd
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from app.config import settings
from app.core.profiling.correlation import compute_correlation_matrix
from app.core.profiling.dtype_inference import infer_dtypes
from app.core.profiling.duplicate_detector import detect_duplicates
from app.core.profiling.leakage_detector import (
    detect_id_like_columns,
    detect_near_constant_columns,
    detect_near_duplicate_column_pairs,
)
from app.core.profiling.null_detector import detect_nulls
from app.core.profiling.outlier_detector import detect_outliers_iqr
from app.core.scoring.health_score import compute_health_score
from app.db.repository import DatasetRepository, RunRepository, RunStepRepository
from app.api.dependencies import get_dataset_repo, get_run_repo, get_run_step_repo
from app.schemas.dataset import (
    ColumnDistributionResponse,
    ColumnStatsResponse,
    DatasetDeleteResponse,
    DatasetListResponse,
    DatasetResponse,
    NullMatrixResponse,
    UploadResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/datasets", tags=["datasets"])

# ──────────────────────────────────────────────
#  Allowed file extensions
# ──────────────────────────────────────────────
_ALLOWED_EXTENSIONS = {".csv"}


def _validate_file_extension(filename: str) -> None:
    _, ext = os.path.splitext(filename)
    if ext.lower() not in _ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file extension '{ext}'. Allowed: {', '.join(sorted(_ALLOWED_EXTENSIONS))}",
        )


def _validate_file_size(file_size: int) -> None:
    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    if file_size > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"File size exceeds maximum of {settings.max_upload_size_mb} MB",
        )


def _compute_file_hash(file_path: str) -> str:
    """Compute SHA-256 hash of a file (streaming, memory-efficient)."""
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _run_profiling(file_path: str) -> dict:
    """Run all profiling functions on a CSV file and return combined result."""
    df = pd.read_csv(file_path)
    n_rows, n_cols = len(df), len(df.columns)
    logger.info(
        "Profiling started: %s (%d rows x %d cols)",
        os.path.basename(file_path),
        n_rows,
        n_cols,
    )

    dtypes = infer_dtypes(df)
    nulls = detect_nulls(df)
    duplicates = detect_duplicates(df)
    outliers = detect_outliers_iqr(df, multiplier=settings.iqr_multiplier)
    correlation = compute_correlation_matrix(df)

    # ── Leakage detection (target-independent only) ────────────────
    leakage_warnings: list[dict] = []
    leakage_warnings.extend(detect_id_like_columns(df))
    leakage_warnings.extend(detect_near_constant_columns(df))
    leakage_warnings.extend(detect_near_duplicate_column_pairs(df))

    # ── Health scoring ─────────────────────────────────────────────
    health = compute_health_score(
        row_count=n_rows,
        column_count=n_cols,
        nulls=nulls,
        duplicates=duplicates,
        outliers=outliers,
        leakage_warnings=leakage_warnings,
    )

    profile = {
        "shape": [n_rows, n_cols],
        "dtypes": dtypes,
        "nulls": nulls,
        "duplicates": duplicates,
        "outliers": outliers,
        "correlation_matrix": correlation,
        "leakage_warnings": leakage_warnings,
        "health_score": health,
    }

    logger.info(
        "Profiling completed for %s — health=%.1f, leakage_warnings=%d",
        os.path.basename(file_path),
        health["overall"],
        len(leakage_warnings),
    )
    return profile


@router.post(
    "/upload", response_model=UploadResponse, status_code=status.HTTP_201_CREATED
)
async def upload_dataset(
    file: UploadFile = File(...),
    dataset_repo: DatasetRepository = Depends(get_dataset_repo),
    run_repo: RunRepository = Depends(get_run_repo),
    step_repo: RunStepRepository = Depends(get_run_step_repo),
):
    """Upload a CSV file, profile it, and return results."""
    # ── Validate ──
    _validate_file_extension(file.filename or "unknown.csv")
    _validate_file_size(file.size or 0)

    # ── Save file ──
    upload_dir = settings.upload_dir
    os.makedirs(upload_dir, exist_ok=True)

    unique_name = f"{uuid.uuid4().hex}_{file.filename}"
    file_path = os.path.normpath(os.path.join(upload_dir, unique_name))

    try:
        content = await file.read()
        with open(file_path, "wb") as f:
            f.write(content)
    except Exception as e:
        logger.error("Failed to write uploaded file: %s", e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to save uploaded file.",
        )

    file_size = len(content)
    file_hash = hashlib.sha256(content).hexdigest()

    # ── Profile (read CSV) ──
    try:
        profile = _run_profiling(file_path)
        row_count, col_count = profile["shape"]
    except Exception as e:
        logger.error("Profiling failed for %s: %s", file_path, e)
        # Clean up the saved file
        try:
            os.remove(file_path)
        except OSError:
            pass
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Failed to process CSV: {e}",
        )

    # ── Persist metadata ──
    ds = dataset_repo.create_dataset(
        filename=unique_name,
        original_filename=file.filename or "unknown.csv",
        file_path=file_path,
        row_count=row_count,
        column_count=col_count,
        file_size_bytes=file_size,
        file_hash=file_hash,
    )

    # ── Create a run with the profiling step ──
    run = run_repo.create_run(dataset_id=ds.id)
    run_repo.update_run_status(run.id, "running")
    step = step_repo.create_step(run_id=run.id, step_name="profiler")
    step_repo.update_step_status(
        step.id,
        "completed",
        result_json=json.dumps(profile),
    )
    run_repo.update_run_status(run.id, "completed")

    logger.info(
        "Upload + profiling complete: dataset=%s rows=%d cols=%d",
        ds.id,
        row_count,
        col_count,
    )

    return UploadResponse(
        dataset_id=ds.id,
        message="Dataset uploaded and profiled successfully.",
        profile=profile,
    )


@router.get("/", response_model=DatasetListResponse)
def list_datasets(
    dataset_repo: DatasetRepository = Depends(get_dataset_repo),
):
    """List all uploaded datasets."""
    datasets = dataset_repo.list_datasets()
    return DatasetListResponse(
        datasets=[DatasetResponse.model_validate(ds) for ds in datasets],
    )


@router.get("/{dataset_id}", response_model=DatasetResponse)
def get_dataset(
    dataset_id: str,
    dataset_repo: DatasetRepository = Depends(get_dataset_repo),
):
    """Get metadata for a single dataset."""
    ds = dataset_repo.get_dataset(dataset_id)
    if ds is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset '{dataset_id}' not found.",
        )
    return DatasetResponse.model_validate(ds)


@router.delete("/{dataset_id}", response_model=DatasetDeleteResponse)
def delete_dataset(
    dataset_id: str,
    dataset_repo: DatasetRepository = Depends(get_dataset_repo),
):
    """Delete a dataset and its uploaded file."""
    ds = dataset_repo.get_dataset(dataset_id)
    if ds is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset '{dataset_id}' not found.",
        )

    # Remove file from disk
    try:
        if os.path.exists(ds.file_path):
            os.remove(ds.file_path)
            logger.info("Deleted file: %s", ds.file_path)
    except OSError as e:
        logger.warning("Failed to delete file %s: %s", ds.file_path, e)

    dataset_repo.delete_dataset(dataset_id)
    return DatasetDeleteResponse(
        success=True,
        message=f"Dataset '{dataset_id}' deleted.",
    )


# ──────────────────────────────────────────────
#  Column distribution + stats helpers
# ──────────────────────────────────────────────


@router.get("/{dataset_id}/column/{column_name}/distribution")
def get_column_distribution(
    dataset_id: str,
    column_name: str,
    dataset_repo: DatasetRepository = Depends(get_dataset_repo),
    max_values: int = 50,
):
    """Get value distribution for a column.

    For numeric columns returns a 20-bin histogram.
    For categorical columns returns top-N value counts.
    """
    ds = dataset_repo.get_dataset(dataset_id)
    if ds is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset '{dataset_id}' not found.",
        )

    try:
        df = pd.read_csv(ds.file_path)
    except Exception as e:
        logger.error("Failed to read CSV for dataset %s: %s", dataset_id, e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to read dataset file.",
        )

    if column_name not in df.columns:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Column '{column_name}' not found in dataset '{dataset_id}'.",
        )

    total_count = len(df)
    is_numeric = pd.api.types.is_numeric_dtype(df[column_name])

    logger.info(
        "API: column distribution for %s/%s (%d distinct values)",
        dataset_id,
        column_name,
        df[column_name].nunique(),
    )

    if is_numeric:
        # Drop nulls for histogram computation
        valid = df[column_name].dropna()
        if len(valid) == 0:
            return ColumnDistributionResponse(
                column=column_name,
                dtype="numeric",
                histogram=[],
                total_count=total_count,
            )

        # Compute 20-bin histogram using pandas
        counts, edges = np.histogram(valid, bins=20)
        histogram = [
            {
                "bin_start": float(edges[i]),
                "bin_end": float(edges[i + 1]),
                "count": int(counts[i]),
            }
            for i in range(len(counts))
        ]

        return ColumnDistributionResponse(
            column=column_name,
            dtype="numeric",
            histogram=histogram,
            total_count=total_count,
        )
    else:
        # Categorical — top-N value counts
        vc = df[column_name].value_counts().head(max_values)
        value_counts = [
            {"value": str(idx), "count": int(cnt)} for idx, cnt in vc.items()
        ]

        return ColumnDistributionResponse(
            column=column_name,
            dtype="categorical",
            value_counts=value_counts,
            total_count=total_count,
        )


@router.get("/{dataset_id}/column/{column_name}/stats")
def get_column_stats(
    dataset_id: str,
    column_name: str,
    dataset_repo: DatasetRepository = Depends(get_dataset_repo),
):
    """Get summary statistics for a numeric column.

    Returns min, Q1, median, Q3, max, mean, std, null_count.
    """
    ds = dataset_repo.get_dataset(dataset_id)
    if ds is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset '{dataset_id}' not found.",
        )

    try:
        df = pd.read_csv(ds.file_path)
    except Exception as e:
        logger.error("Failed to read CSV for dataset %s: %s", dataset_id, e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to read dataset file.",
        )

    if column_name not in df.columns:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Column '{column_name}' not found in dataset '{dataset_id}'.",
        )

    if not pd.api.types.is_numeric_dtype(df[column_name]):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Column '{column_name}' is not numeric. Stats are only available for numeric columns.",
        )

    total_count = len(df)
    null_count = int(df[column_name].isna().sum())
    valid = df[column_name].dropna()

    if len(valid) == 0:
        return ColumnStatsResponse(
            column=column_name,
            null_count=null_count,
            total_count=total_count,
        )

    quantiles = valid.quantile([0.25, 0.5, 0.75])
    return ColumnStatsResponse(
        column=column_name,
        min=float(valid.min()),
        q1=float(quantiles[0.25]),
        median=float(quantiles[0.5]),
        q3=float(quantiles[0.75]),
        max=float(valid.max()),
        mean=float(valid.mean()),
        std=float(valid.std(ddof=0)),
        null_count=null_count,
        total_count=total_count,
    )


@router.get("/{dataset_id}/null-matrix")
def get_null_matrix(
    dataset_id: str,
    dataset_repo: DatasetRepository = Depends(get_dataset_repo),
    max_rows: int = 100,
):
    """Return a boolean null-presence matrix for the MissingValueMatrix chart.

    Samples up to `max_rows` rows from the CSV and returns a 2D array
    where True = null, False = present, plus the column names.
    """
    ds = dataset_repo.get_dataset(dataset_id)
    if ds is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset '{dataset_id}' not found.",
        )

    try:
        df = pd.read_csv(ds.file_path)
    except Exception as e:
        logger.error("Failed to read CSV for dataset %s: %s", dataset_id, e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to read dataset file.",
        )

    total_rows = len(df)
    if total_rows > max_rows:
        df = df.sample(n=max_rows, random_state=42)

    null_matrix = df.isnull().values.tolist()
    columns = df.columns.tolist()

    logger.info(
        "API: null matrix for %s (%d rows sampled from %d, %d cols)",
        dataset_id,
        len(df),
        total_rows,
        len(columns),
    )

    return NullMatrixResponse(
        columns=columns,
        null_matrix=null_matrix,
        total_rows=total_rows,
        sampled_rows=len(df),
    )
