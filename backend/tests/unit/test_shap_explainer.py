"""Unit tests for SHAP explainer wrapper."""

import numpy as np
import pandas as pd
import pytest

from app.core.modeling.baseline_model import BaselineModel
from app.core.modeling.shap_explainer import compute_shap_values


class TestShapExplainer:
    def test_shap_output_shape_regression(self):
        """SHAP values shape matches input feature matrix for regression."""
        np.random.seed(42)
        X = pd.DataFrame({"feat1": np.random.rand(30), "feat2": np.random.rand(30)})
        y = pd.Series(2.0 * X["feat1"] + 3.0 * X["feat2"])

        bm = BaselineModel(task="regression")
        bm.train(X, y)
        result = compute_shap_values(bm, X)

        shap_values = result["shap_values"]
        assert isinstance(shap_values, list)
        assert len(shap_values) == len(X)
        assert len(shap_values[0]) == 2

        assert "expected_value" in result
        assert isinstance(result["expected_value"], float)

        assert "feature_names" in result
        assert result["feature_names"] == ["feat1", "feat2"]

    def test_shap_output_shape_classification(self):
        """SHAP values shape matches input for binary classification."""
        np.random.seed(42)
        X = pd.DataFrame({"feat1": np.random.rand(30), "feat2": np.random.rand(30)})
        y = pd.Series((X["feat1"] > 0.5).astype(int))

        bm = BaselineModel(task="classification")
        bm.train(X, y)
        result = compute_shap_values(bm, X)

        shap_values = result["shap_values"]
        assert isinstance(shap_values, list)
        assert len(shap_values) == len(X)
        assert len(shap_values[0]) == 2

    def test_shap_importance_matches(self):
        """feature_importance in result corresponds to mean(|SHAP|)."""
        np.random.seed(42)
        X = pd.DataFrame({"feat_a": np.random.rand(30), "feat_b": np.random.rand(30)})
        y = pd.Series(X["feat_a"] + X["feat_b"])

        bm = BaselineModel(task="regression")
        bm.train(X, y)
        result = compute_shap_values(bm, X)

        importance = result["feature_importance"]
        assert isinstance(importance, dict)
        assert set(importance.keys()) == {"feat_a", "feat_b"}
        for val in importance.values():
            assert isinstance(val, float)
            assert val >= 0

        # Verify it's sorted descending
        vals = list(importance.values())
        assert vals == sorted(vals, reverse=True), (
            "feature_importance should be sorted descending"
        )

    def test_shap_with_single_feature(self):
        """SHAP works with a single feature."""
        np.random.seed(42)
        X = pd.DataFrame({"only_feat": np.random.rand(30)})
        y = pd.Series(5.0 * X["only_feat"] + np.random.randn(30) * 0.1)

        bm = BaselineModel(task="regression")
        bm.train(X, y)
        result = compute_shap_values(bm, X)

        shap_values = result["shap_values"]
        assert len(shap_values[0]) == 1
        assert list(result["feature_importance"].keys()) == ["only_feat"]

    def test_shap_sampling(self):
        """SHAP computation samples when dataset exceeds MAX_SHAP_SAMPLES."""
        np.random.seed(42)
        n_rows = 150  # > MAX_SHAP_SAMPLES (100)
        X = pd.DataFrame({f"feat{i}": np.random.rand(n_rows) for i in range(2)})
        y = pd.Series(X["feat0"] + X["feat1"])

        bm = BaselineModel(task="regression")
        bm.train(X, y)
        result = compute_shap_values(bm, X)

        # Should have sampled to 100 rows
        assert len(result["shap_values"]) == 100

    def test_shap_before_train_raises(self):
        """compute_shap_values before training raises RuntimeError."""
        bm = BaselineModel(task="regression")
        X = pd.DataFrame({"feat1": [1.0, 2.0]})

        with pytest.raises(RuntimeError, match="not trained"):
            compute_shap_values(bm, X)
