"""Unit tests for the strategy selection rules."""

from app.agents.state import ProfileResult
from app.core.preprocessing.strategy_selector import select_strategies


def make_profile(
    dtypes: dict[str, str],
    outliers: dict | None = None,
    nulls: dict | None = None,
) -> ProfileResult:
    return ProfileResult(
        shape=(100, len(dtypes)),
        dtypes=dtypes,
        nulls=nulls or {},
        duplicates={"duplicate_count": 0, "duplicate_rows": []},
        outliers=outliers or {},
        correlation_matrix=None,
    )


class TestStrategySelector:
    def test_numeric_outliers_present(self):
        profile = make_profile(
            dtypes={"x": "float64", "y": "float64"},
            outliers={
                "x": {
                    "lower_bound": -1,
                    "upper_bound": 10,
                    "outlier_count": 5,
                    "outlier_indices": [1, 2, 3],
                },
            },
        )
        plan = select_strategies(profile)
        assert plan["scaling_strategies"]["x"] == "robust"
        assert plan["scaling_strategies"]["y"] == "standard"

    def test_numeric_no_outliers(self):
        profile = make_profile(
            dtypes={"age": "int64", "score": "float64"},
            outliers={},
        )
        plan = select_strategies(profile)
        assert plan["scaling_strategies"]["age"] == "standard"
        assert plan["scaling_strategies"]["score"] == "standard"

    def test_categorical_frequency(self):
        profile = make_profile(
            dtypes={"cat": "object", "label": "category"},
            outliers={},
        )
        plan = select_strategies(profile)
        assert plan["encoding_strategies"]["cat"] == "frequency"
        assert plan["encoding_strategies"]["label"] == "frequency"
        assert plan["scaling_strategies"]["cat"] == "none"
        assert plan["scaling_strategies"]["label"] == "none"

    def test_boolean_column(self):
        profile = make_profile(
            dtypes={"flag": "bool"},
            outliers={},
        )
        plan = select_strategies(profile)
        assert plan["encoding_strategies"]["flag"] == "none"
        assert plan["scaling_strategies"]["flag"] == "none"

    def test_datetime_column(self):
        profile = make_profile(
            dtypes={"dt": "datetime64[ns]"},
            outliers={},
        )
        plan = select_strategies(profile)
        assert plan["encoding_strategies"]["dt"] == "none"
        assert plan["scaling_strategies"]["dt"] == "none"
        assert "year" in plan["datetime_features"]["dt"]
        assert "dayofweek" in plan["datetime_features"]["dt"]

    def test_mixed_types(self):
        profile = make_profile(
            dtypes={
                "numeric": "float64",
                "cat": "object",
                "bool_col": "bool",
            },
            outliers={},
        )
        plan = select_strategies(profile)
        assert plan["scaling_strategies"]["numeric"] == "standard"
        assert plan["encoding_strategies"]["cat"] == "frequency"
        assert plan["encoding_strategies"]["bool_col"] == "none"
