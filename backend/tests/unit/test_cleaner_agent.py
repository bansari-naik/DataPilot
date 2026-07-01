"""Unit tests for the CleanerAgent."""

from app.agents.cleaner_agent import cleaner_agent
from app.agents.state import CleaningPlan, PipelineState, ProfileResult


def make_profile(
    shape=(100, 3),
    dtypes: dict | None = None,
    duplicates: dict | None = None,
    outliers: dict | None = None,
) -> ProfileResult:
    return ProfileResult(
        shape=shape,
        dtypes=dtypes or {"x": "float64", "y": "float64", "z": "object"},
        nulls={},
        duplicates=duplicates or {"duplicate_count": 0, "duplicate_rows": []},
        outliers=outliers or {},
        correlation_matrix=None,
    )


class TestCleanerAgent:
    def test_duplicates_drop(self):
        profile = make_profile(
            shape=(100, 2),
            duplicates={"duplicate_count": 10, "duplicate_rows": [0, 1, 2]},
        )
        state = PipelineState(raw_df_path="/fake", profile=profile)
        result = cleaner_agent(state)
        plan = result["cleaning_plan"]
        assert plan.duplicate_action == "drop"
        assert "duplicates" in plan.reasoning

    def test_no_duplicates(self):
        profile = make_profile(
            shape=(100, 2),
            duplicates={"duplicate_count": 0, "duplicate_rows": []},
        )
        state = PipelineState(raw_df_path="/fake", profile=profile)
        result = cleaner_agent(state)
        plan = result["cleaning_plan"]
        assert plan.duplicate_action == "none"

    def test_outliers_drop_rows(self):
        profile = make_profile(
            shape=(100, 2),
            outliers={
                "x": {
                    "lower_bound": 0,
                    "upper_bound": 10,
                    "outlier_count": 2,
                    "outlier_indices": [1, 2],
                },
            },
        )
        state = PipelineState(raw_df_path="/fake", profile=profile)
        result = cleaner_agent(state)
        plan = result["cleaning_plan"]
        assert plan.outlier_actions["x"] == "drop"

    def test_outliers_cap(self):
        profile = make_profile(
            shape=(100, 2),
            outliers={
                "x": {
                    "lower_bound": 0,
                    "upper_bound": 10,
                    "outlier_count": 10,
                    "outlier_indices": list(range(10)),
                },
            },
        )
        state = PipelineState(raw_df_path="/fake", profile=profile)
        result = cleaner_agent(state)
        plan = result["cleaning_plan"]
        # 10/100 = 10% > 5% → cap
        assert plan.outlier_actions["x"] == "cap"

    def test_no_outliers(self):
        profile = make_profile(shape=(100, 2), outliers={})
        state = PipelineState(raw_df_path="/fake", profile=profile)
        result = cleaner_agent(state)
        plan = result["cleaning_plan"]
        assert all(v == "none" for v in plan.outlier_actions.values())

    def test_no_profile_returns_error(self):
        state = PipelineState(raw_df_path="/fake", profile=None)
        result = cleaner_agent(state)
        assert "errors" in result
