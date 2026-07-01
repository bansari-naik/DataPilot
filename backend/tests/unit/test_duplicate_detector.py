"""Unit tests for duplicate_detector.py"""

import pandas as pd
import pytest

from app.core.profiling.duplicate_detector import detect_duplicates


class TestDetectDuplicates:
    def test_no_duplicates(self):
        df = pd.DataFrame({"a": [1, 2, 3], "b": [4, 5, 6]})
        result = detect_duplicates(df)
        assert result["duplicate_count"] == 0
        assert result["duplicate_rows"] == []

    def test_some_duplicates(self):
        df = pd.DataFrame({"a": [1, 2, 1, 3, 2], "b": [10, 20, 10, 30, 20]})
        result = detect_duplicates(df)
        assert result["duplicate_count"] == 2
        assert 2 in result["duplicate_rows"]  # row 2 is dup of row 0
        assert 4 in result["duplicate_rows"]  # row 4 is dup of row 1

    def test_all_duplicates(self):
        df = pd.DataFrame({"a": [1, 1, 1], "b": [2, 2, 2]})
        result = detect_duplicates(df)
        assert result["duplicate_count"] == 2
        assert result["duplicate_rows"] == [1, 2]

    def test_single_row(self):
        df = pd.DataFrame({"a": [1], "b": [2]})
        result = detect_duplicates(df)
        assert result["duplicate_count"] == 0
        assert result["duplicate_rows"] == []

    def test_empty_df(self):
        df = pd.DataFrame()
        result = detect_duplicates(df)
        assert result["duplicate_count"] == 0
        assert result["total_rows"] == 0
