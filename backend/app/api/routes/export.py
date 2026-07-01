"""API endpoint for downloading processed/cleaned CSV files."""

import logging
import os

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse, StreamingResponse

from app.api.dependencies import get_run_repo
from app.db.repository import RunRepository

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
