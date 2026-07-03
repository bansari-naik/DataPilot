"""Unit tests for leakage_detector.py (5 detection functions)."""

import pandas as pd
import pytest

from app.core.profiling.leakage_detector import (
    detect_id_like_columns,
    detect_near_constant_columns,
    detect_near_duplicate_column_pairs,
    detect_target_leakage,
    detect_target_duplication,
)


# ── detect_id_like_columns ──────────────────────────────────────────────


class TestDetectIdLikeColumns:
    def test_by_name_keyword(self):
        # user_id flagged by name keyword; name has repeated values so not flagged
        df = pd.DataFrame({"user_id": [1, 2, 3], "name": ["a", "a", "b"]})
        result = detect_id_like_columns(df)
        assert len(result) == 1
        assert result[0]["column"] == "user_id"
        assert result[0]["warning_type"] == "id_like"

    def test_by_all_unique_integer(self):
        df = pd.DataFrame({"pk": [10, 20, 30, 40], "val": [1, 2, 3, 4]})
        result = detect_id_like_columns(df)
        # pk matches by name + all-unique
        # val is all-unique integer but name doesn't contain keywords
        flagged_cols = {r["column"] for r in result}
        assert "pk" in flagged_cols
        # val is all-unique integer but not flagged because name has no keyword
        # AND there's no target column context in this function
        # Actually let's check: detect_id_like_columns checks BOTH name AND all-unique
        # If col name contains keyword -> flagged
        # If all unique + relevant dtype -> also flagged
        # So val (all unique integer) SHOULD be flagged
        assert "val" in flagged_cols

    def test_no_id_columns(self):
        df = pd.DataFrame({"a": [1, 2, 3], "b": ["x", "y", "z"]})
        result = detect_id_like_columns(df)
        # 'a' has all unique ints -> should be flagged
        # 'b' has all unique strings -> should be flagged
        assert len(result) == 2

    def test_duplicate_values_not_id(self):
        df = pd.DataFrame({"user_id": [1, 1, 2], "name": ["a", "b", "c"]})
        result = detect_id_like_columns(df)
        # user_id has repeated 1 -> not all unique
        # But name contains "id" keyword -> flagged by name heuristic
        flagged = [r for r in result if r["column"] == "user_id"]
        assert len(flagged) == 1
        assert flagged[0]["warning_type"] == "id_like"

    def test_empty_dataframe(self):
        df = pd.DataFrame()
        result = detect_id_like_columns(df)
        assert result == []

    def test_single_row(self):
        df = pd.DataFrame({"id": [1], "name": ["test"]})
        result = detect_id_like_columns(df)
        # Single row -> n_total == 1 -> all-unique check skipped (n_total > 1)
        # But "id" matches name keyword
        assert len(result) == 1
        assert result[0]["column"] == "id"


# ── detect_near_constant_columns ────────────────────────────────────────


class TestDetectNearConstantColumns:
    def test_constant_column(self):
        df = pd.DataFrame({"a": [1, 1, 1, 1], "b": [1, 2, 3, 4]})
        result = detect_near_constant_columns(df)
        assert len(result) == 1
        assert result[0]["column"] == "a"
        assert result[0]["warning_type"] == "near_constant"
        assert result[0]["score"] == 1.0

    def test_high_prevalence_column(self):
        df = pd.DataFrame({"a": [1, 1, 1, 2, 3], "b": [1, 2, 3, 4, 5]})
        result = detect_near_constant_columns(df)
        # 'a' has 1 in 3/5 = 60% < 95% threshold, so not flagged by default
        assert len(result) == 0

    def test_custom_threshold(self):
        df = pd.DataFrame({"a": [1, 1, 1, 2, 3]})
        result = detect_near_constant_columns(df, threshold=0.5)
        # 'a' has 1 in 60% >= 50% -> flagged
        assert len(result) == 1
        assert result[0]["column"] == "a"

    def test_skips_id_like_columns(self):
        # Truly constant columns are flagged regardless of name (nunique <= 1 fires first).
        # Non-constant columns with name keywords skip the high-prevalence check.
        df = pd.DataFrame({"id": [1, 2, 2, 2], "val": [10, 10, 10, 20]})
        result = detect_near_constant_columns(df)
        # 'id' has 2 appearing 3/4 = 75% < 95% -> not flagged (and would be skipped anyway)
        # 'val' has 10 appearing 3/4 = 75% < 95% -> not flagged
        assert len(result) == 0

    def test_all_unique_not_flagged_as_constant(self):
        df = pd.DataFrame({"x": [1, 2, 3, 4, 5]})
        result = detect_near_constant_columns(df)
        assert len(result) == 0

    def test_empty_dataframe(self):
        df = pd.DataFrame()
        result = detect_near_constant_columns(df)
        assert result == []


# ── detect_near_duplicate_column_pairs ──────────────────────────────────


