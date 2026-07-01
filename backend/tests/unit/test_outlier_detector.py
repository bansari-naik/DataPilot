"""Unit tests for outlier_detector.py"""

import pandas as pd
import pytest

from app.core.profiling.outlier_detector import detect_outliers_iqr


class TestDetectOutliersIQR:
    def test_known_iqr_bounds(self):
        # Simple dataset: 1, 2, 3, 4, 5, 6, 7, 8, 9, 100
        # Q1=2.75, Q3=8.25, IQR=5.5
        # lower = 2.75 - 1.5*5.5 = -5.5
        # upper = 8.25 + 1.5*5.5 = 16.5
        # 100 is an outlier
        df = pd.DataFrame({"x": [1, 2, 3, 4, 5, 6, 7, 8, 9, 100]})
        result = detect_outliers_iqr(df)
        assert "x" in result
        assert result["x"]["outlier_count"] == 1
        assert 9 in result["x"]["outlier_indices"]  # index 9 = value 100

    def test_constant_column(self):
        df = pd.DataFrame({"x": [5.0, 5.0, 5.0, 5.0, 5.0]})
        result = detect_outliers_iqr(df)
        # IQR = 0, so bounds are 0, no outliers should be detected
        assert "x" in result
        assert result["x"]["outlier_count"] == 0

    def test_no_outliers(self):
        df = pd.DataFrame({"x": [1, 2, 3, 4, 5]})
        result = detect_outliers_iqr(df)
        assert "x" in result
        assert result["x"]["outlier_count"] == 0

    def test_non_numeric_ignored(self):
        df = pd.DataFrame(
            {
                "num": [1, 2, 3, 100, 5],
                "txt": ["a", "b", "c", "d", "e"],
                "cat": pd.Categorical(["x", "y", "z", "x", "y"]),
            }
        )
        result = detect_outliers_iqr(df)
        assert "num" in result
        assert "txt" not in result
        assert "cat" not in result

    def test_boolean_ignored(self):
        df = pd.DataFrame(
            {
                "num": [1, 2, 3, 100, 5],
                "bool": [True, False, True, False, True],
            }
        )
        result = detect_outliers_iqr(df)
        assert "num" in result
        assert "bool" not in result

    def test_few_rows_skipped(self):
        df = pd.DataFrame({"x": [1, 2, 3]})
        result = detect_outliers_iqr(df)
        assert result == {}

    def test_empty_df(self):
        df = pd.DataFrame()
        result = detect_outliers_iqr(df)
        assert result == {}

    def test_custom_multiplier(self):
        # With multiplier=3.0, fewer outliers should be detected
        df = pd.DataFrame({"x": [1, 2, 3, 4, 5, 6, 7, 8, 9, 100]})
        result_default = detect_outliers_iqr(df, multiplier=1.5)
        result_strict = detect_outliers_iqr(df, multiplier=3.0)
        assert (
            result_default["x"]["outlier_count"] >= result_strict["x"]["outlier_count"]
        )
