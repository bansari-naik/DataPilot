"""Outlier detection using the Interquartile Range (IQR) method.

Applies the standard 1.5 × IQR rule on numeric columns.
Configurable multiplier (default 1.5).
"""

import logging

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


def detect_outliers_iqr(
    df: pd.DataFrame,
    multiplier: float = 1.5,
) -> dict[str, dict]:
    """Detect outliers in numeric columns using the IQR rule.

    Args:
        df: Input DataFrame.
        multiplier: IQR multiplier (default 1.5; use 3.0 for extreme outliers).

    Returns:
        Nested dict keyed by numeric column name:
        {
            "column_name": {
                "lower_bound": float,
                "upper_bound": float,
                "outlier_count": int,
                "outlier_indices": list[int],
                "column_dtype": str
            },
            ...
        }
    """
    if df.empty:
        logger.debug("detect_outliers_iqr: empty DataFrame")
        return {}

    result: dict[str, dict] = {}

    for col in df.columns:
        if not pd.api.types.is_numeric_dtype(df[col]):
            continue
        # Skip boolean columns (numeric=True but subtraction fails)
        if pd.api.types.is_bool_dtype(df[col]):
            continue

        series = df[col].dropna()
        if len(series) < 4:  # IQR is unreliable with <4 values
            continue

        q1 = series.quantile(0.25)
        q3 = series.quantile(0.75)
        iqr = q3 - q1

        lower = q1 - multiplier * iqr
        upper = q3 + multiplier * iqr

        outlier_mask = (series < lower) | (series > upper)
        outlier_indices = series.index[outlier_mask].tolist()

        # Convert numpy ints to plain ints
        outlier_rows = [int(i) for i in outlier_indices]

        result[col] = {
            "lower_bound": round(float(lower), 6),
            "upper_bound": round(float(upper), 6),
            "outlier_count": len(outlier_rows),
            "outlier_indices": outlier_rows,
            "column_dtype": str(df[col].dtype),
        }

    logger.debug(
        "detect_outliers_iqr: %d numeric columns checked, %d with outliers",
        len(result),
        sum(1 for v in result.values() if v["outlier_count"] > 0),
    )
    return result
