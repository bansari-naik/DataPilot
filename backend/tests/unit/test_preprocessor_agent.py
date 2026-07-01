"""Unit tests for the PreprocessorAgent."""

import os
import tempfile

import pandas as pd
import pytest

from app.agents.preprocessor_agent import preprocessor_agent
from app.agents.state import (
    CleaningPlan,
    PipelineState,
    PreprocessingPlan,
    ProfileResult,
)


@pytest.fixture
def sample_csv():
    """Create a temporary CSV file with mixed types."""
    import time

    df = pd.DataFrame(
        {
            "numeric": [1.0, 2.0, 3.0, 4.0, 5.0],
            "cat": ["a", "b", "c", "a", "b"],
            "flag": [True, False, True, False, True],
        }
    )
    tmp_path = os.path.join(
        tempfile.gettempdir(), f"test_preprocessor_{time.time()}.csv"
    )
    df.to_csv(tmp_path, index=False)
    yield tmp_path
    try:
        os.unlink(tmp_path)
    except PermissionError:
        pass


class TestPreprocessorAgent:
    def test_full_pipeline(self, sample_csv):
        profile = ProfileResult(
            shape=(5, 3),
            dtypes={"numeric": "float64", "cat": "object", "flag": "bool"},
            nulls={},
            duplicates={"duplicate_count": 0, "duplicate_rows": []},
            outliers={},
            correlation_matrix=None,
        )
        cleaning_plan = CleaningPlan(
            duplicate_action="none",
            outlier_actions={},
            reasoning={"duplicates": "No duplicates."},
        )
        state = PipelineState(
            dataset_id="test-ds",
            raw_df_path=sample_csv,
            profile=profile,
            cleaning_plan=cleaning_plan,
        )
        result = preprocessor_agent(state)
        assert "processed_df_path" in result
        assert "preprocessing_plan" in result
        assert "cleaned_df_path" in result

        # Verify processed file exists
        assert os.path.exists(result["processed_df_path"])

        # Verify preprocessing plan structure
        plan = result["preprocessing_plan"]
        assert plan.encoding_strategies["cat"] == "frequency"
        assert plan.scaling_strategies["numeric"] == "standard"
        assert plan.encoding_strategies["flag"] == "none"

    def test_no_profile_returns_error(self):
        state = PipelineState(
            dataset_id="test",
            raw_df_path="/fake.csv",
            profile=None,
            cleaning_plan=CleaningPlan(),
        )
        result = preprocessor_agent(state)
        assert "errors" in result

    def test_no_cleaning_plan_returns_error(self):
        profile = ProfileResult(
            shape=(1, 1),
            dtypes={"x": "float64"},
            nulls={},
            duplicates={"duplicate_count": 0, "duplicate_rows": []},
            outliers={},
            correlation_matrix=None,
        )
        state = PipelineState(
            dataset_id="test",
            raw_df_path="/fake.csv",
            profile=profile,
            cleaning_plan=None,
        )
        result = preprocessor_agent(state)
        assert "errors" in result
