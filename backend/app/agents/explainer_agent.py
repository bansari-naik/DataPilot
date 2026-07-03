"""ExplainerAgent — LangGraph node for LLM-powered explanations.

Collects all pipeline results (profile, cleaning, preprocessing, optional
feature importance) and calls Ollama via the OllamaClient to generate a
plain-language explanation of the decisions made.  Gracefully degrades
when Ollama is unavailable.

The OllamaClient is fully synchronous — no asyncio needed — so this node
is safe to call from any thread / background task without event-loop
conflicts.
"""

import json
import logging

from app.agents.state import ExplanationResult, PipelineState
from app.config import settings
from app.llm.ollama_client import OllamaClient

logger = logging.getLogger(__name__)

# ── Prompts ──────────────────────────────────────────────────────────

SYSTEM_PROMPT = """You are a data science tutor explaining preprocessing decisions 
for a dataset. Given structured profiling data, cleaning decisions, preprocessing 
choices, and feature importance results, produce a clear, educational explanation 
in JSON format. Focus on WHY each decision was made, not just WHAT was done. 
Use simple language appropriate for a junior data scientist.

Respond ONLY with a JSON object conforming to this schema:
{
  "dataset_summary": "2-3 sentence plain-language overview of the dataset",
  "column_explanations": [
    {
      "column": "column_name",
      "issue_found": "what issue was detected (e.g. '35% missing values')",
      "action_taken": "what was done about it (e.g. 'Dropped rows with missing values')",
      "reasoning": "WHY this action was chosen in plain language",

      "alternative_considered": "What alternative approach was considered (e.g. 'Mean imputation', 'Standard scaling', 'Dropping the column')",
      "why_rejected": "Why the alternative was NOT chosen over the selected action (e.g. 'Rejected because the data is highly skewed, making mean imputation biased')"
    }
  ],
  "overall_recommendation": "One sentence about the most important thing to know"
}

For each column, include what alternative was considered and why it was rejected. Be specific about why the chosen method fits better than the alternative. If no reasonable alternative exists (e.g., no issues found), set both to empty strings.

Include ONLY columns that had any action taken. If no issues were found, return an empty column_explanations array."""

USER_PROMPT_TEMPLATE = """Given the following data profiling results, explain the preprocessing decisions that were made:

DATASET: {rows} rows × {cols} columns
Columns: {column_names}

PROFILE (dtypes): {dtypes_summary}
NULLS: {nulls_summary}
OUTLIERS: {outliers_summary}
DUPLICATES: {duplicates_summary}

CLEANING PLAN: {cleaning_plan_json}

PREPROCESSING PLAN: {preprocessing_plan_json}

FEATURE IMPORTANCE: {feature_importance_json}

Respond with a JSON object containing:
1. dataset_summary: A 2-3 sentence plain-language overview
2. column_explanations: An array of objects, one per column that had any action taken
   Each object must include "alternative_considered" and "why_rejected" fields.
3. overall_recommendation: A sentence about the most important thing to know"""


def _truncate_features(importance: dict | None, max_features: int = 10) -> str:
    """Format feature importance, keeping only top-N features."""
    if not importance:
        return "Not available (no target column selected)"
    sorted_items = sorted(importance.items(), key=lambda x: x[1], reverse=True)
    top = dict(sorted_items[:max_features])
    return json.dumps(top, indent=2)


def _summarize_nulls(nulls: dict) -> str:
    """Summarize null info in a compact form."""
    if not nulls:
        return "No null values detected"
    parts = []
    for col, info in nulls.items():
        pct = info.get("null_pct", 0)
        if pct > 0:
            parts.append(f"{col}: {pct:.1f}% null")
    return "; ".join(parts) if parts else "No null values detected"


def _summarize_outliers(outliers: dict) -> str:
    """Summarize outlier info in a compact form."""
    if not outliers:
        return "No outliers detected"
    parts = []
    for col, info in outliers.items():
        cnt = info.get("outlier_count", 0)
        if cnt > 0:
            parts.append(f"{col}: {cnt} outliers")
    return "; ".join(parts) if parts else "No outliers detected"


def _summarize_dtypes(dtypes: dict) -> str:
    """Summarize dtypes in a compact form."""
    counts: dict[str, int] = {}
    for dtype in dtypes.values():
        counts[dtype] = counts.get(dtype, 0) + 1
    return ", ".join(f"{n} {t}" for t, n in counts.items())


