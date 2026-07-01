"""Missing value detection for profiling.

Computes null count and percentage per column.
"""

import logging

import pandas as pd

logger = logging.getLogger(__name__)


def detect_nulls(df: pd.DataFrame) -> dict[str, dict]:
    """Detect missing values in every column.

    Args:
        df: Input DataFrame.

    Returns:
        Nested dict keyed by column name:
        {
            "column_name": {
                "null_count": int,
                "null_pct": float   // percentage (0.0–100.0)
            },
            ...
        }
    """
    if df.empty:
        logger.debug("detect_nulls: empty DataFrame")
        return {}

    result: dict[str, dict] = {}
    n_rows = len(df)

    for col in df.columns:
        null_count = int(df[col].isna().sum())
        null_pct = round((null_count / n_rows) * 100.0, 2) if n_rows > 0 else 0.0
        result[col] = {
            "null_count": null_count,
            "null_pct": null_pct,
        }

    logger.debug("detect_nulls: %d columns analysed", len(result))
    return result
