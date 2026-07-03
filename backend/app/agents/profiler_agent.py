"""ProfilerAgent — LangGraph node that performs full dataset profiling.

Reads the raw CSV file from state.raw_df_path, runs all profiling
functions from core/profiling/, and returns the assembled ProfileResult.
"""

import logging

import pandas as pd

from app.agents.state import (
    HealthScore,
    LeakageWarning,
    PipelineState,
    ProfileResult,
)
from app.config import settings
from app.core.profiling.correlation import compute_correlation_matrix
from app.core.profiling.dtype_inference import infer_dtypes
from app.core.profiling.duplicate_detector import detect_duplicates
from app.core.profiling.leakage_detector import (
    detect_id_like_columns,
    detect_near_constant_columns,
    detect_near_duplicate_column_pairs,
    detect_target_leakage,
)
from app.core.profiling.null_detector import detect_nulls
from app.core.profiling.outlier_detector import detect_outliers_iqr
from app.core.scoring.health_score import compute_health_score

logger = logging.getLogger(__name__)


def profiler_agent(state: PipelineState) -> dict:
    """Run all profiling on the dataset and return ProfileResult.

    Args:
        state: Current pipeline state (must have raw_df_path set).

    Returns:
        Dict with key "profile" containing the ProfileResult,
        or "errors" appended if something went wrong.
    """
    csv_path = state.raw_df_path
    if not csv_path:
        msg = "ProfilerAgent: raw_df_path is empty"
        logger.error(msg)
        return {"errors": state.errors + [msg]}

    logger.info("ProfilerAgent: profiling %s", csv_path)

    try:
        df = pd.read_csv(csv_path)
    except FileNotFoundError:
        msg = f"ProfilerAgent: file not found: {csv_path}"
        logger.error(msg)
        return {"errors": state.errors + [msg]}
    except Exception as exc:
        msg = f"ProfilerAgent: failed to read CSV {csv_path}: {exc}"
        logger.error(msg)
        return {"errors": state.errors + [msg]}

    n_rows, n_cols = len(df), len(df.columns)
    logger.info("ProfilerAgent: %s (%d rows x %d cols)", csv_path, n_rows, n_cols)

    try:
        dtypes = infer_dtypes(df)
        nulls = detect_nulls(df)
        duplicates = detect_duplicates(df)
        outliers = detect_outliers_iqr(df, multiplier=settings.iqr_multiplier)
        correlation = compute_correlation_matrix(df)

        # ── Leakage detection ─────────────────────────────────────
        leakage_warnings: list[dict] = []
        leakage_warnings.extend(detect_id_like_columns(df))
        leakage_warnings.extend(detect_near_constant_columns(df))
        leakage_warnings.extend(detect_near_duplicate_column_pairs(df))

        # Target-dependent checks (safe: returns [] if no target)
        target_column = state.target_column
        if target_column and target_column in df.columns:
            leakage_warnings.extend(detect_target_leakage(df, target_column))
        else:
            logger.debug(
                "LeakageDetector: target-dependent checks skipped (no target column)"
            )

        # ── Health scoring ────────────────────────────────────────
        health = compute_health_score(
            row_count=n_rows,
            column_count=n_cols,
            nulls=nulls,
            duplicates=duplicates,
            outliers=outliers,
            leakage_warnings=leakage_warnings,
        )

        # ── Assemble ProfileResult ────────────────────────────────
        profile = ProfileResult(
            shape=(n_rows, n_cols),
            dtypes=dtypes,
            nulls=nulls,
            duplicates=duplicates,
            outliers=outliers,
            correlation_matrix=correlation,
            leakage_warnings=[LeakageWarning(**w) for w in leakage_warnings],
            health_score=HealthScore(
                overall=health["overall"],
                completeness=health["completeness"],
                duplicate_rate=health["duplicate_rate"],
                outlier_rate=health["outlier_rate"],
                leakage_risk=health["leakage_risk"],
                correlation_quality=health["correlation_quality"],
            ),
        )

        logger.info(
            "ProfilerAgent: completed — %d columns, %d null cols, %d duplicates, "
            "%d cols with outliers, %d leakage warnings, health=%.1f",
            n_cols,
            sum(1 for v in nulls.values() if v["null_count"] > 0),
            duplicates["duplicate_count"],
            len(outliers),
            len(leakage_warnings),
            health["overall"],
        )

        return {"profile": profile}

    except Exception as exc:
        msg = f"ProfilerAgent: profiling failed: {exc}"
        logger.exception(msg)
        return {"errors": state.errors + [msg]}
