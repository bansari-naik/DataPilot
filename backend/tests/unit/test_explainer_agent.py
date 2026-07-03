"""Unit tests for the ExplainerAgent LangGraph node.

Tests both the available and unavailable LLM paths.
The explainer_agent function is synchronous but internally uses asyncio.run()
to drive the async Ollama client, so tests mock the client at the class level.
"""

from unittest.mock import MagicMock, patch

import pytest

from app.agents.explainer_agent import explainer_agent
from app.agents.state import (
    CleaningPlan,
    ExplanationResult,
    FeatureImportanceResult,
    PipelineState,
    PreprocessingPlan,
    ProfileResult,
)


def _make_minimal_state(**overrides) -> PipelineState:
    """Build a PipelineState with enough data to avoid NPEs in explainer_agent."""
    defaults = dict(
        dataset_id="test-ds",
        raw_df_path="/tmp/test.csv",
        profile=ProfileResult(
            shape=(100, 5),
            dtypes={"age": "numeric", "name": "object", "salary": "numeric"},
            nulls={"age": {"null_count": 10, "null_pct": 10.0}},
            duplicates={
                "duplicate_count": 2,
                "duplicate_rows": [],
                "total_rows": 100,
            },
            outliers={
                "salary": {
                    "outlier_count": 3,
                    "lower_bound": 0,
                    "upper_bound": 200000,
                    "outlier_indices": [1, 2, 3],
                }
            },
        ),
        cleaning_plan=CleaningPlan(
            duplicate_action="drop",
            outlier_actions={"salary": "cap"},
            reasoning={"salary": "Capped at 1.5xIQR to reduce extreme values"},
        ),
        preprocessing_plan=PreprocessingPlan(
            encoding_strategies={"name": "frequency"},
            scaling_strategies={"age": "standard", "salary": "minmax"},
        ),
        feature_importance=FeatureImportanceResult(
            target_column="salary",
            task="regression",
            metrics={"rmse": 0.5, "r2": 0.8},
            feature_importance={"age": 0.6, "name": 0.4},
            shap_values=[[0.1, 0.2]],
            shap_expected_value=0.5,
            feature_names=["age", "name"],
        ),
    )
    defaults.update(overrides)
    return PipelineState(**defaults)


def _make_ollama_mock(is_available: bool = True, response: dict | None = None):
    """Build a mock OllamaClient class.

    The mock's ``is_available`` returns the given boolean.
    The mock's ``generate_structured`` returns the given response dict
    (or an empty dict by default).
    """
    instance = MagicMock()
    instance.is_available = MagicMock(return_value=is_available)
    instance.generate_structured = MagicMock(return_value=response or {})
    return instance


class TestExplainerAgent:
    """Tests for the explainer_agent function."""

    def test_explainer_with_mocked_llm(self):
        """explainer_agent returns ExplanationResult with llm_available=True
        when the Ollama client responds successfully."""
        expected_response = {
            "dataset_summary": "A dataset with 100 rows and 5 columns.",
            "column_explanations": [
                {
                    "column": "age",
                    "issue_found": "10% missing values",
                    "action_taken": "Dropped rows with missing values",
                    "reasoning": "Only 10% were missing so removal is safe.",
                }
            ],
            "overall_recommendation": "Check salary outliers.",
        }

        mock_instance = _make_ollama_mock(is_available=True, response=expected_response)

        with patch(
            "app.agents.explainer_agent.OllamaClient", return_value=mock_instance
        ):
            state = _make_minimal_state()
            result = explainer_agent(state)

        explanation: ExplanationResult = result["explanation"]
        assert isinstance(explanation, ExplanationResult)
        assert explanation.llm_available is True
        assert explanation.dataset_summary == "A dataset with 100 rows and 5 columns."
        assert len(explanation.column_explanations) == 1
        assert explanation.column_explanations[0]["column"] == "age"
        assert explanation.overall_recommendation == "Check salary outliers."

    def test_explainer_llm_unavailable(self):
        """explainer_agent returns degraded ExplanationResult when
        Ollama is not available."""
        mock_instance = _make_ollama_mock(is_available=False)

        with patch(
            "app.agents.explainer_agent.OllamaClient", return_value=mock_instance
        ):
            state = _make_minimal_state()
            result = explainer_agent(state)

        explanation: ExplanationResult = result["explanation"]
        assert isinstance(explanation, ExplanationResult)
        assert explanation.llm_available is False
        assert explanation.dataset_summary == ""
        assert explanation.column_explanations == []
        assert explanation.overall_recommendation == ""
        assert explanation.llm_model is not None  # model name is always set

    def test_explainer_llm_call_fails(self):
        """explainer_agent returns degraded ExplanationResult when
        the LLM call raises an exception."""
        mock_instance = _make_ollama_mock(is_available=True)
        mock_instance.generate_structured = MagicMock(
            side_effect=ConnectionError("Ollama disconnected")
        )

        with patch(
            "app.agents.explainer_agent.OllamaClient", return_value=mock_instance
        ):
            state = _make_minimal_state()
            result = explainer_agent(state)

        explanation: ExplanationResult = result["explanation"]
        assert isinstance(explanation, ExplanationResult)
        assert explanation.llm_available is False
        assert "unavailable" in explanation.overall_recommendation.lower()

    def test_explainer_no_feature_importance(self):
        """explainer_agent handles missing feature_importance gracefully."""
        expected_response = {
            "dataset_summary": "Simple dataset.",
            "column_explanations": [],
            "overall_recommendation": "None.",
        }

        mock_instance = _make_ollama_mock(is_available=True, response=expected_response)

        with patch(
            "app.agents.explainer_agent.OllamaClient", return_value=mock_instance
        ):
            state = _make_minimal_state(feature_importance=None)
            result = explainer_agent(state)

        explanation: ExplanationResult = result["explanation"]
        assert explanation.llm_available is True
        assert explanation.dataset_summary == "Simple dataset."

    def test_explainer_malformed_response(self):
        """explainer_agent handles non-dict column_explanations gracefully."""
        # column_explanations is a string instead of list
        expected_response = {
            "dataset_summary": "Bad data.",
            "column_explanations": "not a list",
            "overall_recommendation": "Fix me.",
        }

        mock_instance = _make_ollama_mock(is_available=True, response=expected_response)

        with patch(
            "app.agents.explainer_agent.OllamaClient", return_value=mock_instance
        ):
            state = _make_minimal_state()
            result = explainer_agent(state)

        explanation: ExplanationResult = result["explanation"]
        assert explanation.llm_available is True
        # column_explanations should be reset to empty list
        assert explanation.column_explanations == []
