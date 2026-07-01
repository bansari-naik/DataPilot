"""API routes for dataset upload, list, detail, and deletion."""

import hashlib
import json
import logging
import os
import uuid

import pandas as pd
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from app.config import settings
from app.core.profiling.correlation import compute_correlation_matrix
from app.core.profiling.dtype_inference import infer_dtypes
from app.core.profiling.duplicate_detector import detect_duplicates
from app.core.profiling.null_detector import detect_nulls
from app.core.profiling.outlier_detector import detect_outliers_iqr
from app.db.repository import DatasetRepository, RunRepository, RunStepRepository
from app.api.dependencies import get_dataset_repo, get_run_repo, get_run_step_repo
from app.schemas.dataset import (
    DatasetDeleteResponse,
    DatasetListResponse,
    DatasetResponse,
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
    logger.info(
        "Profiling started: %s (%d rows x %d cols)",
        os.path.basename(file_path),
        len(df),
        len(df.columns),
    )

    profile = {
        "shape": [len(df), len(df.columns)],
        "dtypes": infer_dtypes(df),
        "nulls": detect_nulls(df),
        "duplicates": detect_duplicates(df),
        "outliers": detect_outliers_iqr(df, multiplier=settings.iqr_multiplier),
        "correlation_matrix": compute_correlation_matrix(df),
    }

    logger.info("Profiling completed for %s", os.path.basename(file_path))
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
