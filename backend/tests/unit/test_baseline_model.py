"""Unit tests for BaselineModel (XGBoost training wrapper)."""

import numpy as np
import pandas as pd
import pytest

from app.core.modeling.baseline_model import BaselineModel


class TestBaselineModel:
    def test_train_regression(self):
        """Train a regression model and verify metrics keys."""
        np.random.seed(42)
        X = pd.DataFrame({"feat1": np.random.rand(50), "feat2": np.random.rand(50)})
        y = pd.Series(2.0 * X["feat1"] + 3.0 * X["feat2"] + np.random.randn(50) * 0.1)

        bm = BaselineModel(task="regression")
        metrics = bm.train(X, y)

        assert "rmse" in metrics
        assert "r2" in metrics
        assert isinstance(metrics["rmse"], float)
        assert metrics["rmse"] >= 0
        assert bm.model is not None

    def test_train_classification(self):
        """Train a classification model and verify metrics keys."""
        np.random.seed(42)
        X = pd.DataFrame({"feat1": np.random.rand(50), "feat2": np.random.rand(50)})
        y = pd.Series((X["feat1"] + X["feat2"] > 1.0).astype(int))

        bm = BaselineModel(task="classification")
        metrics = bm.train(X, y)

        assert "accuracy" in metrics
        assert isinstance(metrics["accuracy"], float)
        assert 0 <= metrics["accuracy"] <= 1
        assert bm.model is not None

    def test_predict_shape(self):
        """predict() returns array matching number of input rows."""
        np.random.seed(42)
        X = pd.DataFrame({"feat1": np.random.rand(50), "feat2": np.random.rand(50)})
        y = pd.Series(2.0 * X["feat1"] + 3.0 * X["feat2"])

        bm = BaselineModel(task="regression")
        bm.train(X, y)

        X_new = pd.DataFrame({"feat1": [0.5, 0.8], "feat2": [0.2, 0.9]})
        preds = bm.predict(X_new)

        assert isinstance(preds, np.ndarray)
        assert preds.shape == (2,)

    def test_feature_importance_keys(self):
        """get_feature_importance() returns dict with correct feature names."""
        np.random.seed(42)
        X = pd.DataFrame({"feat_a": np.random.rand(50), "feat_b": np.random.rand(50)})
        y = pd.Series(X["feat_a"] + X["feat_b"])

        bm = BaselineModel(task="regression")
        bm.train(X, y)

        importance = bm.get_feature_importance()
        assert isinstance(importance, dict)
        assert set(importance.keys()) == {"feat_a", "feat_b"}
        for val in importance.values():
            assert isinstance(val, float)

    def test_train_auto_detect_classification(self):
        """Auto-detect classification when target has few unique values."""
        np.random.seed(42)
        X = pd.DataFrame({"feat1": np.random.rand(20)})
        y = pd.Series([0, 1] * 10, dtype="int64")

        bm = BaselineModel()  # no task set — auto-detect
        metrics = bm.train(X, y)

        assert "accuracy" in metrics
        assert bm.task == "classification"

    def test_train_too_small_returns_error(self):
        """Training on <10 rows returns error dict."""
        X = pd.DataFrame({"feat1": [1, 2, 3]})
        y = pd.Series([1, 2, 3])

        bm = BaselineModel(task="regression")
        metrics = bm.train(X, y)

        assert "error" in metrics

    def test_predict_before_train_raises(self):
        """Calling predict() before train() raises RuntimeError."""
        bm = BaselineModel()
        X = pd.DataFrame({"feat1": [1.0]})
        with pytest.raises(RuntimeError, match="not trained"):
            bm.predict(X)

    def test_feature_importance_before_train(self):
        """get_feature_importance() before train() returns empty dict."""
        bm = BaselineModel()
        assert bm.get_feature_importance() == {}
