"""Integration tests for the SSE event stream endpoint.

Tests that:
  - Events arrive in correct step order
  - Completed runs return events immediately
  - Nonexistent run returns 404
  - Step events match persisted RunStep data
"""

import json
import time

import pytest
from fastapi import status


def _parse_sse_events(response_text: str) -> list[dict]:
    """Parse SSE-formatted text into a list of event dicts."""
    events = []
    current_event = None
    for line in response_text.strip().split("\n"):
        if line.startswith("event: "):
            if current_event:
                events.append(current_event)
            current_event = {"event": line[7:], "data": {}}
        elif line.startswith("data: ") and current_event is not None:
            try:
                current_event["data"] = json.loads(line[6:])
            except json.JSONDecodeError:
                current_event["data"] = {"raw": line[6:]}
    if current_event:
        events.append(current_event)
    return events


class TestSseEndpoint:
    def test_sse_nonexistent_run_returns_404(self, test_client):
        """SSE on a nonexistent run should return 404."""
        resp = test_client.get("/api/pipeline/run/nonexistent-run/stream")
        assert resp.status_code == status.HTTP_404_NOT_FOUND

    def test_sse_completed_run_returns_immediately(self, test_client):
        """SSE on a completed run should emit all events immediately and close."""
        # Upload + trigger
        csv = b"x,y,z\n1,2,3\n4,5,6\n"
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

        # Now connect to SSE
        resp = test_client.get(f"/api/pipeline/run/{run_id}/stream")
        assert resp.status_code == status.HTTP_200_OK
        assert "text/event-stream" in resp.headers.get("content-type", "")

        events = _parse_sse_events(resp.text)
        assert len(events) > 0

        # Final event should be run-completed
        assert events[-1]["event"] == "run-completed"
        assert events[-1]["data"]["status"] == "completed"

        # Should have step-completed events for profiler, cleaner, preprocessor, explainer
        step_events = [e for e in events if e["event"] == "step-completed"]
        step_names = [e["data"]["step_name"] for e in step_events]
        assert "profiler" in step_names
        assert "cleaner" in step_names
        assert "preprocessor" in step_names
        assert "explainer_agent" in step_names

    def test_sse_streams_events_in_order(self, test_client):
        """SSE events should arrive in correct order (step-started first, then step-completed)."""
        csv = b"a,b\n1,2\n3,4\n"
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

        resp = test_client.get(f"/api/pipeline/run/{run_id}/stream")
        events = _parse_sse_events(resp.text)

        # Verify step-completed events come before run-completed
        step_completed_indices = [
            i for i, e in enumerate(events) if e["event"] == "step-completed"
        ]
        run_completed_index = next(
            i for i, e in enumerate(events) if e["event"] == "run-completed"
        )

        assert all(i < run_completed_index for i in step_completed_indices)

    def test_sse_step_matches_persisted_run_step(self, test_client):
        """SSE step events should match the persisted RunStep data."""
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

        # Get persisted steps
        run_resp = test_client.get(f"/api/pipeline/run/{run_id}")
        persisted_steps = run_resp.json()["steps"]

        # Get SSE events
        sse_resp = test_client.get(f"/api/pipeline/run/{run_id}/stream")
        sse_events = _parse_sse_events(sse_resp.text)

        # For each persisted completed step, there should be a matching SSE step-completed
        completed_persisted = [s for s in persisted_steps if s["status"] == "completed"]
        sse_step_names = {
            e["data"]["step_name"] for e in sse_events if e["event"] == "step-completed"
        }

        for step in completed_persisted:
            assert step["step_name"] in sse_step_names, (
                f"SSE missing step-completed for {step['step_name']}"
            )
