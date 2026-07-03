"""Unit tests for health_score.py (formula + edge cases)."""

import pytest

from app.core.scoring.health_score import compute_health_score


def _make_nulls(null_count: int = 0, total: int = 100) -> dict:
    """Helper: create a single-column nulls dict."""
    return {"x": {"null_count": null_count, "null_pct": null_count / total * 100}}


def _make_duplicates(count: int = 0) -> dict:
    """Helper: create a duplicates dict."""
    return {"duplicate_count": count, "duplicate_rows": [], "total_rows": 100}


def _make_outliers(count: int = 0) -> dict:
    """Helper: create a single-column outliers dict."""
    return {
        "x": {
            "outlier_count": count,
            "lower_bound": 0,
            "upper_bound": 10,
            "outlier_indices": [],
        }
    }


class TestComputeHealthScore:
    """Tests for compute_health_score formula correctness and edge cases."""

    def test_perfect_dataset(self):
        """All sub-scores should be 100, overall should be 100."""
        result = compute_health_score(
            row_count=100,
            column_count=5,
            nulls={"x": {"null_count": 0}},
            duplicates={"duplicate_count": 0},
            outliers={"x": {"outlier_count": 0}},
            leakage_warnings=[],
        )
        assert result["overall"] == 100.0
        assert result["completeness"] == 100.0
        assert result["duplicate_rate"] == 100.0
        assert result["outlier_rate"] == 100.0
        assert result["leakage_risk"] == 100.0
        assert result["correlation_quality"] == 100.0

    def test_all_nulls(self):
        """All cells null → completeness_score should be 0."""
        result = compute_health_score(
            row_count=100,
            column_count=5,
            nulls={"x": {"null_count": 500}},  # 100*5 = 500 cells, all nulls
            duplicates={"duplicate_count": 0},
            outliers={"x": {"outlier_count": 0}},
            leakage_warnings=[],
        )
        assert result["completeness"] == 0.0
        # Overall = 0.25*0 + 0.20*100 + 0.20*100 + 0.20*100 + 0.15*100 = 75.0
        assert result["overall"] == 75.0

    def test_all_duplicates(self):
        """All rows are duplicates → duplicate_score should be 0."""
        result = compute_health_score(
            row_count=100,
            column_count=5,
            nulls={"x": {"null_count": 0}},
            duplicates={"duplicate_count": 100},  # all rows duplicated
            outliers={"x": {"outlier_count": 0}},
            leakage_warnings=[],
        )
        assert result["duplicate_rate"] == 0.0

    def test_many_outliers(self):
        """Many outliers → outlier_score should be low."""
        result = compute_health_score(
            row_count=100,
            column_count=5,
            nulls={"x": {"null_count": 0}},
            duplicates={"duplicate_count": 0},
            outliers={"x": {"outlier_count": 80}},  # 80% of rows in 1 numeric col
            leakage_warnings=[],
        )
        # outlier_rate = 100 * (1 - 80/(100*1)) = 20
        assert result["outlier_rate"] == 20.0

    def test_many_leakage_warnings(self):
        """8 leakage warnings → leakage_penalty = min(100, 8*15) = 100 → leakage_risk = 0."""
        result = compute_health_score(
            row_count=100,
            column_count=5,
            nulls={"x": {"null_count": 0}},
            duplicates={"duplicate_count": 0},
            outliers={"x": {"outlier_count": 0}},
            leakage_warnings=[
                {"col": "x"},
                {"col": "y"},
                {"col": "z"},
                {"col": "a"},
                {"col": "b"},
                {"col": "c"},
                {"col": "d"},
                {"col": "e"},
            ],
        )
        assert result["leakage_risk"] == 0.0

    def test_some_leakage_warnings(self):
        """3 leakage warnings → leakage_penalty = 45 → leakage_risk = 55."""
        result = compute_health_score(
            row_count=100,
            column_count=5,
            nulls={"x": {"null_count": 0}},
            duplicates={"duplicate_count": 0},
            outliers={"x": {"outlier_count": 0}},
            leakage_warnings=[{"col": "x"}, {"col": "y"}, {"col": "z"}],
        )
        assert result["leakage_risk"] == 55.0

    def test_empty_dataset_zero_rows(self):
        """Zero rows → all default to 100."""
        result = compute_health_score(
            row_count=0,
            column_count=5,
            nulls={},
            duplicates={"duplicate_count": 0},
            outliers={},
            leakage_warnings=[],
        )
        assert result["overall"] == 100.0
        assert result["completeness"] == 100.0
        assert result["duplicate_rate"] == 100.0
        assert result["outlier_rate"] == 100.0

    def test_empty_dataset_zero_columns(self):
        """Zero columns → all default to 100."""
        result = compute_health_score(
            row_count=100,
            column_count=0,
            nulls={},
            duplicates={"duplicate_count": 0},
            outliers={},
            leakage_warnings=[],
        )
        assert result["overall"] == 100.0
        assert result["completeness"] == 100.0

    def test_no_outlier_columns(self):
        """No numeric columns with outliers → outlier_score = 100."""
        result = compute_health_score(
            row_count=100,
            column_count=5,
            nulls={"x": {"null_count": 0}},
            duplicates={"duplicate_count": 0},
            outliers={
                "x": {"outlier_count": 0}
            },  # outlier_count=0, so no numeric cols w/ outliers
            leakage_warnings=[],
        )
        assert result["outlier_rate"] == 100.0

    def test_weight_verification(self):
        """Verify the weights produce the expected weighted average."""
        # Use a scenario where each sub-score is a different known value
        # completeness=80, duplicate=70, outlier=60, leakage=50, correlation=100
        # weighted = 0.25*80 + 0.20*70 + 0.20*60 + 0.20*50 + 0.15*100
        #          = 20 + 14 + 12 + 10 + 15 = 71
        result = compute_health_score(
            row_count=100,
            column_count=10,
            nulls={"x": {"null_count": 200}},  # 200/1000 = 20% nulls → completeness=80
            duplicates={"duplicate_count": 30},  # 30/100 = 30% → duplicate_rate=70
            outliers={"x": {"outlier_count": 40}},  # 40/(100*1) = 40% → outlier_rate=60
            leakage_warnings=[
                {"col": "a"},
                {"col": "b"},
                {"col": "c"},
            ],  # 3*15=45 penalty → leakage_risk=55
        )
        # Recompute expected with the actual inputs:
        # completeness = 100 * (1 - 200/1000) = 80
        # duplicate = 100 * (1 - 30/100) = 70
        # outlier = 100 * (1 - 40/(100*1)) = 60
        # leakage = 100 - min(100, 3*15) = 100 - 45 = 55
        # correlation = 100
        # weighted = 0.25*80 + 0.20*70 + 0.20*60 + 0.20*55 + 0.15*100
        #          = 20.0 + 14.0 + 12.0 + 11.0 + 15.0 = 72.0
        assert result["overall"] == 72.0

    def test_weight_breakdown_values(self):
        """weighted_breakdown shows correct weight percentages."""
        result = compute_health_score(
            row_count=100,
            column_count=5,
            nulls={"x": {"null_count": 0}},
            duplicates={"duplicate_count": 0},
            outliers={"x": {"outlier_count": 0}},
            leakage_warnings=[],
        )
        wb = result["weighted_breakdown"]
        assert wb["completeness_pct"] == 0.25
        assert wb["duplicate_pct"] == 0.20
        assert wb["outlier_pct"] == 0.20
        assert wb["leakage_pct"] == 0.20
        assert wb["correlation_pct"] == 0.15
        total_weight = sum(wb.values())
        assert abs(total_weight - 1.0) < 1e-6
