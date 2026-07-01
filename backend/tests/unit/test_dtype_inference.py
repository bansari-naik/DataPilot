"""Unit tests for dtype_inference.py"""

import pandas as pd
import pytest

from app.core.profiling.dtype_inference import infer_dtypes


class TestInferDtypes:
    def test_infer_dtypes_numeric(self):
        df = pd.DataFrame({"a": [1, 2, 3], "b": [1.0, 2.5, 3.0]})
        result = infer_dtypes(df)
        assert result["a"] == "numeric"
        assert result["b"] == "numeric"

    def test_infer_dtypes_categorical(self):
        # pandas Categorical
        df = pd.DataFrame({"a": pd.Categorical(["x", "y", "z", "x", "y"])})
        result = infer_dtypes(df)
        assert result["a"] == "categorical"

    def test_infer_dtypes_datetime(self):
        df = pd.DataFrame({"a": pd.to_datetime(["2021-01-01", "2021-01-02"])})
        result = infer_dtypes(df)
        assert result["a"] == "datetime"

    def test_infer_dtypes_boolean(self):
        df = pd.DataFrame({"a": [True, False, True]})
        result = infer_dtypes(df)
        assert result["a"] == "boolean"

    def test_infer_dtypes_text(self):
        df = pd.DataFrame({"a": ["hello", "world", "foo", "bar", "baz"]})
        result = infer_dtypes(df)
        assert result["a"] == "text"

    def test_infer_dtypes_empty_df(self):
        df = pd.DataFrame()
        result = infer_dtypes(df)
        assert result == {}

    def test_infer_dtypes_mixed(self):
        df = pd.DataFrame(
            {
                "num": [1, 2, 3],
                "cat": pd.Categorical(["a", "b", "c"]),
                "txt": ["hello", "world", "test"],
                "bool": [True, False, True],
                "date": pd.to_datetime(["2021-01-01", "2021-01-02", "2021-01-03"]),
            }
        )
        result = infer_dtypes(df)
        assert result["num"] == "numeric"
        assert result["cat"] == "categorical"
        assert result["txt"] == "text"
        assert result["bool"] == "boolean"
        assert result["date"] == "datetime"

    def test_infer_dtypes_low_cardinality_string_as_categorical(self):
        # Many rows but few unique strings -> should be categorical
        df = pd.DataFrame({"a": ["type_a"] * 50 + ["type_b"] * 50})
        result = infer_dtypes(df)
        # unique_ratio = 2/100 = 0.02 < 0.05 -> categorical
        assert result["a"] == "categorical"
