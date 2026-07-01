"""Duplicate row detection for profiling.

Detects full-row duplicates and returns counts + row indices.
"""

import logging

import pandas as pd

logger = logging.getLogger(__name__)


def detect_duplicates(df: pd.DataFrame) -> dict:
    """Detect fully duplicated rows.

    Args:
        df: Input DataFrame.

    Returns:
        {
            "duplicate_count": int,       // number of duplicate rows
            "duplicate_rows": list[int],   // 0-based indices of duplicate rows
            "total_rows": int              // total row count for context
        }
    """
    if df.empty:
        logger.debug("detect_duplicates: empty DataFrame")
        return {"duplicate_count": 0, "duplicate_rows": [], "total_rows": 0}

    n_rows = len(df)
    duplicate_mask = df.duplicated(keep="first")
    duplicate_indices = df.index[duplicate_mask].tolist()

    # Convert numpy ints to plain ints for JSON serialization
    duplicate_rows = [int(i) for i in duplicate_indices]

    result = {
        "duplicate_count": len(duplicate_rows),
        "duplicate_rows": duplicate_rows,
        "total_rows": n_rows,
    }

    logger.debug(
        "detect_duplicates: %d duplicates out of %d rows",
        result["duplicate_count"],
        n_rows,
    )
    return result
