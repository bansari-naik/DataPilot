"""API endpoint for downloading processed/cleaned CSV files and reports."""

import json
import logging
import os

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse, Response

from app.api.dependencies import get_dataset_repo, get_run_repo, get_run_step_repo
from app.core.report_generator import generate_html_report, generate_markdown_report
from app.db.repository import DatasetRepository, RunRepository, RunStepRepository

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/export", tags=["export"])


@router.get("/cleaned-csv/{run_id}")
def download_cleaned_csv(
    run_id: str,
    run_repo: RunRepository = Depends(get_run_repo),
):
    """Download the processed/cleaned CSV for a completed pipeline run.

    The file is streamed with proper Content-Disposition header
    for the browser to trigger a download.
    """
    run = run_repo.get_run(run_id)
    if run is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Run '{run_id}' not found.",
        )

    if run.status != "completed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Run '{run_id}' has not completed yet (status: {run.status}).",
        )

    # Look for processed file at standard path
    processed_path = f"data/processed/{run.dataset_id}.csv"
    if not os.path.exists(processed_path):
        # Fallback: try cleaned file
        processed_path = f"data/uploads/{run.dataset_id}_cleaned.csv"

    if not os.path.exists(processed_path):
        logger.warning("Export: no processed file found for run %s", run_id)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No processed file found for this run. The preprocessing step may not have completed.",
        )

    filename = f"processed_{run.dataset_id}.csv"
    file_size = os.path.getsize(processed_path)

    logger.info(
        "Export: streaming %s (%d bytes) for run %s",
        filename,
        file_size,
        run_id,
    )

    return FileResponse(
        path=processed_path,
        media_type="text/csv",
        filename=filename,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
        },
    )


@router.get("/report/{run_id}")
def download_report(
    run_id: str,
    format: str = Query("md", pattern="^(md|html)$"),
    run_repo: RunRepository = Depends(get_run_repo),
    step_repo: RunStepRepository = Depends(get_run_step_repo),
    dataset_repo: DatasetRepository = Depends(get_dataset_repo),
):
    """Download an analysis report for a completed pipeline run.

    Accepts ?format=md (default) or ?format=html query parameter.
    Returns the report as a downloadable file.
    """
    run = run_repo.get_run(run_id)
    if run is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Run '{run_id}' not found.",
        )

    if run.status != "completed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Run '{run_id}' has not completed yet (status: {run.status}).",
        )

    # Fetch dataset
    ds = dataset_repo.get_dataset(run.dataset_id)
    if ds is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset '{run.dataset_id}' not found.",
        )

    # Fetch all run steps
    steps = step_repo.list_steps_for_run(run_id)

    # Parse step results
    profile: dict | None = None
    cleaning_plan: dict | None = None
    preprocessing_plan: dict | None = None
    feature_importance: dict | None = None
    explanation: dict | None = None

    for step in steps:
        if step.result_json is None:
            continue
        try:
            data = json.loads(step.result_json)
        except json.JSONDecodeError:
            continue

        if step.step_name == "profiler":
            profile = data
        elif step.step_name == "cleaner":
            cleaning_plan = data
        elif step.step_name == "preprocessor":
            preprocessing_plan = data
        elif step.step_name == "insight":
            feature_importance = data
        elif step.step_name == "explainer":
            explanation = data

    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Run has no profiling data. The pipeline may not have completed successfully.",
        )

    # Build dataset metadata dict
    dataset_metadata = {
        "uploaded_at": str(ds.uploaded_at) if ds.uploaded_at else "unknown",
        "file_size_bytes": ds.file_size_bytes or 0,
    }

    # Extract health score and leakage warnings from profile
    health_score = profile.get("health_score")
    leakage_warnings = profile.get("leakage_warnings")

    # Generate report
    md_content = generate_markdown_report(
        dataset_name=ds.original_filename or ds.filename,
        dataset_metadata=dataset_metadata,
        profile=profile,
        health_score=health_score,
        leakage_warnings=leakage_warnings,
        cleaning_plan=cleaning_plan,
        preprocessing_plan=preprocessing_plan,
        feature_importance=feature_importance,
        explanation=explanation,
    )

    if format == "html":
        content = generate_html_report(md_content)
        media_type = "text/html"
        extension = "html"
    else:
        content = md_content
        media_type = "text/markdown"
        extension = "md"

    filename = f"report_{run.dataset_id}.{extension}"

    logger.info(
        "Export: report downloaded for run %s format=%s (%d bytes)",
        run_id,
        format,
        len(content),
    )

    return Response(
        content=content,
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
        },
    )
