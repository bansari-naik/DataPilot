"""Unit tests for the LangGraph pipeline graph."""

import os
import tempfile

import pytest

from app.agents.graph import build_pipeline_graph, run_pipeline
from app.agents.state import PipelineState


class TestGraph:
    def test_graph_compiles(self):
        """Graph compiles without errors and has expected nodes."""
        graph = build_pipeline_graph()
        assert graph is not None
        node_names = list(graph.nodes.keys())
        assert "profiler" in node_names

    def test_graph_runs_profiler(self):
        """Full graph execution returns ProfileResult in final state."""
        tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False)
        tmp.write("a,b,c\n1.0,2.0,3.0\n4.0,5.0,6.0\n")
        tmp.close()

        result = run_pipeline(dataset_id="test", raw_df_path=tmp.name)

        os.unlink(tmp.name)

        profile = result.get("profile")
        assert profile is not None
        assert profile.shape == (2, 3)
        assert profile.dtypes["a"] == "numeric"

    def test_graph_handles_missing_file(self):
        """Graph gracefully handles a missing CSV file."""
        result = run_pipeline(dataset_id="test", raw_df_path="/nonexistent.csv")
        errors = result.get("errors", [])
        assert len(errors) > 0

    def test_graph_returns_modified_keys(self):
        """Final state contains keys modified during graph execution."""
        tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False)
        tmp.write("x,y\n1,2\n3,4\n")
        tmp.close()

        result = run_pipeline(dataset_id="test", raw_df_path=tmp.name)

        os.unlink(tmp.name)

        # LangGraph returns only the keys that were modified
        assert "dataset_id" in result
        assert "raw_df_path" in result
        assert "profile" in result
        assert "errors" in result
        assert result["profile"] is not None
        assert result["profile"].shape == (2, 2)
