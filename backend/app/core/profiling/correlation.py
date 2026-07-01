"""Correlation matrix computation for profiling.

Computes pairwise correlation between numeric columns.
Supports Pearson (default), Spearman, and Kendall methods.
"""

import logging

import pandas as pd

logger = logging.getLogger(__name__)

_VALID_METHODS = {"pearson", "spearman", "kendall"}


def compute_correlation_matrix(
    df: pd.DataFrame,
    method: str = "pearson",
) -> dict[str, dict[str, float]] | None:
    """Compute correlation matrix for numeric columns.

    Args:
        df: Input DataFrame.
        method: Correlation method — "pearson" (default), "spearman", "kendall".

    Returns:
        Nested dict: {col_a: {col_b: correlation_value, ...}, ...}
        Returns None if there are fewer than 2 numeric columns.
    """
    if method not in _VALID_METHODS:
        raise ValueError(
            f"Unsupported correlation method '{method}'. "
            f"Choose from: {', '.join(sorted(_VALID_METHODS))}"
        )

    # Select only numeric columns
    numeric_df = df.select_dtypes(include=["number"])

    if numeric_df.shape[1] < 2:
        logger.debug("compute_correlation_matrix: <2 numeric columns, skipping")
        return None

    if numeric_df.shape[0] < 2:
        logger.debug("compute_correlation_matrix: <2 rows, skipping")
        return None

    corr = numeric_df.corr(method=method)

    # Convert to JSON-serializable nested dict with rounded values
    result: dict[str, dict[str, float]] = {}
    for col_a in corr.columns:
        result[col_a] = {}
        for col_b in corr.columns:
            val = corr.loc[col_a, col_b]
            # Handle NaN (e.g., constant column)
            result[col_a][col_b] = round(float(val), 6) if pd.notna(val) else None

    logger.debug(
        "compute_correlation_matrix: %dx%d matrix computed (method=%s)",
        len(result),
        len(result),
        method,
    )
    return result
