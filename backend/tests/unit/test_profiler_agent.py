"""Unit tests for ProfilerAgent."""

import os
import tempfile

import pandas as pd
import pytest

from app.agents.profiler_agent import profiler_agent
from app.agents.state import PipelineState


class TestProfilerAgent:
    def test_profiler_agent_with_csv(self):
        """ProfilerAgent returns correct ProfileResult for a valid CSV."""
        tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False)
        tmp.write("x,y,z\n1,2,3\n4,5,6\n")
        tmp.close()

        state = PipelineState(dataset_id="test", raw_df_path=tmp.name)
        result = profiler_agent(state)

        os.unlink(tmp.name)

        assert "errors" not in result or not result.get("errors")
        profile = result.get("profile")
        assert profile is not None
        assert profile.shape == (2, 3)
        assert profile.dtypes == {"x": "numeric", "y": "numeric", "z": "numeric"}
        assert profile.nulls["x"]["null_count"] == 0
        assert profile.duplicates["duplicate_count"] == 0

    def test_profiler_agent_empty_df(self):
        """ProfilerAgent handles a CSV with only headers."""
        tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False)
        tmp.write("a,b\n")
        tmp.close()

        state = PipelineState(dataset_id="test", raw_df_path=tmp.name)
        result = profiler_agent(state)

        os.unlink(tmp.name)

        profile = result.get("profile")
        assert profile is not None
        assert profile.shape == (0, 2)
        assert profile.dtypes == {"a": "text", "b": "text"}

    def test_profiler_agent_missing_file(self):
        """ProfilerAgent returns error when file is missing."""
        state = PipelineState(dataset_id="test", raw_df_path="/nonexistent/file.csv")
        result = profiler_agent(state)
        errors = result.get("errors", [])
        assert len(errors) > 0
        assert "not found" in errors[0].lower()

    def test_profiler_agent_empty_path(self):
        """ProfilerAgent returns error when raw_df_path is empty."""
        state = PipelineState(dataset_id="test", raw_df_path="")
        result = profiler_agent(state)
        errors = result.get("errors", [])
        assert len(errors) > 0
