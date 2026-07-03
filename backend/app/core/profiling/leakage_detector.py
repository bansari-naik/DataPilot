"""Data leakage detection functions for dataset profiling.

All functions are pure pandas/numpy operations — no LLM, no external deps.
Each returns a list of warning dicts with consistent schema.

Detection types:
  - ID-like columns (name heuristics + all-unique check)
  - Near-constant columns (single value dominates)
  - Near-duplicate column pairs (high correlation / value overlap)
  - Target leakage (high correlation with target column)
  - Target duplication (same unique values as target column)
"""

import logging

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

# ── Heuristic substrings for ID-like column names ──
_ID_KEYWORDS = {"id", "key", "uuid", "hash", "code", "pk", "primarykey"}


def detect_id_like_columns(df: pd.DataFrame) -> list[dict]:
    """Identify columns that look like ID / primary keys.

    Heuristic (both checks are done):
      1. Column name (lowercased) contains any keyword in _ID_KEYWORDS.
      2. Column has all unique values AND is integer or string type.

    Returns:
        list of dicts: [{column, reason, warning_type="id_like", score}]
    """
    warnings: list[dict] = []
    for col in df.columns:
        col_lower = col.lower()
        reasons = []

        # Check 1: name heuristic
        name_flagged = any(kw in col_lower for kw in _ID_KEYWORDS)
        if name_flagged:
            reasons.append(f"Column name '{col}' contains an ID-like keyword")

        # Check 2: all unique heuristic (only for int / object / string columns)
        n_total = len(df)
        if n_total > 1:
            n_unique = df[col].nunique(dropna=False)
            is_all_unique = n_unique == n_total
            dtype = df[col].dtype
            is_relevant_dtype = (
                pd.api.types.is_integer_dtype(dtype)
                or pd.api.types.is_object_dtype(dtype)
                or pd.api.types.is_string_dtype(dtype)
            )
            if is_all_unique and is_relevant_dtype:
                reasons.append(
                    f"All {n_total} values are unique — likely an identifier"
                )

        if reasons:
            warnings.append(
                {
                    "column": col,
                    "warning_type": "id_like",
                    "detail": "; ".join(reasons),
                    "score": 0.7 if name_flagged else 0.5,
                }
            )

    if warnings:
        logger.debug("LeakageDetector: found %d ID-like column(s)", len(warnings))
    return warnings


def detect_near_constant_columns(
    df: pd.DataFrame, threshold: float = 0.95
) -> list[dict]:
    """Detect columns where a single value dominates >= threshold of rows.

    Args:
        df: Input DataFrame.
        threshold: Prevalence threshold (default 0.95 = 95%).

    Returns:
        list of dicts: [{column, dominant_value, prevalence_pct, warning_type,
                         score}]
    """
    warnings: list[dict] = []
    for col in df.columns:
        if df[col].nunique(dropna=False) <= 1:
            # Truly constant column
            val = df[col].iloc[0] if len(df) > 0 else None
            warnings.append(
                {
                    "column": col,
                    "warning_type": "near_constant",
                    "detail": f"Column '{col}' is constant: all rows have value {val!r}",
                    "score": 1.0,
                    "dominant_value": str(val) if val is not None else "None",
                    "prevalence_pct": 100.0,
                }
            )
            continue

        # Skip ID-like columns (already flagged)
        col_lower = col.lower()
        if any(kw in col_lower for kw in _ID_KEYWORDS):
            continue

        # Check top-value prevalence
        value_counts = df[col].value_counts(normalize=True, dropna=False)
        top_val = value_counts.index[0]
        top_pct = float(value_counts.iloc[0]) * 100

        if top_pct >= threshold * 100:
            warnings.append(
                {
                    "column": col,
                    "warning_type": "near_constant",
                    "detail": (
                        f"Value '{top_val}' appears in {top_pct:.1f}% of rows "
                        f"(threshold: {threshold * 100:.0f}%)"
                    ),
                    "score": round(min(1.0, top_pct / 100.0), 2),
                    "dominant_value": str(top_val),
                    "prevalence_pct": round(top_pct, 1),
                }
            )

    if warnings:
        logger.debug("LeakageDetector: found %d near-constant column(s)", len(warnings))
    return warnings


