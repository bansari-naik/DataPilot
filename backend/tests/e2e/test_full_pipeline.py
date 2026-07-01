"""End-to-end tests for the full pipeline with mocked Ollama.

These tests exercise the complete flow: upload CSV → trigger pipeline run →
poll for completion → verify all steps including the explainer_agent step.

The pipeline executes in a background task within the same process, so our
patches on ``app.agents.explainer_agent.OllamaClient`` remain active during
the execution of the background task.
"""

import json
import time

import pytest
from fastapi import status

from app.agents.state import ExplanationResult


class TestFullPipelineWithExplanation:
    """E2E tests that simulate a working Ollama LLM."""

    def test_full_pipeline_with_explanation(self, test_client, mocked_ollama_available):
        """Upload → trigger → poll → verify all steps including explanation."""
        # ── Upload CSV ──
        csv = b"x,y,z\n1,2,3\n4,5,6\n7,8,9\n"
        up_resp = test_client.post(
            "/api/datasets/upload",
            files={"file": ("test.csv", csv, "text/csv")},
        )
        assert up_resp.status_code == status.HTTP_201_CREATED
        ds_id = up_resp.json()["dataset_id"]

        # ── Trigger pipeline ──
        trig_resp = test_client.post("/api/pipeline/run", json={"dataset_id": ds_id})
        assert trig_resp.status_code == status.HTTP_201_CREATED
        run_id = trig_resp.json()["run_id"]

        # ── Poll for completion ──
        for _ in range(20):
            status_resp = test_client.get(f"/api/pipeline/run/{run_id}")
            data = status_resp.json()
            if data["status"] in ("completed", "failed"):
                break
            time.sleep(0.5)

        assert data["status"] == "completed", f"Pipeline run failed: {data}"

        # ── Verify all 4 steps ──
        assert len(data["steps"]) == 4
        step_names = [s["step_name"] for s in data["steps"]]
        assert step_names == [
            "profiler",
            "cleaner",
            "preprocessor",
            "explainer_agent",
        ]
        for s in data["steps"]:
            assert s["status"] == "completed", f"Step {s['step_name']} failed"

        # ── Verify explainer step specifically ──
        explainer_step = data["steps"][3]
        assert explainer_step["step_name"] == "explainer_agent"
        result = json.loads(explainer_step["result_json"])
        assert result["llm_available"] is True
        assert "dataset_summary" in result
        assert "column_explanations" in result
        assert "overall_recommendation" in result
        assert len(result["column_explanations"]) > 0

    def test_full_pipeline_with_target_column(
        self, test_client, mocked_ollama_available
    ):
        """Upload → trigger with target → poll → verify 5 steps including insight."""
        csv = b"feat1,feat2,target\n1.0,2.0,10\n2.0,3.0,20\n3.0,4.0,30\n4.0,5.0,40\n5.0,6.0,50\n6.0,7.0,60\n7.0,8.0,70\n8.0,9.0,80\n9.0,10.0,90\n10.0,11.0,100\n"
        up_resp = test_client.post(
            "/api/datasets/upload",
            files={"file": ("target_test.csv", csv, "text/csv")},
        )
        ds_id = up_resp.json()["dataset_id"]

        trig_resp = test_client.post(
            "/api/pipeline/run",
            json={"dataset_id": ds_id, "target_column": "target"},
        )
        assert trig_resp.status_code == status.HTTP_201_CREATED
        run_id = trig_resp.json()["run_id"]

        for _ in range(20):
            status_resp = test_client.get(f"/api/pipeline/run/{run_id}")
            data = status_resp.json()
            if data["status"] in ("completed", "failed"):
                break
            time.sleep(0.5)

        assert data["status"] == "completed", f"Pipeline run failed: {data}"

        # Should have 5 steps when target_column is provided
        assert len(data["steps"]) == 5
        step_names = [s["step_name"] for s in data["steps"]]
        assert step_names == [
            "profiler",
            "cleaner",
            "preprocessor",
            "insight_agent",
            "explainer_agent",
        ]

        # Verify insight_agent step
        insight_step = data["steps"][3]
        assert insight_step["status"] == "completed"
        insight_result = json.loads(insight_step["result_json"])
        assert "feature_importance" in insight_result
        assert "target_column" in insight_result

        # Verify explainer step
        explainer_step = data["steps"][4]
        assert explainer_step["status"] == "completed"
        assert explainer_step["result_json"] is not None

    def test_steps_endpoint_includes_explainer(
        self, test_client, mocked_ollama_available
    ):
        """GET /run/{run_id}/steps returns explainer_agent step."""
        csv = b"a,b\n1,2\n3,4\n"
        up_resp = test_client.post(
            "/api/datasets/upload",
            files={"file": ("steps_test.csv", csv, "text/csv")},
        )
        ds_id = up_resp.json()["dataset_id"]

        trig_resp = test_client.post("/api/pipeline/run", json={"dataset_id": ds_id})
        run_id = trig_resp.json()["run_id"]

        for _ in range(20):
            r = test_client.get(f"/api/pipeline/run/{run_id}")
            if r.json()["status"] in ("completed", "failed"):
                break
            time.sleep(0.5)

        resp = test_client.get(f"/api/pipeline/run/{run_id}/steps")
        assert resp.status_code == status.HTTP_200_OK
        steps = resp.json()
        assert len(steps) == 4
        step_names = [s["step_name"] for s in steps]
        assert "explainer_agent" in step_names


class TestFullPipelineLlmUnavailable:
    """E2E tests for graceful degradation when Ollama is unavailable."""

    def test_full_pipeline_llm_unavailable(
        self, test_client, mocked_ollama_unavailable
    ):
        """Pipeline completes even when Ollama is unavailable."""
        csv = b"col1,col2\n1,2\n3,4\n"
        up_resp = test_client.post(
            "/api/datasets/upload",
            files={"file": ("no_llm.csv", csv, "text/csv")},
        )
        ds_id = up_resp.json()["dataset_id"]

        trig_resp = test_client.post("/api/pipeline/run", json={"dataset_id": ds_id})
        run_id = trig_resp.json()["run_id"]

        for _ in range(20):
            status_resp = test_client.get(f"/api/pipeline/run/{run_id}")
            data = status_resp.json()
            if data["status"] in ("completed", "failed"):
                break
            time.sleep(0.5)

        assert data["status"] == "completed", f"Pipeline failed: {data}"

        # Verify explainer step exists and shows unavailable
        step_names = [s["step_name"] for s in data["steps"]]
        assert "explainer_agent" in step_names
        assert len(data["steps"]) == 4

        explainer_step = data["steps"][3]
        assert explainer_step["status"] == "completed"
        result = json.loads(explainer_step["result_json"])
        assert result["llm_available"] is False
        assert result["overall_recommendation"] == ""
