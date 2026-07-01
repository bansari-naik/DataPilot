"""Unit tests for null_detector.py"""

import pandas as pd
import pytest

from app.core.profiling.null_detector import detect_nulls


class TestDetectNulls:
    def test_no_nulls(self):
        df = pd.DataFrame({"a": [1, 2, 3], "b": [4, 5, 6]})
        result = detect_nulls(df)
        assert result["a"]["null_count"] == 0
        assert result["a"]["null_pct"] == 0.0
        assert result["b"]["null_count"] == 0

    def test_all_nulls(self):
        df = pd.DataFrame({"a": [None, None, None]})
        result = detect_nulls(df)
        assert result["a"]["null_count"] == 3
        assert result["a"]["null_pct"] == 100.0

    def test_partial_nulls(self):
        df = pd.DataFrame({"a": [1, None, 3, None, 5]})
        result = detect_nulls(df)
        assert result["a"]["null_count"] == 2
        assert result["a"]["null_pct"] == 40.0

    def test_no_columns(self):
        df = pd.DataFrame()
        result = detect_nulls(df)
        assert result == {}

    def test_multiple_columns(self):
        df = pd.DataFrame(
            {
                "a": [1, None, 3],
                "b": [None, None, None],
                "c": [1, 2, 3],
            }
        )
        result = detect_nulls(df)
        assert result["a"]["null_count"] == 1
        assert result["b"]["null_count"] == 3
        assert result["b"]["null_pct"] == 100.0
        assert result["c"]["null_count"] == 0
