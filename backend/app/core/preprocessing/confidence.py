"""Confidence derivation for preprocessing strategy selections.

Pure functions that compute a 0–1 confidence score for each encoding/scaling
decision based on existing intermediate statistics from the profile.

Formulas are fully documented inline for transparency — no hidden weights.
"""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


def compute_encoding_confidence(
    column: str,
    dtype: str,
    profile: dict[str, Any] | None = None,
    **kwargs: Any,
) -> float:
    """Confidence that the chosen encoding strategy is appropriate.

    Formula (documented inline):
    - Frequency encoding:
        base = 0.7
        bonus = min(0.3, unique_ratio * 0.3)
        # more unique values → more justification for frequency encoding
        If unique count is not available from profile, default to 0.8
    - 'none' (not categorical):
        confidence = 1.0

    Args:
        column: Column name.
        dtype: Inferred dtype string (e.g., "numeric", "text", "categorical").
        profile: The full ProfileResult dict (or None if unavailable).
        **kwargs: Unused, for forward compatibility.

    Returns:
        float in [0.0, 1.0]
    """
    dtype_lower = dtype.lower()

    # Non-categorical → 1.0 (no encoding decision needed)
    if (
        "object" not in dtype_lower
        and "string" not in dtype_lower
        and "category" not in dtype_lower
    ):
        return 1.0

    # Frequency encoding confidence
    # Default if no profile data available
    if profile is None:
        return 0.8

    row_count = profile.get("shape", [0, 0])[0]
    if row_count <= 1:
        return 0.7

    # Estimate unique ratio from null info (no unique_count directly available)
    null_info = profile.get("nulls", {}).get(column, {})
    null_count = null_info.get("null_count", 0) if isinstance(null_info, dict) else 0
    non_null = row_count - null_count

    # Conservative unique ratio estimate: assume at least 2 unique values,
    # but we can't know the true ratio without unique_count in the profile.
    # Use a heuristic based on null ratio and dtype:
    # - Higher null ratio → less confidence (less data to learn from)
    # - Text/object columns tend to have higher cardinality
    null_ratio = null_count / row_count if row_count > 0 else 0
    base = 0.8 - (null_ratio * 0.3)  # up to -0.3 penalty for nulls
    base = max(0.5, min(1.0, base))

    logger.debug(
        "Confidence: col=%s encoding=%.2f (base=%.2f, null_ratio=%.2f)",
        column,
        round(base, 2),
        base,
        null_ratio,
    )
    return round(base, 2)


def compute_scaling_confidence(
    column: str,
    dtype: str,
    profile: dict[str, Any] | None = None,
    **kwargs: Any,
) -> float:
    """Confidence that the chosen scaling strategy is appropriate.

    Formula (documented inline):
    - Robust scaler (outliers present):
        outlier_rate = outlier_count / row_count
        confidence = max(0.3, 1.0 - outlier_rate * 10)
        # If 2% outliers → confidence 0.8; if 10% outliers → confidence 0.3
    - Standard scaler (no outliers):
        confidence = 0.9  # generally safe default
    - 'none' (not numeric):
        confidence = 1.0

    Args:
        column: Column name.
        dtype: Inferred dtype string.
        profile: The full ProfileResult dict (or None if unavailable).
        **kwargs: Unused, for forward compatibility.

    Returns:
        float in [0.0, 1.0]
    """
    dtype_lower = dtype.lower()

    # Non-numeric → 1.0 (no scaling decision needed)
    if "int" not in dtype_lower and "float" not in dtype_lower:
        return 1.0

    if profile is None:
        return 0.8

    row_count = profile.get("shape", [0, 0])[0]
    if row_count <= 1:
        return 0.7

    # Check outlier info
    outlier_info = profile.get("outliers", {}).get(column, {})
    outlier_count = (
        outlier_info.get("outlier_count", 0) if isinstance(outlier_info, dict) else 0
    )

    if outlier_count > 0:
        # Robust scaler was chosen — confidence decreases as outlier rate increases
        outlier_rate = outlier_count / row_count
        confidence = max(0.3, 1.0 - outlier_rate * 10)
    else:
        # Standard scaler was chosen — generally safe default
        confidence = 0.9

    confidence = round(max(0.0, min(1.0, confidence)), 2)

    logger.debug(
        "Confidence: col=%s scaling=%.2f (outliers=%d)",
        column,
        confidence,
        outlier_count,
    )
    return confidence
