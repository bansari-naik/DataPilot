"""Rule-based strategy selection for encoding and scaling.

Given a ProfileResult, select_strategies returns a PreprocessingPlan
dict with recommended encoder/scaler per column and confidence scores.
"""

import logging

import numpy as np

from app.agents.state import ProfileResult
from app.core.preprocessing.confidence import (
    compute_encoding_confidence,
    compute_scaling_confidence,
)

logger = logging.getLogger(__name__)


def _estimate_skewness(values) -> float:
    """Simple moment-based skewness estimate for a numeric array."""
    arr = np.asarray(values, dtype=float)
    arr = arr[~np.isnan(arr)]
    if len(arr) < 3:
        return 0.0
    mean = np.mean(arr)
    std = np.std(arr, ddof=0)
    if std == 0:
        return 0.0
    return float(np.mean(((arr - mean) / std) ** 3))


def select_strategies(profile: ProfileResult) -> dict:
    """Determine encoding and scaling strategies for each column.

    Args:
        profile: Profiling result with dtypes, outliers, etc.

    Returns:
        dict with keys:
            - "encoding_strategies": {col_name: "onehot"|"frequency"|"none"}
            - "scaling_strategies":  {col_name: "standard"|"minmax"|"robust"|"none"}
            - "datetime_features":   {col_name: ["year","month","day","dayofweek"]}
    """
    encoding: dict[str, str] = {}
    scaling: dict[str, str] = {}
    datetime_features: dict[str, list[str]] = {}
    confidence: dict[str, dict] = {}  # {col: {"encoding": ..., "scaling": ...}}
    dtype_info: dict[str, str] = {}

    profile_dict = profile.model_dump() if hasattr(profile, "model_dump") else {}

    for col, raw_dtype in profile.dtypes.items():
        dtype_lower = raw_dtype.lower()
        dtype_info[col] = dtype_lower

        # ── DateTime columns → extract features ──
        if "datetime" in dtype_lower or "date" in dtype_lower:
            encoding[col] = "none"
            scaling[col] = "none"
            datetime_features[col] = ["year", "month", "day", "dayofweek"]
            logger.info(
                "StrategySelector: %s type=%s → datetime feature extraction",
                col,
                raw_dtype,
            )
            confidence[col] = {
                "encoding": 1.0,
                "scaling": 1.0,
            }
            continue

        # ── Boolean columns → leave as-is ──
        if dtype_lower in ("bool", "boolean"):
            encoding[col] = "none"
            scaling[col] = "none"
            logger.info(
                "StrategySelector: %s type=%s → leave as-is (bool)", col, raw_dtype
            )
            confidence[col] = {
                "encoding": 1.0,
                "scaling": 1.0,
            }
            continue

        # ── Categorical / object / string ──
        if (
            "object" in dtype_lower
            or "string" in dtype_lower
            or "category" in dtype_lower
        ):
            scaling[col] = "none"
            encoding[col] = "frequency"
            confidence[col] = {
                "encoding": compute_encoding_confidence(col, raw_dtype, profile_dict),
                "scaling": 1.0,
            }
            logger.info(
                "StrategySelector: %s type=%s → frequency encode (conf=%.2f)",
                col,
                raw_dtype,
                confidence[col]["encoding"],
            )
            continue

        # ── Numeric columns ──
        if "int" in dtype_lower or "float" in dtype_lower:
            encoding[col] = "none"

            outliers = profile.outliers.get(col)
            if outliers and outliers.get("outlier_count", 0) > 0:
                scaling[col] = "robust"
                logger.info(
                    "StrategySelector: %s type=%s → robust scaler (outliers)",
                    col,
                    raw_dtype,
                )
            else:
                scaling[col] = "standard"
                logger.info(
                    "StrategySelector: %s type=%s → standard scaler", col, raw_dtype
                )
            confidence[col] = {
                "encoding": 1.0,
                "scaling": compute_scaling_confidence(col, raw_dtype, profile_dict),
            }
            continue

        # ── Fallback: leave as-is ──
        encoding[col] = "none"
        scaling[col] = "none"
        confidence[col] = {"encoding": 1.0, "scaling": 1.0}
        logger.info(
            "StrategySelector: %s type=%s → none (unrecognised dtype)", col, raw_dtype
        )

    return {
        "encoding_strategies": encoding,
        "scaling_strategies": scaling,
        "datetime_features": datetime_features,
        "confidence": confidence,
    }
