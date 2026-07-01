"""SHAP value computation wrapper.

Uses TreeExplainer for XGBoost models. Samples to 100 rows for performance.
"""

import logging

import numpy as np
import pandas as pd
import shap

from app.core.modeling.baseline_model import BaselineModel

logger = logging.getLogger(__name__)

# Maximum number of rows for SHAP computation (performance safeguard)
MAX_SHAP_SAMPLES = 100


def compute_shap_values(model: BaselineModel, X: pd.DataFrame) -> dict:
    """Compute SHAP values using TreeExplainer.

    Args:
        model: Fitted BaselineModel.
        X: Feature dataframe (will be sampled if > MAX_SHAP_SAMPLES rows).

    Returns:
        dict with keys:
            - "shap_values": list[list[float]] — SHAP values per feature per row
            - "expected_value": float — baseline prediction
            - "feature_names": list[str]
            - "feature_importance": dict[str, float] — mean(|SHAP|) per feature
    """
    if model.model is None:
        raise RuntimeError("Model not trained — call train() first.")

    # Sample for performance
    if len(X) > MAX_SHAP_SAMPLES:
        X_sample = X.sample(n=MAX_SHAP_SAMPLES, random_state=42)
        logger.info(
            "SHAP: sampling %d rows from %d for computation",
            MAX_SHAP_SAMPLES,
            len(X),
        )
    else:
        X_sample = X

    logger.info(
        "SHAP: computing TreeExplainer on %d samples x %d features",
        len(X_sample),
        X_sample.shape[1],
    )

    explainer = shap.TreeExplainer(model.model)
    shap_values = explainer.shap_values(X_sample)

    # Handle different SHAP output formats
    if isinstance(shap_values, list):
        # Classification: list of arrays per class
        shap_matrix = shap_values[1] if len(shap_values) > 1 else shap_values[0]
    else:
        shap_matrix = shap_values

    # Expected value
    if isinstance(explainer.expected_value, (list, np.ndarray)):
        expected = (
            float(explainer.expected_value[1])
            if len(explainer.expected_value) > 1
            else float(explainer.expected_value[0])
        )
    else:
        expected = float(explainer.expected_value)

    # Compute SHAP-based feature importance: mean(|SHAP|) per feature
    mean_abs_shap = np.abs(shap_matrix).mean(axis=0)
    feature_names = list(X_sample.columns)
    importance = {
        name: round(float(val), 6) for name, val in zip(feature_names, mean_abs_shap)
    }

    # Sort by importance descending
    importance = dict(sorted(importance.items(), key=lambda x: x[1], reverse=True))

    result = {
        "shap_values": shap_matrix.tolist(),
        "expected_value": expected,
        "feature_names": feature_names,
        "feature_importance": importance,
    }

    logger.info(
        "SHAP: computed %d SHAP values across %d features",
        len(shap_matrix),
        len(feature_names),
    )

    return result
