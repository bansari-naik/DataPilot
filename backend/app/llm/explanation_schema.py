"""Pydantic models for structured LLM explanation output.

These models define the schema that the ExplainerAgent requests from Ollama
and uses to validate/parse the LLM response.
"""

from pydantic import BaseModel


class ColumnExplanation(BaseModel):
    """Explanation for a single column's processing."""

    column: str
    issue_found: str  # e.g., "35% missing values", "5 outliers detected"
    action_taken: str  # e.g., "Dropped rows with missing values", "Capped at 1.5xIQR"
    reasoning: str  # Plain-language explanation of WHY this action was chosen

    # ── Counterfactual reasoning (M8) ──
    alternative_considered: str = ""
    # e.g., "Mean imputation was considered"
    why_rejected: str = ""
    # e.g., "Mean imputation was rejected because the column has high skew (2.1),
    #       which would bias the mean toward the tail."


class StructuredExplanation(BaseModel):
    """Top-level structured response from the LLM."""

    dataset_summary: str  # 2-3 sentence overview of the dataset
    column_explanations: list[ColumnExplanation]
    overall_recommendation: str  # Key takeaway / next-step advice
