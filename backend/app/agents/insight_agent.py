"""InsightAgent — LangGraph node for model training and SHAP explanation.

Trains an XGBoost baseline model on the preprocessed dataset and computes
SHAP-based feature importance.
"""

import logging

import pandas as pd

from app.agents.state import FeatureImportanceResult, PipelineState
from app.core.modeling.baseline_model import BaselineModel
from app.core.modeling.shap_explainer import compute_shap_values

logger = logging.getLogger(__name__)


def _detect_task_from_profile(profile, target_column: str) -> str:
    """Detect regression vs classification from profile dtype info."""
    if profile is None:
        return "regression"
    dtype = profile.dtypes.get(target_column, "").lower()
    if "object" in dtype or "string" in dtype or "bool" in dtype or "category" in dtype:
        return "classification"
    return "regression"


def insight_agent(state: PipelineState) -> dict:
    """Train baseline model and compute SHAP feature importance.

    Reads the processed CSV, splits features/target, trains XGBoost,
    computes SHAP values, and returns FeatureImportanceResult.

    Args:
        state: PipelineState with processed_df_path and target_column set.

    Returns:
        dict with "feature_importance" key.
    """
    processed_path = state.processed_df_path
    target_column = state.target_column

    if not processed_path:
        msg = "InsightAgent: processed_df_path is empty"
        logger.error(msg)
        return {"errors": state.errors + [msg]}

    if not target_column:
        msg = "InsightAgent: target_column not specified"
        logger.error(msg)
        return {"errors": state.errors + [msg]}

    try:
        df = pd.read_csv(processed_path)
    except Exception as exc:
        msg = f"InsightAgent: failed to read processed CSV: {exc}"
        logger.error(msg)
        return {"errors": state.errors + [msg]}

    if len(df) < 10:
        msg = f"InsightAgent: dataset too small ({len(df)} rows), skipping modeling"
        logger.warning(msg)
        return {"errors": state.errors + [msg]}

    if target_column not in df.columns:
        msg = (
            f"InsightAgent: target column '{target_column}' not found in processed data"
        )
        logger.error(msg)
        return {"errors": state.errors + [msg]}

    # Split features and target
    X = df.drop(columns=[target_column])
    y = df[target_column]

    logger.info(
        "InsightAgent: training XGBoost on %s with target='%s'",
        X.shape,
        target_column,
    )

    # Detect task
    task = _detect_task_from_profile(state.profile, target_column)

    # Train model
    bm = BaselineModel(task=task)  # type: ignore
    metrics = bm.train(X, y)

    if "error" in metrics:
        return {"errors": state.errors + [metrics["error"]]}

    # Compute SHAP values
    shap_result = compute_shap_values(bm, X)

    # Build FeatureImportanceResult
    feature_importance = FeatureImportanceResult(
        target_column=target_column,
        task=task,
        metrics={k: v for k, v in metrics.items() if k != "task"},
        feature_importance=shap_result["feature_importance"],
        shap_values=shap_result["shap_values"],
        shap_expected_value=shap_result["expected_value"],
        feature_names=shap_result["feature_names"],
    )

    logger.info(
        "InsightAgent: complete — target='%s' task=%s metrics=%s features=%d",
        target_column,
        task,
        metrics,
        len(shap_result["feature_importance"]),
    )

    return {"feature_importance": feature_importance}
