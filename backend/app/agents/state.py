"""PipelineState and sub-models for the LangGraph agent pipeline.

Each node reads from and writes to PipelineState.  Sub-models are
Pydantic BaseModel instances so every value is validated at the graph
boundary — this is the same discipline PydanticAI brings to LLM nodes,
applied uniformly to all nodes.
"""

from pydantic import BaseModel


class LeakageWarning(BaseModel):
    """A single data leakage warning from the LeakageDetector."""

    column: str = ""
    warning_type: str  # "id_like" | "near_constant" | "near_duplicate_column" | "target_leakage" | "target_duplication"
    detail: str = ""  # Human-readable explanation
    score: float = 0.0  # Severity 0-1 (1 = most severe)


class HealthScore(BaseModel):
    """Dataset health/readiness score (0-100, 100 = perfect)."""

    overall: float
    completeness: float
    duplicate_rate: float
    outlier_rate: float
    leakage_risk: float
    correlation_quality: float


class ProfileResult(BaseModel):
    """Output of the ProfilerAgent."""

    shape: tuple[int, int]
    dtypes: dict[str, str]
    nulls: dict[str, dict]  # {col: {null_count, null_pct}}
    duplicates: dict  # {duplicate_count, duplicate_rows, total_rows}
    outliers: dict[
        str, dict
    ]  # {col: {lower_bound, upper_bound, outlier_count, outlier_indices}}
    correlation_matrix: dict[str, dict[str, float]] | None = None
    leakage_warnings: list[LeakageWarning] = []
    health_score: HealthScore | None = None


class CleaningPlan(BaseModel):
    """Output of the CleanerAgent."""

    duplicate_action: str = "none"  # "drop" | "review" | "none"
    outlier_actions: dict[str, str] = {}  # {col: "drop" | "cap" | "none"}
    reasoning: dict[str, str] = {}  # human-readable decisions


class PreprocessingPlan(BaseModel):
    """Output of the PreprocessorAgent."""

    encoding_strategies: dict[str, str] = {}  # {col: "onehot"|"frequency"|"none"}
    scaling_strategies: dict[
        str, str
    ] = {}  # {col: "standard"|"minmax"|"robust"|"none"}
    datetime_features: dict[
        str, list[str]
    ] = {}  # {col: ["year","month","day","dayofweek"]}
    confidence: dict[str, dict] = {}
    # {col: {"encoding": 0.8, "scaling": 0.9}} — one or both per column


class FeatureImportanceResult(BaseModel):
    """Output of the InsightAgent."""

    target_column: str
    task: str  # "regression" or "classification"
    metrics: dict[str, float]  # {"rmse": ..., "r2": ...} or {"accuracy": ...}
    feature_importance: dict[str, float]  # SHAP-based, ranked
    shap_values: list[list[float]]  # Sampled for display
    shap_expected_value: float
    feature_names: list[str]


class ExplanationResult(BaseModel):
    """Output of the ExplainerAgent (LLM-generated explanations)."""

    dataset_summary: str = ""  # 2-3 sentence plain-language overview
    column_explanations: list[
        dict
    ] = []  # [{column, issue_found, action_taken, reasoning}]
    overall_recommendation: str = ""  # Key takeaway / next-step advice
    llm_available: bool = True  # False = degraded mode (LLM unreachable)
    llm_model: str | None = None  # Model name used, if available


class PipelineState(BaseModel):
    """Shared state passed between LangGraph nodes.

    Each field is progressively filled as the graph executes.
    """

    dataset_id: str = ""
    raw_df_path: str = ""
    target_column: str = ""  # Optional: set for InsightAgent

    profile: ProfileResult | None = None
    cleaning_plan: CleaningPlan | None = None
    cleaned_df_path: str | None = None
    preprocessing_plan: PreprocessingPlan | None = None
    processed_df_path: str | None = None
    feature_importance: FeatureImportanceResult | None = None
    explanation: ExplanationResult | None = None

    errors: list[str] = []
