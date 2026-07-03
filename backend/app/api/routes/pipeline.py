"""API routes for triggering and monitoring pipeline runs."""

import asyncio
import json
import logging
import queue as queue_module
from datetime import datetime, timezone
from typing import AsyncGenerator

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from fastapi.responses import StreamingResponse

from app.agents.graph import run_pipeline
from app.api.dependencies import get_dataset_repo, get_run_repo, get_run_step_repo
from app.db.repository import DatasetRepository, RunRepository, RunStepRepository
from app.schemas.pipeline import (
    RunStatusResponse,
    RunTriggerRequest,
    RunTriggerResponse,
    SseEvent,
    StepStatusResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/pipeline", tags=["pipeline"])

# ── In-memory event queues for SSE streaming (thread-safe) ──────────
# Key: run_id, Value: queue.Queue of {"event": str, "data": dict}
_event_queues: dict[str, queue_module.Queue] = {}


def _get_event_queue(run_id: str) -> queue_module.Queue:
    """Get or create an event queue for a run."""
    if run_id not in _event_queues:
        _event_queues[run_id] = queue_module.Queue()
    return _event_queues[run_id]


def push_event(run_id: str, event_type: str, data: dict) -> None:
    """Push an SSE event to the run's queue (thread-safe)."""
    q = _get_event_queue(run_id)
    q.put({"event": event_type, "data": data})
    logger.debug("SSE: pushing event %s for run %s", event_type, run_id)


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

        # Emit step-started events
        push_event(
            run_id,
            "step-started",
            {
                "step_name": "profiler",
                "timestamp": _utcnow(),
                "message": "Profiling started",
            },
        )
        push_event(
            run_id,
            "step-started",
            {
                "step_name": "cleaner",
                "timestamp": _utcnow(),
                "message": "Cleaning started",
            },
        )
        push_event(
            run_id,
            "step-started",
            {
                "step_name": "preprocessor",
                "timestamp": _utcnow(),
                "message": "Preprocessing started",
            },
        )
        if target_column:
            push_event(
                run_id,
                "step-started",
                {
                    "step_name": "insight_agent",
                    "timestamp": _utcnow(),
                    "message": "Insights started",
                },
            )
        push_event(
            run_id,
            "step-started",
            {
                "step_name": "explainer_agent",
                "timestamp": _utcnow(),
                "message": "Explanation started",
            },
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
            push_event(
                run_id,
                "step-failed",
                {
                    "step_name": "profiler",
                    "timestamp": _utcnow(),
                    "message": "; ".join(errors),
                },
            )
        else:
            step_repo.update_step_status(
                profiler_step.id, "completed", result_json=profile_json
            )
            push_event(
                run_id,
                "step-completed",
                {
                    "step_name": "profiler",
                    "timestamp": _utcnow(),
                    "message": "Profiling completed",
                },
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
            push_event(
                run_id,
                "step-failed",
                {
                    "step_name": "cleaner",
                    "timestamp": _utcnow(),
                    "message": "; ".join(errors),
                },
            )
        else:
            step_repo.update_step_status(
                cleaner_step.id, "completed", result_json=cleaning_json
            )
            push_event(
                run_id,
                "step-completed",
                {
                    "step_name": "cleaner",
                    "timestamp": _utcnow(),
                    "message": "Cleaning completed",
                },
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
            push_event(
                run_id,
                "step-failed",
                {
                    "step_name": "preprocessor",
                    "timestamp": _utcnow(),
                    "message": "; ".join(errors),
                },
            )
        else:
            step_repo.update_step_status(
                preprocessor_step.id, "completed", result_json=preproc_json
            )
            push_event(
                run_id,
                "step-completed",
                {
                    "step_name": "preprocessor",
                    "timestamp": _utcnow(),
                    "message": "Preprocessing completed",
                },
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
                push_event(
                    run_id,
                    "step-failed",
                    {
                        "step_name": "insight_agent",
                        "timestamp": _utcnow(),
                        "message": "; ".join(errors),
                    },
                )
            elif feature_importance:
                step_repo.update_step_status(
                    insight_step.id, "completed", result_json=insight_json
                )
                push_event(
                    run_id,
                    "step-completed",
                    {
                        "step_name": "insight_agent",
                        "timestamp": _utcnow(),
                        "message": "Insights completed",
                    },
                )
            else:
                step_repo.update_step_status(
                    insight_step.id,
                    "failed",
                    result_json=insight_json,
                    error_message="InsightAgent produced no result",
                )
                push_event(
                    run_id,
                    "step-failed",
                    {
                        "step_name": "insight_agent",
                        "timestamp": _utcnow(),
                        "message": "InsightAgent produced no result",
                    },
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
            push_event(
                run_id,
                "step-failed",
                {
                    "step_name": "explainer_agent",
                    "timestamp": _utcnow(),
                    "message": "; ".join(errors),
                },
            )
        elif explanation:
            step_repo.update_step_status(
                explainer_step.id, "completed", result_json=explanation_json
            )
            push_event(
                run_id,
                "step-completed",
                {
                    "step_name": "explainer_agent",
                    "timestamp": _utcnow(),
                    "message": "Explanation completed",
                },
            )
        else:
            step_repo.update_step_status(
                explainer_step.id,
                "failed",
                result_json=explanation_json,
                error_message="ExplainerAgent produced no result",
            )
            push_event(
                run_id,
                "step-failed",
                {
                    "step_name": "explainer_agent",
                    "timestamp": _utcnow(),
                    "message": "ExplainerAgent produced no result",
                },
            )

        # Update run status
        if errors:
            run_repo.update_run_status(run_id, "failed")
            push_event(
                run_id,
                "run-failed",
                {"run_id": run_id, "status": "failed", "error": "; ".join(errors)},
            )
            logger.warning(
                "Pipeline run %s completed with %d error(s): %s",
                run_id,
                len(errors),
                errors,
            )
        else:
            run_repo.update_run_status(run_id, "completed")
            push_event(
                run_id, "run-completed", {"run_id": run_id, "status": "completed"}
            )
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


@router.get("/run/{run_id}/stream")
async def stream_run_events(
    run_id: str,
    run_repo: RunRepository = Depends(get_run_repo),
    step_repo: RunStepRepository = Depends(get_run_step_repo),
):
    """SSE endpoint that streams pipeline execution events in real-time.

    Events are SSE-format text lines:
      event: step-started
      data: {"step_name": "profiler", "timestamp": "...", "message": "..."}

    Completed runs immediately return all events and close.
    Pending/running runs stream live events as they arrive.
    """
    run = run_repo.get_run(run_id)
    if run is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Run '{run_id}' not found.",
        )

    async def event_generator() -> AsyncGenerator[str, None]:
        logger.info("SSE: client connected for run %s (status=%s)", run_id, run.status)

        # ── Phase 1: emit already-completed steps from DB ──
        existing_steps = step_repo.list_steps_for_run(run_id)
        for step in existing_steps:
            if step.status == "completed":
                yield f"event: step-completed\ndata: {json.dumps({'step_name': step.step_name, 'timestamp': step.completed_at or '', 'message': f'{step.step_name} completed'})}\n\n"
            elif step.status == "failed":
                yield f"event: step-failed\ndata: {json.dumps({'step_name': step.step_name, 'timestamp': step.completed_at or '', 'message': step.error_message or f'{step.step_name} failed'})}\n\n"

        # If run already completed/failed, emit final event and close
        if run.status == "completed":
            yield f"event: run-completed\ndata: {json.dumps({'run_id': run_id, 'status': 'completed'})}\n\n"
            logger.info("SSE: run %s already completed, closing stream", run_id)
            return
        if run.status == "failed":
            yield f"event: run-failed\ndata: {json.dumps({'run_id': run_id, 'status': 'failed', 'error': 'Pipeline run failed'})}\n\n"
            logger.info("SSE: run %s already failed, closing stream", run_id)
            return

        # ── Phase 2: subscribe to live event queue ──
        q = _get_event_queue(run_id)
        try:
            while True:
                try:
                    # Non-blocking read with 2s timeout
                    evt = await asyncio.to_thread(q.get, timeout=2)
                except queue_module.Empty:
                    # Check if run completed while we were waiting
                    current_run = run_repo.get_run(run_id)
                    if current_run and current_run.status in ("completed", "failed"):
                        break
                    continue

                event_type = evt["event"]
                event_data = evt["data"]
                yield f"event: {event_type}\ndata: {json.dumps(event_data)}\n\n"

                if event_type in ("run-completed", "run-failed"):
                    break
        finally:
            logger.info("SSE: client disconnected for run %s", run_id)
            # Clean up queue
            if run_id in _event_queues:
                del _event_queues[run_id]

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
