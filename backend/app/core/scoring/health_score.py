"""Dataset health/readiness score — weighted 0–100 formula.

Formula (each sub-score is 0–100, final is weighted average):

  completeness_score = 100 * (1 - total_null_cells / total_cells)
      # total_null_cells = sum of null_count across all columns
      # total_cells = row_count * column_count
      # Weight: 25%

  duplicate_score = 100 * (1 - duplicate_count / row_count) if row_count > 0 else 100
      # Weight: 20%

  outlier_score = 100 * (1 - total_outlier_rows / (row_count * numeric_column_count))
      # total_outlier_rows = sum of outlier_count across columns with outliers
      # If no numeric columns, outlier_score = 100
      # Weight: 20%

  leakage_penalty = min(100, len(leakage_warnings) * 15)
      # Each leakage warning subtracts up to 15 points, capped at 100
      # Weight: 20% (leakage_risk = 100 - leakage_penalty)

  correlation_quality = 100  # baseline
      # If correlation_matrix has any NaN or constant columns, subtract
      # Weight: 15%

  final_score = (
      0.25 * completeness_score +
      0.20 * duplicate_score +
      0.20 * outlier_score +
      0.20 * (100 - leakage_penalty) +
      0.15 * correlation_quality
  )

All sub-scores are 0–100 where 100 = perfect.  The formula is intentionally
transparent — no hidden weights, no magic numbers.
"""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


def compute_health_score(
    row_count: int,
    column_count: int,
    nulls: dict[str, dict[str, Any]],
    duplicates: dict[str, Any],
    outliers: dict[str, dict[str, Any]],
    leakage_warnings: list[dict[str, Any]],
    memory_usage_bytes: int | None = None,
) -> dict[str, float]:
    """Compute a 0–100 dataset health score with documented sub-scores.

    Args:
        row_count: Number of rows in the dataset.
        column_count: Number of columns in the dataset.
        nulls: Per-column null info dict (output of detect_nulls).
        duplicates: Duplicate info dict (output of detect_duplicates).
        outliers: Per-column outlier info dict (output of detect_outliers_iqr).
        leakage_warnings: List of leakage warning dicts.
        memory_usage_bytes: Unused, reserved for future use.

    Returns:
        dict with keys:
            overall: float        # 0–100 rounded to 1 decimal
            completeness: float    # 0–100
            duplicate_rate: float  # 0–100
            outlier_rate: float    # 0–100
            leakage_risk: float    # 0–100 (inverted: 100 = no risk)
            correlation_quality: float  # 0–100
            weighted_breakdown: dict  # weight percentages
    """
    total_cells = row_count * column_count

    # ── Completeness score (25%) ──────────────────────────────────────
    if total_cells > 0:
        total_null_cells = sum(v.get("null_count", 0) for v in nulls.values())
        completeness_score = 100.0 * (1.0 - total_null_cells / total_cells)
    else:
        completeness_score = 100.0

    # ── Duplicate score (20%) ─────────────────────────────────────────
    if row_count > 0:
        dup_count = duplicates.get("duplicate_count", 0)
        duplicate_score = 100.0 * (1.0 - dup_count / row_count)
    else:
        duplicate_score = 100.0

    # ── Outlier score (20%) ───────────────────────────────────────────
    numeric_column_count = sum(
        1 for v in outliers.values() if v.get("outlier_count", 0) > 0
    )
    if numeric_column_count > 0 and row_count > 0:
        total_outlier_rows = sum(v.get("outlier_count", 0) for v in outliers.values())
        outlier_score = 100.0 * (
            1.0 - total_outlier_rows / (row_count * numeric_column_count)
        )
    else:
        outlier_score = 100.0

    # ── Leakage penalty (20%) ─────────────────────────────────────────
    leakage_penalty = min(100.0, len(leakage_warnings) * 15.0)
    leakage_risk = 100.0 - leakage_penalty  # inverted: 100 = no risk

    # ── Correlation quality (15%) ─────────────────────────────────────
    correlation_quality = 100.0  # baseline, detection not yet implemented

    # ── Weighted final score ──────────────────────────────────────────
    final_score = (
        0.25 * completeness_score
        + 0.20 * duplicate_score
        + 0.20 * outlier_score
        + 0.20 * leakage_risk
        + 0.15 * correlation_quality
    )
    final_score = max(0.0, min(100.0, round(final_score, 1)))

    result = {
        "overall": final_score,
        "completeness": round(max(0.0, min(100.0, completeness_score)), 1),
        "duplicate_rate": round(max(0.0, min(100.0, duplicate_score)), 1),
        "outlier_rate": round(max(0.0, min(100.0, outlier_score)), 1),
        "leakage_risk": round(max(0.0, min(100.0, leakage_risk)), 1),
        "correlation_quality": round(correlation_quality, 1),
        "weighted_breakdown": {
            "completeness_pct": 0.25,
            "duplicate_pct": 0.20,
            "outlier_pct": 0.20,
            "leakage_pct": 0.20,
            "correlation_pct": 0.15,
        },
    }

    logger.info(
        "HealthScore: overall=%.1f completeness=%.1f duplicates=%.1f "
        "outliers=%.1f leakage=%.1f",
        final_score,
        result["completeness"],
        result["duplicate_rate"],
        result["outlier_rate"],
        result["leakage_risk"],
    )

    return result
