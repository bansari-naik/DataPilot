"""Pydantic schemas for pipeline/run-related API endpoints."""

from pydantic import BaseModel


class RunTriggerRequest(BaseModel):
    """Request body to trigger a pipeline run."""

    dataset_id: str
    target_column: str | None = None  # optional until M5


class RunTriggerResponse(BaseModel):
    """Response returned after triggering a run."""

    run_id: str
    message: str = "Pipeline run started."


class StepStatusResponse(BaseModel):
    """Status of an individual pipeline step."""

    id: str
    step_name: str
    status: str
    started_at: str | None = None
    completed_at: str | None = None
    result_json: str | None = None
    error_message: str | None = None

    model_config = {"from_attributes": True}


class RunStatusResponse(BaseModel):
    """Status of a pipeline run including steps."""

    id: str
    dataset_id: str
    status: str
    created_at: str
    completed_at: str | None = None
    steps: list[StepStatusResponse] = []

    model_config = {"from_attributes": True}


class LeakageWarningSchema(BaseModel):
    """Leakage warning returned in API responses."""

    column: str = ""
    warning_type: str
    detail: str = ""
    score: float = 0.0


class HealthScoreSchema(BaseModel):
    """Health score returned in API responses."""

    overall: float
    completeness: float
    duplicate_rate: float
    outlier_rate: float
    leakage_risk: float
    correlation_quality: float


class SseEvent(BaseModel):
    """SSE event payload for pipeline streaming."""

    event: str  # "step-started" | "step-completed" | "run-completed" | "run-failed"
    data: dict  # Event-specific payload


class CleaningSuggestion(BaseModel):
    """Cleaning suggestion for display in the frontend."""

    duplicate_action: str
    outlier_actions: dict[str, str]
    reasoning: dict[str, str]


class PreprocessingStrategy(BaseModel):
    """Per-column preprocessing strategy for display."""

    encoding: str
    scaling: str
    datetime_features: list[str] = []


class PreprocessingPlanResponse(BaseModel):
    """Preprocessing plan response for the frontend."""

    encoding_strategies: dict[str, str]
    scaling_strategies: dict[str, str]
    datetime_features: dict[str, list[str]]


class RunDetailResponse(BaseModel):
    """Detailed run response including profile, cleaning, and preprocessing plans."""

    run_id: str
    dataset_id: str
    status: str
    created_at: str
    completed_at: str | None = None
    profile: dict | None = None
    cleaning_plan: CleaningSuggestion | None = None
    preprocessing_plan: PreprocessingPlanResponse | None = None
    steps: list[StepStatusResponse] = []