def explainer_agent(state: PipelineState) -> dict:
    """Generate structured explanation via Ollama (sync wrapper).

    Checks Ollama availability, builds a prompt from all pipeline results,
    calls the LLM (via asyncio.run internally), and returns ExplanationResult.

    Args:
        state: PipelineState with profile, cleaning_plan, preprocessing_plan,
               and optionally feature_importance populated.

    Returns:
        dict with "explanation" key containing ExplanationResult.
    """
    client = OllamaClient(
        base_url=settings.ollama_base_url,
        model=settings.ollama_model_name,
        timeout=settings.ollama_timeout,
    )

    # ── Check availability ──
    try:
        available = client.is_available()
    except Exception as exc:
        logger.warning("ExplainerAgent: Ollama availability check failed: %s", exc)
        available = False

    if not available:
        logger.info("ExplainerAgent: Ollama unavailable, returning degraded response")
        return {
            "explanation": ExplanationResult(
                dataset_summary="",
                column_explanations=[],
                overall_recommendation="",
                llm_available=False,
                llm_model=settings.ollama_model_name,
            )
        }

    # ── Build prompt context ──
    profile = state.profile
    rows = profile.shape[0] if profile else 0
    cols = profile.shape[1] if profile else 0
    column_names = list(profile.dtypes.keys()) if profile else []
    dtypes_summary = _summarize_dtypes(profile.dtypes) if profile else "N/A"
    nulls_summary = _summarize_nulls(profile.nulls) if profile else "N/A"
    outliers_summary = _summarize_outliers(profile.outliers) if profile else "N/A"

    duplicates = profile.duplicates if profile else {}
    dup_count = (
        duplicates.get("duplicate_count", 0) if isinstance(duplicates, dict) else 0
    )
    duplicates_summary = f"{dup_count} duplicate rows" if dup_count else "No duplicates"

    cleaning_plan_json = (
        json.dumps(state.cleaning_plan.model_dump(), indent=2)
        if state.cleaning_plan
        else "N/A"
    )
    preprocessing_plan_json = (
        json.dumps(state.preprocessing_plan.model_dump(), indent=2)
        if state.preprocessing_plan
        else "N/A"
    )
    feature_importance_str = _truncate_features(
        state.feature_importance.feature_importance
        if state.feature_importance
        else None
    )

    user_prompt = USER_PROMPT_TEMPLATE.format(
        rows=rows,
        cols=cols,
        column_names=", ".join(column_names),
        dtypes_summary=dtypes_summary,
        nulls_summary=nulls_summary,
        outliers_summary=outliers_summary,
        duplicates_summary=duplicates_summary,
        cleaning_plan_json=cleaning_plan_json,
        preprocessing_plan_json=preprocessing_plan_json,
        feature_importance_json=feature_importance_str,
    )

    # Estimate token count (rough: 4 chars per token)
    prompt_tokens = (len(SYSTEM_PROMPT) + len(user_prompt)) // 4
    logger.info(
        "ExplainerAgent: calling Ollama model=%s prompt=~%d tokens",
        settings.ollama_model_name,
        prompt_tokens,
    )

    # ── Call Ollama ──
    import time

    t0 = time.monotonic()
    try:
        result_dict = client.generate_structured(
            prompt=user_prompt,
            system_prompt=SYSTEM_PROMPT,
            temperature=0.1,
            max_tokens=2048,
        )
    except (ConnectionError, RuntimeError, ValueError) as exc:
        elapsed = time.monotonic() - t0
        logger.error(
            "ExplainerAgent: LLM call failed after %.2fs: %s",
            elapsed,
            exc,
        )
        return {
            "explanation": ExplanationResult(
                dataset_summary="",
                column_explanations=[],
                overall_recommendation=f"LLM explanation unavailable: {exc}",
                llm_available=False,
                llm_model=settings.ollama_model_name,
            )
        }

    elapsed = time.monotonic() - t0
    logger.info("ExplainerAgent: LLM responded in %.2fs", elapsed)

    # ── Parse response ──
    dataset_summary = result_dict.get("dataset_summary", "")
    column_explanations = result_dict.get("column_explanations", [])
    overall_recommendation = result_dict.get("overall_recommendation", "")

    if not isinstance(column_explanations, list):
        logger.warning(
            "ExplainerAgent: column_explanations is not a list (%s), resetting",
            type(column_explanations).__name__,
        )
        column_explanations = []

    logger.info(
        "ExplainerAgent: parsed %d column explanations",
        len(column_explanations),
    )

    return {
        "explanation": ExplanationResult(
            dataset_summary=dataset_summary,
            column_explanations=column_explanations,
            overall_recommendation=overall_recommendation,
            llm_available=True,
            llm_model=settings.ollama_model_name,
        )
    }
