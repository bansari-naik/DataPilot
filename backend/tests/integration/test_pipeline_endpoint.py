"""Integration tests for the pipeline API endpoints."""

import time

import pytest
from fastapi import status


class TestPipelineEndpoint:
    def test_trigger_run(self, test_client):
        """Upload CSV, trigger run, poll until completed, verify profile."""
        # Upload
        csv = b"x,y,z\n1,2,3\n4,5,6\n"
        up_resp = test_client.post(
            "/api/datasets/upload",
            files={"file": ("test.csv", csv, "text/csv")},
        )
        ds_id = up_resp.json()["dataset_id"]

        # Trigger run
        trig_resp = test_client.post("/api/pipeline/run", json={"dataset_id": ds_id})
        assert trig_resp.status_code == status.HTTP_201_CREATED
        run_id = trig_resp.json()["run_id"]

        # Poll for completion
        for _ in range(15):
            status_resp = test_client.get(f"/api/pipeline/run/{run_id}")
            data = status_resp.json()
            if data["status"] in ("completed", "failed"):
                break
            time.sleep(0.5)

        assert data["status"] == "completed", f"Run failed: {data}"

        # Verify all 4 steps (profiler, cleaner, preprocessor, explainer_agent) completed
        assert len(data["steps"]) == 4
        step_names = [s["step_name"] for s in data["steps"]]
        assert step_names == [
            "profiler",
            "cleaner",
            "preprocessor",
            "explainer_agent",
        ]
        for s in data["steps"]:
            assert s["status"] == "completed"
            assert s["result_json"] is not None

        profiler_step = data["steps"][0]
        assert '"shape": [2, 3]' in profiler_step["result_json"]

    def test_get_run_status(self, test_client):
        """GET run status returns correct structure for a completed run."""
        # Setup: upload + trigger
        csv = b"a,b\n1,2\n3,4\n"
        up_resp = test_client.post(
            "/api/datasets/upload",
            files={"file": ("test.csv", csv, "text/csv")},
        )
        ds_id = up_resp.json()["dataset_id"]
        trig_resp = test_client.post("/api/pipeline/run", json={"dataset_id": ds_id})
        run_id = trig_resp.json()["run_id"]

        # Wait for completion
        for _ in range(15):
            r = test_client.get(f"/api/pipeline/run/{run_id}")
            if r.json()["status"] in ("completed", "failed"):
                break
            time.sleep(0.5)

        resp = test_client.get(f"/api/pipeline/run/{run_id}")
        assert resp.status_code == status.HTTP_200_OK
        data = resp.json()
        assert data["id"] == run_id
        assert data["dataset_id"] == ds_id
        assert data["status"] == "completed"
        assert "created_at" in data
        assert "completed_at" in data

    def test_run_nonexistent_dataset(self, test_client):
        """Triggering a run on a nonexistent dataset returns 404."""
        resp = test_client.post(
            "/api/pipeline/run",
            json={"dataset_id": "nonexistent-id"},
        )
        assert resp.status_code == status.HTTP_404_NOT_FOUND

    def test_get_nonexistent_run(self, test_client):
        """GET on a nonexistent run returns 404."""
        resp = test_client.get("/api/pipeline/run/nonexistent-run")
        assert resp.status_code == status.HTTP_404_NOT_FOUND

    def test_get_run_steps(self, test_client):
        """GET run steps returns the profiler step with result."""
        csv = b"col\nvalue\n"
        up_resp = test_client.post(
            "/api/datasets/upload",
            files={"file": ("test.csv", csv, "text/csv")},
        )
        ds_id = up_resp.json()["dataset_id"]
        trig_resp = test_client.post("/api/pipeline/run", json={"dataset_id": ds_id})
        run_id = trig_resp.json()["run_id"]

        for _ in range(15):
            r = test_client.get(f"/api/pipeline/run/{run_id}")
            if r.json()["status"] in ("completed", "failed"):
                break
            time.sleep(0.5)

        resp = test_client.get(f"/api/pipeline/run/{run_id}/steps")
        assert resp.status_code == status.HTTP_200_OK
        steps = resp.json()
        assert len(steps) == 4
        step_names = [s["step_name"] for s in steps]
        assert "profiler" in step_names
        assert "cleaner" in step_names
        assert "preprocessor" in step_names
        assert "explainer_agent" in step_names
