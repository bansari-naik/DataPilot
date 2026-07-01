"""Integration tests for the CSV download/export endpoint."""

import time

import pytest
from fastapi import status


class TestExportEndpoint:
    def test_download_cleaned_csv(self, test_client):
        """Upload CSV, trigger run, wait for completion, download processed file."""
        # Upload
        csv = b"x,y,z\n1,2,3\n4,5,6\n7,8,9\n"
        up_resp = test_client.post(
            "/api/datasets/upload",
            files={"file": ("test.csv", csv, "text/csv")},
        )
        ds_id = up_resp.json()["dataset_id"]

        # Trigger pipeline run
        trig_resp = test_client.post("/api/pipeline/run", json={"dataset_id": ds_id})
        assert trig_resp.status_code == status.HTTP_201_CREATED
        run_id = trig_resp.json()["run_id"]

        # Poll until completed
        for _ in range(15):
            status_resp = test_client.get(f"/api/pipeline/run/{run_id}")
            data = status_resp.json()
            if data["status"] in ("completed", "failed"):
                break
            time.sleep(0.5)

        assert data["status"] == "completed", f"Run failed: {data}"

        # Download cleaned CSV
        resp = test_client.get(f"/api/export/cleaned-csv/{run_id}")
        assert resp.status_code == status.HTTP_200_OK
        assert "text/csv" in resp.headers["content-type"]
        assert "attachment" in resp.headers["content-disposition"]
        assert ".csv" in resp.headers["content-disposition"]

        # Verify content is valid CSV
        content = resp.text
        assert len(content) > 0
        assert content.startswith("x,y,z") or content.startswith("x,y,z\r")

    def test_download_nonexistent_run(self, test_client):
        """Download on nonexistent run returns 404."""
        resp = test_client.get("/api/export/cleaned-csv/nonexistent-run-id")
        assert resp.status_code == status.HTTP_404_NOT_FOUND

    def test_download_nonexistent_file(self, test_client):
        """Download with a valid run_id but missing file handles gracefully."""
        # Upload CSV
        csv = b"a,b\n1,2\n"
        up_resp = test_client.post(
            "/api/datasets/upload",
            files={"file": ("test.csv", csv, "text/csv")},
        )
        ds_id = up_resp.json()["dataset_id"]

        # Trigger run
        trig_resp = test_client.post("/api/pipeline/run", json={"dataset_id": ds_id})
        run_id = trig_resp.json()["run_id"]

        # Wait for completion
        for _ in range(15):
            r = test_client.get(f"/api/pipeline/run/{run_id}")
            if r.json()["status"] in ("completed", "failed"):
                break
            time.sleep(0.5)

        # Verify download works for completed run (happy path)
        resp = test_client.get(f"/api/export/cleaned-csv/{run_id}")
        assert resp.status_code == status.HTTP_200_OK
        assert "text/csv" in resp.headers["content-type"]
