"""Unit tests for report_generator.py — Markdown and HTML report generation."""

from app.core.report_generator import generate_html_report, generate_markdown_report

# ── Sample data ──────────────────────────────────────────────────────────────

MINIMAL_PROFILE = {
    "shape": [100, 3],
    "dtypes": {"a": "numeric", "b": "text", "c": "numeric"},
    "nulls": {
        "a": {"null_count": 5, "null_pct": 5.0},
        "b": {"null_count": 0, "null_pct": 0.0},
    },
    "duplicates": {"duplicate_count": 2, "duplicate_rows": [0, 1]},
    "outliers": {
        "a": {"outlier_count": 3, "lower_bound": -1.5, "upper_bound": 2.5},
    },
    "correlation_matrix": {
        "a": {"a": 1.0, "c": 0.5},
        "c": {"a": 0.5, "c": 1.0},
    },
    "leakage_warnings": [
        {"warning_type": "id_like", "detail": "potential ID column", "score": 0.9},
    ],
    "health_score": {
        "overall": 85.0,
        "completeness": 90.0,
        "duplicate_rate": 95.0,
        "outlier_rate": 88.0,
        "leakage_risk": 70.0,
        "correlation_quality": 80.0,
    },
}

MINIMAL_METADATA = {
    "uploaded_at": "2024-01-15T10:00:00",
    "file_size_bytes": 5000,
}


class TestGenerateMarkdownReport:
    def test_generate_markdown_full_report(self):
        """Full report with all sections populated."""
        md = generate_markdown_report(
            dataset_name="test_dataset.csv",
            dataset_metadata=MINIMAL_METADATA,
            profile=MINIMAL_PROFILE,
            health_score=MINIMAL_PROFILE["health_score"],
            leakage_warnings=MINIMAL_PROFILE["leakage_warnings"],
            cleaning_plan={
                "duplicate_action": "drop",
                "outlier_actions": {"a": "winsorize"},
                "reasoning": {"a": "IQR-based outlier"},
            },
            preprocessing_plan={
                "encoding_strategies": {"b": "label_encoding"},
                "scaling_strategies": {"a": "standard_scaler", "c": "standard_scaler"},
                "confidence": {
                    "a": {"encoding": None, "scaling": 0.95},
                    "b": {"encoding": 0.88, "scaling": None},
                },
            },
            feature_importance={
                "target_column": "c",
                "task": "regression",
                "metrics": {"r2": 0.85, "mse": 0.12},
                "feature_importance": {"a": 0.6, "b": 0.4},
            },
            explanation={
                "llm_available": True,
                "llm_model": "qwen2.5-coder:7b",
                "dataset_summary": "A test dataset.",
                "column_explanations": [
                    {
                        "column": "a",
                        "issue_found": "some nulls",
                        "action_taken": "imputed",
                        "reasoning": "mean imputation",
                        "alternative_considered": "drop",
                        "why_rejected": "data loss",
                    }
                ],
                "overall_recommendation": "Quality is acceptable.",
            },
        )

        # Verify all sections present
        assert "Analysis Report: test_dataset.csv" in md
        assert "Health Score" in md
        assert "Leakage Warnings" in md
        assert "Missing Values" in md
        assert "Duplicates & Outliers" in md
        assert "Correlations" in md
        assert "Preprocessing Decisions" in md
        assert "Feature Importance" in md
        assert "LLM Explanation" in md
        assert "DataPilot" in md  # Footer

        # Verify specific content
        assert "85.0" in md  # Health score
        assert "id_like" in md  # Leakage warning
        assert "drop" in md  # Cleaning plan
        assert "label_encoding" in md  # Preprocessing
        assert "target_column" not in md  # Uses "Target Column:" instead
        assert "Test" in md or "test" in md  # Dataset summary content

    def test_generate_markdown_no_target(self):
        """Report without feature importance (no target column specified)."""
        md = generate_markdown_report(
            dataset_name="no_target.csv",
            dataset_metadata=MINIMAL_METADATA,
            profile=MINIMAL_PROFILE,
            health_score=MINIMAL_PROFILE["health_score"],
            leakage_warnings=None,
            cleaning_plan=None,
            preprocessing_plan=None,
            feature_importance=None,
            explanation=None,
        )

        assert "No feature importance data available" in md
        assert "No LLM explanation available" in md
        assert "No preprocessing plan available" in md
        assert "No leakage warnings detected" in md
        assert "Health Score" in md

    def test_generate_markdown_no_llm(self):
        """Report without LLM explanation."""
        md = generate_markdown_report(
            dataset_name="no_llm.csv",
            dataset_metadata=MINIMAL_METADATA,
            profile=MINIMAL_PROFILE,
            health_score=None,
            leakage_warnings=None,
            cleaning_plan=None,
            preprocessing_plan=None,
            feature_importance=None,
            explanation={
                "llm_available": False,
                "llm_model": None,
                "dataset_summary": "",
                "column_explanations": [],
                "overall_recommendation": "",
            },
        )

        assert "No health score computed" in md
        assert "LLM Explanation" in md  # Section exists even with minimal data
        # Should show LLM not available
        assert "No" in md  # "LLM Available: No"

    def test_generate_markdown_empty_nulls(self):
        """Report with no missing values (empty nulls)."""
        profile_no_nulls = dict(MINIMAL_PROFILE)
        profile_no_nulls["nulls"] = {
            "a": {"null_count": 0, "null_pct": 0.0},
            "b": {"null_count": 0, "null_pct": 0.0},
        }
        md = generate_markdown_report(
            dataset_name="no_nulls.csv",
            dataset_metadata=MINIMAL_METADATA,
            profile=profile_no_nulls,
        )
        assert "No missing values found" in md

    def test_generate_markdown_no_outliers(self):
        """Report with no outliers."""
        profile_no_outliers = dict(MINIMAL_PROFILE)
        profile_no_outliers["outliers"] = {}
        md = generate_markdown_report(
            dataset_name="no_outliers.csv",
            dataset_metadata=MINIMAL_METADATA,
            profile=profile_no_outliers,
        )
        assert "Outliers" in md and "None detected" in md


class TestGenerateHtmlReport:
    def test_generate_html_renders_valid_dom(self):
        """HTML output contains proper tags and content."""
        md = generate_markdown_report(
            dataset_name="test.csv",
            dataset_metadata=MINIMAL_METADATA,
            profile=MINIMAL_PROFILE,
            health_score=MINIMAL_PROFILE["health_score"],
            leakage_warnings=MINIMAL_PROFILE["leakage_warnings"],
        )
        html = generate_html_report(md)

        assert "<html" in html
        assert "</html>" in html
        assert "<head>" in html
        assert "<body>" in html
        assert "<h1>" in html  # Main title
        assert "<h2>" in html  # Section titles
        assert "Health Score" in html  # Content preserved
        assert "table" in html  # Tables rendered
        # Should have inline CSS
        assert "max-width" in html
        assert "font-family" in html

    def test_generate_html_empty_report(self):
        """HTML with minimal (empty-ish) markdown should still produce valid HTML."""
        md = "# Empty Report\n\nNothing here.\n"
        html = generate_html_report(md)
        assert "<html" in html
        assert "<h1>" in html
        assert "Empty Report" in html
