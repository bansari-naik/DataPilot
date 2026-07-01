"""CleanerAgent — LangGraph node for rule-based cleaning decisions.

Analyses profiler output and decides how to handle duplicates and outliers
using deterministic rules.  Returns a CleaningPlan dict.
"""

import logging

import pandas as pd

from app.agents.state import PipelineState

logger = logging.getLogger(__name__)


def cleaner_agent(state: PipelineState) -> dict:
    """Rule-based cleaning strategy decision.

    Reads profile from state and produces a cleaning plan with:
      - duplicate_action: "drop" | "review" | "none"
      - outlier_actions: {col: "drop" | "cap" | "none"}
      - reasoning strings for each decision.

    Args:
        state: PipelineState with profile filled.

    Returns:
        dict with "cleaning_plan" key.
    """
    profile = state.profile
    if profile is None:
        msg = "CleanerAgent: no profile in state"
        logger.error(msg)
        return {"errors": state.errors + [msg]}

    total_rows = profile.shape[0]
    duplicate_count = profile.duplicates.get("duplicate_count", 0)
    outlier_actions: dict[str, str] = {}
    reasoning: dict[str, str] = {}

    # ── Duplicate decision ──
    duplicate_action: str = "none"
    if duplicate_count > 0:
        dup_ratio = duplicate_count / total_rows if total_rows > 0 else 0
        if dup_ratio < 0.5:
            duplicate_action = "drop"
            reasoning["duplicates"] = (
                f"{duplicate_count} duplicate rows ({dup_ratio:.1%} of data) → "
                f"safe to drop"
            )
            logger.info(
                "CleanerAgent: duplicates=%d ratio=%.2f → drop",
                duplicate_count,
                dup_ratio,
            )
        else:
            duplicate_action = "review"
            reasoning["duplicates"] = (
                f"{duplicate_count} duplicate rows ({dup_ratio:.1%} of data) → "
                f"majority duplicates, flag for review"
            )
            logger.warning(
                "CleanerAgent: duplicates=%d ratio=%.2f → review",
                duplicate_count,
                dup_ratio,
            )
    else:
        reasoning["duplicates"] = "No duplicates found."

    # ── Outlier decisions per column ──
    for col, info in profile.outliers.items():
        outlier_count = info.get("outlier_count", 0)
        if outlier_count == 0:
            outlier_actions[col] = "none"
            continue

        outlier_ratio = outlier_count / total_rows if total_rows > 0 else 0
        if outlier_ratio < 0.05:
            outlier_actions[col] = "drop"
            reasoning[f"outlier_{col}"] = (
                f"{col}: {outlier_count} outliers ({outlier_ratio:.2%}) → "
                f"drop outlier rows"
            )
            logger.info(
                "CleanerAgent: %s outliers=%d ratio=%.4f → drop rows",
                col,
                outlier_count,
                outlier_ratio,
            )
        else:
            outlier_actions[col] = "cap"
            reasoning[f"outlier_{col}"] = (
                f"{col}: {outlier_count} outliers ({outlier_ratio:.2%}) → "
                f"cap/floor (winsorize) at bounds [{info.get('lower_bound', 0):.2f}, "
                f"{info.get('upper_bound', 0):.2f}]"
            )
            logger.info(
                "CleanerAgent: %s outliers=%d ratio=%.4f → cap/floor",
                col,
                outlier_count,
                outlier_ratio,
            )

    from app.agents.state import CleaningPlan

    cleaning_plan = CleaningPlan(
        duplicate_action=duplicate_action,
        outlier_actions=outlier_actions,
        reasoning=reasoning,
    )

    logger.info(
        "CleanerAgent: complete — duplicates=%s, %d columns with outlier actions",
        duplicate_action,
        sum(1 for v in outlier_actions.values() if v != "none"),
    )

    return {"cleaning_plan": cleaning_plan}
