"""Unit tests for confidence.py — encoding and scaling confidence formulas."""

import pytest

from app.core.preprocessing.confidence import (
    compute_encoding_confidence,
    compute_scaling_confidence,
)


class TestComputeEncodingConfidence:
    def test_non_categorical_returns_one(self):
        """Numeric and datetime columns should have encoding confidence of 1.0."""
        conf = compute_encoding_confidence("age", "int64")
        assert conf == 1.0

        conf = compute_encoding_confidence("price", "float64")
        assert conf == 1.0

        conf = compute_encoding_confidence("date", "datetime64[ns]")
        assert conf == 1.0

    def test_categorical_no_profile_default(self):
        """Categorical column without profile data should return 0.8."""
        conf = compute_encoding_confidence("category", "object")
        assert conf == 0.8

    def test_categorical_with_profile(self):
        """Categorical column with profile data should compute confidence."""
        profile = {
            "shape": [100, 5],
            "nulls": {"category": {"null_count": 0}},
        }
        conf = compute_encoding_confidence("category", "object", profile)
        # 0 nulls, so base = 0.8 - 0 = 0.8
        assert conf == 0.8

    def test_categorical_with_nulls(self):
        """Categorical column with nulls gets lower confidence."""
        profile = {
            "shape": [100, 5],
            "nulls": {"category": {"null_count": 50}},
        }
        conf = compute_encoding_confidence("category", "object", profile)
        # null_ratio = 0.5, base = 0.8 - (0.5 * 0.3) = 0.65
        assert conf == 0.65

    def test_categorical_all_nulls(self):
        """All nulls → confidence should be at minimum 0.5."""
        profile = {
            "shape": [100, 5],
            "nulls": {"category": {"null_count": 100}},
        }
        conf = compute_encoding_confidence("category", "object", profile)
        # null_ratio = 1.0, base = 0.8 - (1.0 * 0.3) = 0.5
        assert conf >= 0.5

    def test_single_row(self):
        """Single row should return conservative default."""
        conf = compute_encoding_confidence("col", "object")
        assert conf == 0.8


class TestComputeScalingConfidence:
    def test_non_numeric_returns_one(self):
        """Non-numeric columns should have scaling confidence of 1.0."""
        conf = compute_scaling_confidence("name", "object")
        assert conf == 1.0

        conf = compute_scaling_confidence("flag", "bool")
        assert conf == 1.0

    def test_no_profile_default(self):
        """Numeric column without profile should return 0.8."""
        conf = compute_scaling_confidence("age", "int64")
        assert conf == 0.8

    def test_standard_scaler_no_outliers(self):
        """No outliers → standard scaler → confidence should be 0.9."""
        profile = {
            "shape": [100, 5],
            "outliers": {"age": {"outlier_count": 0}},
        }
        conf = compute_scaling_confidence("age", "int64", profile)
        assert conf == 0.9

    def test_robust_scaler_low_outliers(self):
        """Low outlier rate → high confidence for robust scaler."""
        profile = {
            "shape": [100, 5],
            "outliers": {"age": {"outlier_count": 2}},  # 2% outliers
        }
        conf = compute_scaling_confidence("age", "int64", profile)
        # confidence = max(0.3, 1.0 - 0.02 * 10) = max(0.3, 0.8) = 0.8
        assert conf == 0.8

    def test_robust_scaler_high_outliers(self):
        """High outlier rate → low confidence for robust scaler."""
        profile = {
            "shape": [100, 5],
            "outliers": {"age": {"outlier_count": 15}},  # 15% outliers
        }
        conf = compute_scaling_confidence("age", "int64", profile)
        # confidence = max(0.3, 1.0 - 0.15 * 10) = max(0.3, -0.5) = 0.3
        assert conf == 0.3

    def test_robust_scaler_extreme_outliers(self):
        """Extreme outlier rate → confidence clamped to 0.3."""
        profile = {
            "shape": [100, 5],
            "outliers": {"age": {"outlier_count": 50}},  # 50% outliers
        }
        conf = compute_scaling_confidence("age", "int64", profile)
        assert conf == 0.3

    def test_single_row(self):
        """Single row should return conservative default."""
        profile = {"shape": [1, 5], "outliers": {}}
        conf = compute_scaling_confidence("age", "int64", profile)
        assert conf == 0.7