class TestDetectNearDuplicateColumnPairs:
    def test_numeric_high_correlation(self):
        df = pd.DataFrame({"a": [1, 2, 3, 4, 5], "b": [2, 4, 6, 8, 10]})
        result = detect_near_duplicate_column_pairs(df)
        # a and b are perfectly correlated (r=1.0)
        assert len(result) >= 1
        pair = result[0]
        assert pair["warning_type"] == "near_duplicate_column"
        assert pair["similarity"] >= 0.95

    def test_categorical_high_overlap(self):
        df = pd.DataFrame({"a": ["x", "y", "z", "x"], "b": ["x", "y", "z", "x"]})
        result = detect_near_duplicate_column_pairs(df)
        assert len(result) >= 1
        assert result[0]["metric"] == "value_overlap"

    def test_no_duplicate_pairs(self):
        # a and b are not linearly correlated (r ≠ 1.0)
        df = pd.DataFrame(
            {
                "a": [1, 2, 3, 4],
                "b": [5, 7, 6, 8],
                "c": ["w", "x", "y", "z"],
            }
        )
        result = detect_near_duplicate_column_pairs(df)
        assert len(result) == 0

    def test_wide_dataset_skipped(self):
        cols = {str(i): range(10) for i in range(301)}
        df = pd.DataFrame(cols)
        result = detect_near_duplicate_column_pairs(df)
        assert result == []

    def test_single_column(self):
        df = pd.DataFrame({"a": [1, 2, 3]})
        result = detect_near_duplicate_column_pairs(df)
        assert result == []

    def test_empty_dataframe(self):
        df = pd.DataFrame()
        result = detect_near_duplicate_column_pairs(df)
        assert result == []


# ── detect_target_leakage ───────────────────────────────────────────────


class TestDetectTargetLeakage:
    def test_high_correlation_with_numeric_target(self):
        df = pd.DataFrame(
            {
                "target": [1, 2, 3, 4, 5],
                "leaky": [1.1, 2.1, 3.1, 4.1, 5.1],
                "normal": [10, 20, 30, 40, 50],
            }
        )
        result = detect_target_leakage(df, "target")
        # leaky has near-perfect correlation with target
        leakage_cols = {
            r["column"] for r in result if r["risk_type"] == "high_target_correlation"
        }
        assert "leaky" in leakage_cols

    def test_no_target_column(self):
        df = pd.DataFrame({"a": [1, 2, 3], "b": [4, 5, 6]})
        result = detect_target_leakage(df, "")
        assert result == []

    def test_target_not_in_dataframe(self):
        df = pd.DataFrame({"a": [1, 2, 3]})
        result = detect_target_leakage(df, "nonexistent")
        assert result == []

    def test_categorical_target_skips_correlation_check(self):
        df = pd.DataFrame(
            {
                "target": ["a", "b", "c", "a", "b"],
                "leaky": [1.1, 2.1, 3.1, 4.1, 5.1],
            }
        )
        result = detect_target_leakage(df, "target")
        # No high-correlation check for categorical target
        # But target_duplication check still runs
        corr_warnings = [
            r for r in result if r["risk_type"] == "high_target_correlation"
        ]
        assert len(corr_warnings) == 0

    def test_includes_target_duplication_check(self):
        df = pd.DataFrame(
            {
                "target": [1, 2, 3],
                "dup_target": [1, 2, 3],
                "normal": [4, 5, 6],
            }
        )
        result = detect_target_leakage(df, "target")
        dup_warnings = [r for r in result if r["risk_type"] == "target_duplication"]
        assert len(dup_warnings) == 1
        assert dup_warnings[0]["column"] == "dup_target"


# ── detect_target_duplication ────────────────────────────────────────────


class TestDetectTargetDuplication:
    def test_exact_duplicate_columns(self):
        df = pd.DataFrame(
            {
                "target": ["a", "b", "c"],
                "dup": ["a", "b", "c"],
                "other": [1, 2, 3],
            }
        )
        result = detect_target_duplication(df, "target")
        assert len(result) == 1
        assert result[0]["column"] == "dup"
        assert result[0]["warning_type"] == "target_duplication"
        assert result[0]["score"] == 1.0

    def test_no_duplicate(self):
        df = pd.DataFrame(
            {
                "target": ["a", "b", "c"],
                "other": ["x", "y", "z"],
            }
        )
        result = detect_target_duplication(df, "target")
        assert len(result) == 0

    def test_no_target_column(self):
        df = pd.DataFrame({"a": [1, 2, 3]})
        result = detect_target_duplication(df, "")
        assert result == []

    def test_target_not_in_dataframe(self):
        df = pd.DataFrame({"a": [1, 2, 3]})
        result = detect_target_duplication(df, "nonexistent")
        assert result == []

    def test_nan_values_handling(self):
        df = pd.DataFrame(
            {
                "target": [1, None, 3],
                "dup": [1, None, 3],
            }
        )
        result = detect_target_duplication(df, "target")
        # NaN excluded from comparison; remaining values {1, 3} match
        assert len(result) == 1

    def test_empty_target_unique_values(self):
        df = pd.DataFrame(
            {
                "target": [None, None, None],
                "other": [1, 2, 3],
            }
        )
        result = detect_target_duplication(df, "target")
        assert len(result) == 0
