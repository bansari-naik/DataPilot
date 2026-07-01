"""Unit tests for the InsightAgent LangGraph node."""

import os
import tempfile

import pandas as pd
import pytest

from app.agents.insight_agent import insight_agent
from app.agents.state import FeatureImportanceResult, PipelineState, ProfileResult


def _make_regression_csv() -> str:
    """Create a temporary CSV with numeric features and target."""
    import numpy as np

    np.random.seed(42)
    n = 50
    df = pd.DataFrame(
        {
            "feat1": np.random.rand(n),
            "feat2": np.random.rand(n),
            "feat3": np.random.rand(n),
            "target": np.random.rand(n) * 10,
        }
    )
    tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False)
    df.to_csv(tmp, index=False)
    tmp.close()
    return tmp.name


def _make_classification_csv() -> str:
    """Create a temporary CSV with binary classification target."""
    import numpy as np

    np.random.seed(42)
    n = 50
    df = pd.DataFrame(
        {
            "feat1": np.random.rand(n),
            "feat2": np.random.rand(n),
            "target": (np.random.rand(n) > 0.5).astype(int),
        }
    )
    tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False)
    df.to_csv(tmp, index=False)
    tmp.close()
    return tmp.name


class TestInsightAgent:
    def test_insight_agent_regression(self):
        """InsightAgent returns FeatureImportanceResult for regression data."""
        csv_path = _make_regression_csv()

        profile = ProfileResult(
            shape=(50, 4),
            dtypes={
                "feat1": "numeric",
                "feat2": "numeric",
                "feat3": "numeric",
                "target": "numeric",
            },
            nulls={},
            duplicates={"duplicate_count": 0, "duplicate_rows": [], "total_rows": 50},
            outliers={},
        )

        state = PipelineState(
            dataset_id="test",
            raw_df_path=csv_path,
            processed_df_path=csv_path,
            target_column="target",
            profile=profile,
        )

        result = insight_agent(state)
        os.unlink(csv_path)

        fi = result.get("feature_importance")
        assert fi is not None
        assert isinstance(fi, FeatureImportanceResult)
        assert fi.target_column == "target"
        assert fi.task in ("regression", "classification")
        assert "rmse" in fi.metrics or "r2" in fi.metrics
        assert len(fi.feature_importance) > 0
        assert len(fi.shap_values) > 0
        assert len(fi.feature_names) > 0

    def test_insight_agent_classification(self):
        """InsightAgent works with a classification target."""
        csv_path = _make_classification_csv()

        profile = ProfileResult(
            shape=(50, 3),
            dtypes={"feat1": "numeric", "feat2": "numeric", "target": "category"},
            nulls={},
            duplicates={"duplicate_count": 0, "duplicate_rows": [], "total_rows": 50},
            outliers={},
        )

        state = PipelineState(
            dataset_id="test",
            raw_df_path=csv_path,
            processed_df_path=csv_path,
            target_column="target",
            profile=profile,
        )

        result = insight_agent(state)
        os.unlink(csv_path)

        fi = result.get("feature_importance")
        assert fi is not None
        assert "accuracy" in fi.metrics or "logloss" in fi.metrics

    def test_insight_agent_no_target(self):
        """InsightAgent returns error when no target_column is set."""
        csv_path = _make_regression_csv()

        state = PipelineState(
            dataset_id="test",
            raw_df_path=csv_path,
            processed_df_path=csv_path,
            target_column="",
        )

        result = insight_agent(state)
        os.unlink(csv_path)

        assert (
            "feature_importance" not in result
            or result.get("feature_importance") is None
        )
        errors = result.get("errors", [])
        assert len(errors) > 0
        assert "target_column" in str(errors[0]).lower()

    def test_insight_agent_no_processed_path(self):
        """InsightAgent returns error when processed_df_path is empty."""
        state = PipelineState(
            dataset_id="test",
            raw_df_path="",
            processed_df_path="",
            target_column="target",
        )

        result = insight_agent(state)

        errors = result.get("errors", [])
        assert len(errors) > 0
        assert "processed_df_path" in str(errors[0]).lower()

    def test_insight_agent_target_not_in_columns(self):
        """InsightAgent returns error when target column not in CSV."""
        import numpy as np

        np.random.seed(42)
        df = pd.DataFrame({"feat1": np.random.rand(20), "feat2": np.random.rand(20)})
        tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False)
        df.to_csv(tmp, index=False)
        csv_path = tmp.name
        tmp.close()

        state = PipelineState(
            dataset_id="test",
            raw_df_path=csv_path,
            processed_df_path=csv_path,
            target_column="nonexistent_col",
        )

        result = insight_agent(state)
        os.unlink(csv_path)

        errors = result.get("errors", [])
        assert len(errors) > 0
        assert "not found" in str(errors[0]).lower()

    def test_insight_agent_small_dataset(self):
        """InsightAgent returns error when dataset has <10 rows."""
        import numpy as np

        np.random.seed(42)
        df = pd.DataFrame(
            {"feat1": np.random.rand(5), "target": np.random.rand(5) * 10}
        )
        tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False)
        df.to_csv(tmp, index=False)
        csv_path = tmp.name
        tmp.close()

        state = PipelineState(
            dataset_id="test",
            raw_df_path=csv_path,
            processed_df_path=csv_path,
            target_column="target",
        )

        result = insight_agent(state)
        os.unlink(csv_path)

        errors = result.get("errors", [])
        assert len(errors) > 0
        assert "too small" in str(errors[0]).lower()