def detect_near_duplicate_column_pairs(
    df: pd.DataFrame, threshold: float = 0.95
) -> list[dict]:
    """Find column pairs that are near-duplicates of each other.

    For numeric columns: uses Pearson correlation >= threshold.
    For categorical / object / boolean columns: uses value-overlap ratio.
    Mixed-type pairs are skipped.

    To avoid O(n²) blowup on wide datasets, skips if >300 columns.

    Args:
        df: Input DataFrame.
        threshold: Similarity threshold (default 0.95).

    Returns:
        list of dicts: [{col_1, col_2, similarity, metric, warning_type,
                         score}]
    """
    n_cols = len(df.columns)
    if n_cols > 300:
        logger.warning(
            "LeakageDetector: skipping near-duplicate column check "
            "(%d columns exceeds limit of 300)",
            n_cols,
        )
        return []

    warnings: list[dict] = []
    cols = list(df.columns)
    n_rows = len(df)

    # Partition columns by broad dtype category
    numeric_cols = [c for c in cols if pd.api.types.is_numeric_dtype(df[c].dtype)]
    cat_cols = [c for c in cols if not pd.api.types.is_numeric_dtype(df[c].dtype)]

    # Numeric-numeric pairs: Pearson correlation
    for i in range(len(numeric_cols)):
        for j in range(i + 1, len(numeric_cols)):
            c1, c2 = numeric_cols[i], numeric_cols[j]
            corr = df[[c1, c2]].corr(method="pearson").iloc[0, 1]
            if not pd.isna(corr) and abs(corr) >= threshold:
                warnings.append(
                    {
                        "col_1": c1,
                        "col_2": c2,
                        "similarity": round(abs(corr), 4),
                        "metric": "pearson_correlation",
                        "warning_type": "near_duplicate_column",
                        "score": round(abs(corr), 2),
                        "detail": (
                            f"Columns '{c1}' and '{c2}' have Pearson correlation "
                            f"of {corr:.4f} (|r| >= {threshold})"
                        ),
                    }
                )

    # Categorical-categorical pairs: value-overlap ratio
    for i in range(len(cat_cols)):
        for j in range(i + 1, len(cat_cols)):
            c1, c2 = cat_cols[i], cat_cols[j]
            if n_rows == 0:
                continue
            # Count rows where both values are equal (including both NaN)
            match_mask = (
                df[c1].astype(str).fillna("__NULL__").values
                == df[c2].astype(str).fillna("__NULL__").values
            )
            overlap = float(match_mask.sum()) / n_rows
            if overlap >= threshold:
                warnings.append(
                    {
                        "col_1": c1,
                        "col_2": c2,
                        "similarity": round(overlap, 4),
                        "metric": "value_overlap",
                        "warning_type": "near_duplicate_column",
                        "score": round(overlap, 2),
                        "detail": (
                            f"Columns '{c1}' and '{c2}' have {overlap:.1%} "
                            f"value overlap"
                        ),
                    }
                )

    if warnings:
        logger.debug(
            "LeakageDetector: found %d near-duplicate column pair(s)",
            len(warnings),
        )
    return warnings


def detect_target_leakage(df: pd.DataFrame, target_column: str) -> list[dict]:
    """Check for columns that might leak information about the target.

    Two checks:
      1. High target correlation: numeric column with |Pearson r| > 0.95
         against the target (numeric target only).
      2. Target duplication: calls detect_target_duplication internally.

    Args:
        df: Input DataFrame.
        target_column: Name of the target column. If empty or not in df,
                       returns [].

    Returns:
        list of dicts: [{column, target_column, risk_type, score, detail,
                         warning_type}]
    """
    if not target_column or target_column not in df.columns:
        return []

    warnings: list[dict] = []
    target = df[target_column]

    # Only do high-correlation check if target is numeric
    if pd.api.types.is_numeric_dtype(target.dtype):
        for col in df.columns:
            if col == target_column:
                continue
            if not pd.api.types.is_numeric_dtype(df[col].dtype):
                continue
            corr = df[[col, target_column]].corr(method="pearson").iloc[0, 1]
            if not pd.isna(corr) and abs(corr) > 0.95:
                warnings.append(
                    {
                        "column": col,
                        "target_column": target_column,
                        "risk_type": "high_target_correlation",
                        "warning_type": "target_leakage",
                        "score": round(abs(corr), 2),
                        "detail": (
                            f"Column '{col}' has Pearson correlation of {corr:.4f} "
                            f"with target '{target_column}' (|r| > 0.95) — "
                            f"possible target leakage"
                        ),
                    }
                )

    # Check for target duplication
    dup_warnings = detect_target_duplication(df, target_column)
    warnings.extend(dup_warnings)

    if warnings:
        logger.debug(
            "LeakageDetector: found %d target leakage warning(s)", len(warnings)
        )
    return warnings


def detect_target_duplication(df: pd.DataFrame, target_column: str) -> list[dict]:
    """Check if any other column has the same unique values as the target.

    Compares sorted unique values (as strings) for exact match.

    Args:
        df: Input DataFrame.
        target_column: Name of the target column.

    Returns:
        list of dicts: [{column, target_column, risk_type="target_duplication",
                         score, detail, warning_type}]
    """
    if not target_column or target_column not in df.columns:
        return []

    warnings: list[dict] = []
    target_unique = sorted(str(v) for v in df[target_column].unique() if pd.notna(v))

    if not target_unique:
        return warnings

    for col in df.columns:
        if col == target_column:
            continue
        col_unique = sorted(str(v) for v in df[col].unique() if pd.notna(v))
        if not col_unique:
            continue

        # Check if sets are identical
        if set(target_unique) == set(col_unique):
            warnings.append(
                {
                    "column": col,
                    "target_column": target_column,
                    "risk_type": "target_duplication",
                    "warning_type": "target_duplication",
                    "score": 1.0,
                    "detail": (
                        f"Column '{col}' has the same set of unique values as "
                        f"target '{target_column}' — possible duplicate target"
                    ),
                }
            )

    if warnings:
        logger.debug(
            "LeakageDetector: found %d target duplication warning(s)",
            len(warnings),
        )
    return warnings
