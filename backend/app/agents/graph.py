"""LangGraph StateGraph builder for the DataPilot pipeline.

Compiles the agent graph by adding nodes and edges.
M6 graph: profiler_agent → cleaner_agent → preprocessor_agent
         └─ if target_column → insight_agent → explainer_agent → END
         └─ else → explainer_agent → END
"""

import logging
import time

from langgraph.graph import StateGraph

from app.agents.cleaner_agent import cleaner_agent
from app.agents.explainer_agent import explainer_agent
from app.agents.insight_agent import insight_agent
from app.agents.preprocessor_agent import preprocessor_agent
from app.agents.profiler_agent import profiler_agent
from app.agents.state import PipelineState

logger = logging.getLogger(__name__)


def _route_after_preprocessor(state: PipelineState) -> str:
    """Conditional edge after preprocessor.

    If target_column is set → insight_agent (which then goes to explainer).
    Otherwise → explainer_agent directly.
    """
    if state.target_column:
        logger.info(
            "Router: target_column='%s' → insight_agent → explainer_agent",
            state.target_column,
        )
        return "insight_agent"
    logger.info("Router: no target_column → explainer_agent")
    return "explainer_agent"


def build_pipeline_graph() -> StateGraph:
    """Construct and compile the LangGraph pipeline.

    Returns:
        A compiled StateGraph ready to invoke.
    """
    builder = StateGraph(PipelineState)

    # ── Nodes ──
    builder.add_node("profiler", profiler_agent)
    builder.add_node("cleaner", cleaner_agent)
    builder.add_node("preprocessor", preprocessor_agent)
    builder.add_node("insight_agent", insight_agent)
    builder.add_node("explainer_agent", explainer_agent)

    # ── Edges ──
    builder.set_entry_point("profiler")
    builder.add_edge("profiler", "cleaner")
    builder.add_edge("cleaner", "preprocessor")

    # Conditional edge after preprocessor:
    #   if target_column → insight_agent → explainer_agent → END
    #   else → explainer_agent → END
    builder.add_conditional_edges(
        "preprocessor",
        _route_after_preprocessor,
        {
            "insight_agent": "insight_agent",
            "explainer_agent": "explainer_agent",
        },
    )

    # insight_agent always flows to explainer_agent
    builder.add_edge("insight_agent", "explainer_agent")

    # explainer_agent is the finish point
    builder.set_finish_point("explainer_agent")

    # ── Compile ──
    graph = builder.compile()
    logger.info(
        "Pipeline graph compiled (profiler → cleaner → preprocessor → [insight?] → explainer)"
    )
    return graph


def run_pipeline(
    dataset_id: str,
    raw_df_path: str,
    target_column: str | None = None,
) -> PipelineState:
    """Convenience: build graph, invoke with initial state, return final state.

    Args:
        dataset_id: Dataset identifier.
        raw_df_path: Path to the raw CSV file.
        target_column: Optional target column name for InsightAgent.

    Returns:
        Final PipelineState after graph execution.
    """
    graph = build_pipeline_graph()

    initial_state = PipelineState(
        dataset_id=dataset_id,
        raw_df_path=raw_df_path,
        target_column=target_column or "",
    )

    logger.info(
        "Pipeline started: dataset=%s path=%s target=%s",
        dataset_id,
        raw_df_path,
        target_column or "(none)",
    )
    t0 = time.monotonic()

    final_state: PipelineState = graph.invoke(initial_state)

    elapsed = time.monotonic() - t0
    logger.info(
        "Pipeline completed: dataset=%s elapsed=%.2fs errors=%d",
        dataset_id,
        elapsed,
        len(final_state.get("errors", [])),
    )

    return final_state
