"""API routes for triggering and monitoring pipeline runs."""

import json
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status

from app.agents.graph import run_pipeline
from app.api.dependencies import get_dataset_repo, get_run_repo, get_run_step_repo
from app.db.repository import DatasetRepository, RunRepository, RunStepRepository
from app.schemas.pipeline import (
    RunStatusResponse,
    RunTriggerRequest,
    RunTriggerResponse,
    StepStatusResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/pipeline", tags=["pipeline"])


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


def _run_pipeline_background(
    dataset_id: str,
    raw_df_path: str,
    run_id: str,
    target_column: str | None = None,
) -> None:
    """Execute the LangGraph pipeline in a background task.

    This runs outside the request scope, so we create fresh DB sessions
    for persistence. Creates steps for profiler, cleaner, preprocessor,
    and optionally insight_agent.
    """
    from app.db.session import get_session

    try:
        session = next(get_session())
        run_repo = RunRepository(session)
        step_repo = RunStepRepository(session)

        # Create step records for all pipeline stages
        profiler_step = step_repo.create_step(run_id=run_id, step_name="profiler")
        cleaner_step = step_repo.create_step(run_id=run_id, step_name="cleaner")
        preprocessor_step = step_repo.create_step(
            run_id=run_id, step_name="preprocessor"
        )
        insight_step = None
        if target_column:
            insight_step = step_repo.create_step(
                run_id=run_id, step_name="insight_agent"
            )
        explainer_step = step_repo.create_step(
            run_id=run_id, step_name="explainer_agent"
        )

        # Mark run as running
        run_repo.update_run_status(run_id, "running")

        # Execute the LangGraph pipeline (pass target_column for conditional routing)
        final_state = run_pipeline(
            dataset_id=dataset_id,
            raw_df_path=raw_df_path,
            target_column=target_column,
        )

        errors = final_state.get("errors", [])

        # Persist profiler results
        profile = final_state.get("profile")
        profile_json = json.dumps(profile.model_dump()) if profile else "{}"
        if errors:
            step_repo.update_step_status(
                profiler_step.id,
                "failed",
                result_json=profile_json,
                error_message="; ".join(errors),
            )
        else:
            step_repo.update_step_status(
                profiler_step.id, "completed", result_json=profile_json
            )

        # Persist cleaner results
        cleaning_plan = final_state.get("cleaning_plan")
        cleaning_json = (
            json.dumps(cleaning_plan.model_dump()) if cleaning_plan else "{}"
        )
        if errors and "cleaner" in str(errors).lower():
            step_repo.update_step_status(
                cleaner_step.id,
                "failed",
                result_json=cleaning_json,
                error_message="; ".join(errors),
            )
        else:
            step_repo.update_step_status(
                cleaner_step.id, "completed", result_json=cleaning_json
            )

        # Persist preprocessor results
        preprocessing_plan = final_state.get("preprocessing_plan")
        preproc_json = (
            json.dumps(preprocessing_plan.model_dump()) if preprocessing_plan else "{}"
        )
        if errors and "preprocessor" in str(errors).lower():
            step_repo.update_step_status(
                preprocessor_step.id,
                "failed",
                result_json=preproc_json,
                error_message="; ".join(errors),
            )
        else:
            step_repo.update_step_status(
                preprocessor_step.id, "completed", result_json=preproc_json
            )

        # Persist insight_agent results (if target_column was provided)
        if insight_step:
            feature_importance = final_state.get("feature_importance")
            insight_json = (
                json.dumps(feature_importance.model_dump())
                if feature_importance
                else "{}"
            )
            if errors and "insight" in str(errors).lower():
                step_repo.update_step_status(
                    insight_step.id,
                    "failed",
                    result_json=insight_json,
                    error_message="; ".join(errors),
                )
            elif feature_importance:
                step_repo.update_step_status(
                    insight_step.id, "completed", result_json=insight_json
                )
            else:
                step_repo.update_step_status(
                    insight_step.id,
                    "failed",
                    result_json=insight_json,
                    error_message="InsightAgent produced no result",
                )

        # Persist explainer_agent results
        explanation = final_state.get("explanation")
        explanation_json = json.dumps(explanation.model_dump()) if explanation else "{}"
        if errors and "explainer" in str(errors).lower():
            step_repo.update_step_status(
                explainer_step.id,
                "failed",
                result_json=explanation_json,
                error_message="; ".join(errors),
            )
        elif explanation:
            step_repo.update_step_status(
                explainer_step.id, "completed", result_json=explanation_json
            )
        else:
            step_repo.update_step_status(
                explainer_step.id,
                "failed",
                result_json=explanation_json,
                error_message="ExplainerAgent produced no result",
            )

        # Update run status
        if errors:
            run_repo.update_run_status(run_id, "failed")
            logger.warning(
                "Pipeline run %s completed with %d error(s): %s",
                run_id,
                len(errors),
                errors,
            )
        else:
            run_repo.update_run_status(run_id, "completed")
            logger.info("Pipeline run %s completed successfully", run_id)

    except Exception as exc:
        logger.exception("Pipeline run %s failed with exception: %s", run_id, exc)
        try:
            session = next(get_session())
            run_repo = RunRepository(session)
            run_repo.update_run_status(run_id, "failed")
        except Exception:
            logger.exception("Failed to persist pipeline failure for run %s", run_id)
    finally:
        try:
            session.close()
        except Exception:
            pass


@router.post(
    "/run", response_model=RunTriggerResponse, status_code=status.HTTP_201_CREATED
)
def trigger_run(
    request: RunTriggerRequest,
    background_tasks: BackgroundTasks,
    dataset_repo: DatasetRepository = Depends(get_dataset_repo),
    run_repo: RunRepository = Depends(get_run_repo),
):
    """Trigger a new pipeline run for a dataset.

    The run executes in the background.  Poll GET /run/{run_id} for results.
    """
    # Verify dataset exists
    ds = dataset_repo.get_dataset(request.dataset_id)
    if ds is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset '{request.dataset_id}' not found.",
        )

    if not ds.file_path:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Dataset '{request.dataset_id}' has no file path.",
        )

    # Create run record
    run = run_repo.create_run(dataset_id=request.dataset_id)

    target_column = request.target_column or None

    # Schedule background execution
    background_tasks.add_task(
        _run_pipeline_background,
        dataset_id=request.dataset_id,
        raw_df_path=ds.file_path,
        run_id=run.id,
        target_column=target_column,
    )

    logger.info(
        "Pipeline run triggered: run_id=%s dataset=%s target=%s",
        run.id,
        request.dataset_id,
        target_column or "(none)",
    )

    return RunTriggerResponse(run_id=run.id, message="Pipeline run started.")


@router.get("/run/{run_id}", response_model=RunStatusResponse)
def get_run_status(
    run_id: str,
    run_repo: RunRepository = Depends(get_run_repo),
    step_repo: RunStepRepository = Depends(get_run_step_repo),
):
    """Get the status and results of a pipeline run."""
    run = run_repo.get_run(run_id)
    if run is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Run '{run_id}' not found.",
        )

    steps = step_repo.list_steps_for_run(run_id)

    return RunStatusResponse(
        id=run.id,
        dataset_id=run.dataset_id,
        status=run.status,
        created_at=run.created_at,
        completed_at=run.completed_at,
        steps=[StepStatusResponse.model_validate(s) for s in steps],
    )


@router.get("/run/{run_id}/steps", response_model=list[StepStatusResponse])
def get_run_steps(
    run_id: str,
    run_repo: RunRepository = Depends(get_run_repo),
    step_repo: RunStepRepository = Depends(get_run_step_repo),
):
    """Get the step-by-step results of a pipeline run."""
    run = run_repo.get_run(run_id)
    if run is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Run '{run_id}' not found.",
        )

    steps = step_repo.list_steps_for_run(run_id)
    return [StepStatusResponse.model_validate(s) for s in steps]
