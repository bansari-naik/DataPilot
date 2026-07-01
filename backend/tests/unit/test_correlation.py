"""Unit tests for correlation.py"""

import pandas as pd
import pytest

from app.core.profiling.correlation import compute_correlation_matrix


class TestComputeCorrelationMatrix:
    def test_perfect_positive(self):
        df = pd.DataFrame({"x": [1, 2, 3, 4, 5], "y": [2, 4, 6, 8, 10]})
        result = compute_correlation_matrix(df)
        assert result is not None
        assert result["x"]["y"] == pytest.approx(1.0, abs=0.001)

    def test_perfect_negative(self):
        df = pd.DataFrame({"x": [1, 2, 3, 4, 5], "y": [5, 4, 3, 2, 1]})
        result = compute_correlation_matrix(df)
        assert result is not None
        assert result["x"]["y"] == pytest.approx(-1.0, abs=0.001)

    def test_no_correlation(self):
        # Random-ish data that should have near-zero correlation
        df = pd.DataFrame({"x": [1, 2, 3, 4, 5], "y": [5, 1, 4, 2, 3]})
        result = compute_correlation_matrix(df)
        assert result is not None
        assert abs(result["x"]["y"]) < 0.5  # weak correlation

    def test_single_column(self):
        df = pd.DataFrame({"x": [1, 2, 3]})
        result = compute_correlation_matrix(df)
        assert result is None

    def test_non_numeric_ignored(self):
        df = pd.DataFrame(
            {
                "num_a": [1, 2, 3],
                "num_b": [4, 5, 6],
                "txt": ["a", "b", "c"],
                "cat": pd.Categorical(["x", "y", "z"]),
            }
        )
        result = compute_correlation_matrix(df)
        assert result is not None
        assert "txt" not in result
        assert "cat" not in result
        assert "num_a" in result
        assert "num_b" in result

    def test_diagonal_is_one(self):
        df = pd.DataFrame({"x": [1, 2, 3], "y": [4, 5, 6]})
        result = compute_correlation_matrix(df)
        assert result["x"]["x"] == pytest.approx(1.0, abs=0.001)
        assert result["y"]["y"] == pytest.approx(1.0, abs=0.001)

    def test_empty_df(self):
        df = pd.DataFrame()
        result = compute_correlation_matrix(df)
        assert result is None

    def test_spearman_method(self):
        df = pd.DataFrame({"x": [1, 2, 3, 4, 5], "y": [5, 4, 3, 2, 1]})
        result = compute_correlation_matrix(df, method="spearman")
        assert result is not None
        assert result["x"]["y"] == pytest.approx(-1.0, abs=0.001)

    def test_invalid_method(self):
        df = pd.DataFrame({"x": [1, 2], "y": [3, 4]})
        with pytest.raises(ValueError):
            compute_correlation_matrix(df, method="invalid")
