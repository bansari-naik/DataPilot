"""Column type inference for profiling.

Categorises each column of a DataFrame into one of:
  numeric, categorical, datetime, text, boolean.

Heuristic for object columns:
  - If unique ratio (unique / total) < 0.05 → categorical
  - Otherwise → text
"""

import logging

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

# Columns with unique ratio below this threshold are considered categorical
_CATEGORICAL_UNIQUE_RATIO_THRESHOLD = 0.05


def infer_dtypes(df: pd.DataFrame) -> dict[str, str]:
    """Infer a high-level dtype category for every column.

    Args:
        df: Input DataFrame.

    Returns:
        Mapping of column name → dtype category string:
        "numeric", "categorical", "datetime", "text", "boolean", "unknown".
    """
    if df.empty:
        # 0 rows but may have columns — still infer dtypes from column metadata
        if len(df.columns) == 0:
            logger.debug("infer_dtypes: empty DataFrame (no columns)")
            return {}
        logger.debug(
            "infer_dtypes: DataFrame with %d columns but 0 rows", len(df.columns)
        )
        # Fall through to process columns (df has column metadata even with 0 rows)

    result: dict[str, str] = {}
    n_rows = len(df)

    for col in df.columns:
        series = df[col]
        dtype = _infer_column_type(series, n_rows)
        result[col] = dtype

    logger.debug("infer_dtypes: %s", result)
    return result


def _infer_column_type(series: pd.Series, n_rows: int) -> str:
    """Return the high-level type string for a single column."""
    # 1. Boolean
    if pd.api.types.is_bool_dtype(series):
        return "boolean"

    # 2. Datetime
    if pd.api.types.is_datetime64_any_dtype(series):
        return "datetime"

    # 3. Categorical
    if isinstance(series.dtype, pd.CategoricalDtype):
        return "categorical"

    # 4. Numeric (int or float) — must be checked after categorical/boolean
    if pd.api.types.is_numeric_dtype(series):
        return "numeric"

    # 5. String (pandas StringDtype) — apply heuristic
    if pd.api.types.is_string_dtype(series):
        return _infer_object_column(series, n_rows)

    # 6. Object / legacy string — apply heuristic
    if pd.api.types.is_object_dtype(series):
        return _infer_object_column(series, n_rows)

    # 7. Fallback (sparse, interval, etc.)
    logger.debug("Unrecognised dtype for column '%s': %s", series.name, series.dtype)
    return "unknown"


def _infer_object_column(series: pd.Series, n_rows: int) -> str:
    """Heuristic for object columns: categorical vs text vs datetime."""
    # Drop nulls for unique count
    clean = series.dropna()
    if len(clean) == 0:
        return "text"

    unique_count = clean.nunique()
    unique_ratio = unique_count / len(clean) if len(clean) > 0 else 0.0

    # Try parsing as datetime
    if _is_datetime_like(clean):
        return "datetime"

    # Low cardinality → categorical
    if unique_ratio < _CATEGORICAL_UNIQUE_RATIO_THRESHOLD:
        return "categorical"

    # Check if it looks like a number stored as string
    if _is_numeric_string(clean):
        return "numeric"

    return "text"


def _is_datetime_like(series: pd.Series) -> bool:
    """Check if a string series looks like dates (heuristic)."""
    sample = series.head(100).dropna()
    if len(sample) == 0:
        return False
    try:
        pd.to_datetime(sample, errors="raise")
        return True
    except (ValueError, TypeError):
        return False


def _is_numeric_string(series: pd.Series) -> bool:
    """Check if a non-null string column looks like numbers."""
    sample = series.head(1000).dropna().astype(str)
    if len(sample) == 0:
        return False
    # Check if most values can be cast to float
    numeric_count = sample.apply(lambda x: _is_float(x)).sum()
    return numeric_count / len(sample) > 0.9


def _is_float(s: str) -> bool:
    try:
        float(s)
        return True
    except (ValueError, TypeError):
        return False
