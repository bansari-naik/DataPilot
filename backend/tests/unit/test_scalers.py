"""Unit tests for scaler classes (StandardScaler, MinMaxScaler, RobustScaler)."""

import pandas as pd
import pytest

from app.core.preprocessing.scalers import MinMaxScaler, RobustScaler, StandardScaler


class TestStandardScaler:
    def test_standard_scaler(self):
        col = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0], name="x")
        scaler = StandardScaler()
        scaler.fit(col)
        result = scaler.transform(col)
        assert abs(result.mean()) < 1e-10  # mean ≈ 0
        # sklearn uses population std (ddof=0), so check with that
        assert abs(result.std(ddof=0) - 1.0) < 1e-6  # std ≈ 1

    def test_standard_scaler_get_params(self):
        col = pd.Series([1.0, 2.0, 3.0], name="x")
        scaler = StandardScaler()
        scaler.fit(col)
        params = scaler.get_params()
        assert "mean" in params
        assert "std" in params

    def test_constant_column(self):
        col = pd.Series([5.0, 5.0, 5.0], name="x")
        scaler = StandardScaler()
        scaler.fit(col)
        result = scaler.transform(col)
        assert all(v == 0.0 for v in result)  # constant → all zeros


class TestMinMaxScaler:
    def test_minmax_scaler(self):
        col = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0], name="x")
        scaler = MinMaxScaler()
        scaler.fit(col)
        result = scaler.transform(col)
        assert result.min() == 0.0
        assert result.max() == 1.0

    def test_minmax_scaler_get_params(self):
        col = pd.Series([1.0, 2.0, 3.0], name="x")
        scaler = MinMaxScaler()
        scaler.fit(col)
        params = scaler.get_params()
        assert "min" in params
        assert "max" in params

    def test_constant_column(self):
        col = pd.Series([5.0, 5.0], name="x")
        scaler = MinMaxScaler()
        scaler.fit(col)
        result = scaler.transform(col)
        # When min==max, sklearn 1.7 returns 0 for all
        assert all(v == 0.0 for v in result)


class TestRobustScaler:
    def test_robust_scaler(self):
        col = pd.Series([1.0, 2.0, 3.0, 4.0, 100.0], name="x")
        scaler = RobustScaler()
        scaler.fit(col)
        result = scaler.transform(col)
        # Median-centered
        assert abs(result.median()) < 1e-10

    def test_robust_scaler_get_params(self):
        col = pd.Series([1.0, 2.0, 3.0], name="x")
        scaler = RobustScaler()
        scaler.fit(col)
        params = scaler.get_params()
        assert "center" in params
        assert "scale" in params

    def test_constant_column(self):
        col = pd.Series([5.0, 5.0], name="x")
        scaler = RobustScaler()
        scaler.fit(col)
        result = scaler.transform(col)
        assert all(v == 0.0 for v in result)
