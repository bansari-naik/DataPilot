"""ProfilerAgent — LangGraph node that performs full dataset profiling.

Reads the raw CSV file from state.raw_df_path, runs all profiling
functions from core/profiling/, and returns the assembled ProfileResult.
"""

import logging

import pandas as pd

from app.agents.state import PipelineState, ProfileResult
from app.config import settings
from app.core.profiling.correlation import compute_correlation_matrix
from app.core.profiling.dtype_inference import infer_dtypes
from app.core.profiling.duplicate_detector import detect_duplicates
from app.core.profiling.null_detector import detect_nulls
from app.core.profiling.outlier_detector import detect_outliers_iqr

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

        profile = ProfileResult(
            shape=(n_rows, n_cols),
            dtypes=dtypes,
            nulls=nulls,
            duplicates=duplicates,
            outliers=outliers,
            correlation_matrix=correlation,
        )

        logger.info(
            "ProfilerAgent: completed — %d columns, %d null cols, %d duplicates, "
            "%d cols with outliers",
            n_cols,
            sum(1 for v in nulls.values() if v["null_count"] > 0),
            duplicates["duplicate_count"],
            len(outliers),
        )

        return {"profile": profile}

    except Exception as exc:
        msg = f"ProfilerAgent: profiling failed: {exc}"
        logger.exception(msg)
        return {"errors": state.errors + [msg]}
