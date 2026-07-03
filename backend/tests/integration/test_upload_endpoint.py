"""Integration tests for the dataset upload API endpoint."""

import io

import pandas as pd
import pytest
from fastapi import status


class TestUploadEndpoint:
    def test_upload_valid_csv(self, test_client):
        """Upload a valid CSV and verify the response."""
        csv_content = b"a,b,c\n1,2,3\n4,5,6\n"
        response = test_client.post(
            "/api/datasets/upload",
            files={"file": ("test.csv", csv_content, "text/csv")},
        )
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert "dataset_id" in data
        assert data["message"] == "Dataset uploaded and profiled successfully."
        assert data["profile"] is not None
        assert data["profile"]["shape"] == [2, 3]

    def test_upload_invalid_extension(self, test_client):
        """Upload a non-CSV file and verify 400 error."""
        response = test_client.post(
            "/api/datasets/upload",
            files={"file": ("data.txt", b"a,b\n1,2", "text/plain")},
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "extension" in response.json()["detail"].lower()

    def test_upload_empty_file(self, test_client):
        """Upload an empty CSV and verify 422 error (can't profile empty)."""
        response = test_client.post(
            "/api/datasets/upload",
            files={"file": ("empty.csv", b"", "text/csv")},
        )
        # Empty file should fail during pandas read
        assert response.status_code in (
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_upload_then_list(self, test_client):
        """Upload a CSV and verify it appears in the list."""
        csv_content = b"x,y\n1,2\n3,4\n"
        upload_resp = test_client.post(
            "/api/datasets/upload",
            files={"file": ("list_test.csv", csv_content, "text/csv")},
        )
        ds_id = upload_resp.json()["dataset_id"]

        list_resp = test_client.get("/api/datasets/")
        assert list_resp.status_code == status.HTTP_200_OK
        ids = [ds["id"] for ds in list_resp.json()["datasets"]]
        assert ds_id in ids

    def test_upload_then_get(self, test_client):
        """Upload a CSV and retrieve its metadata."""
        csv_content = b"x,y\n1,2\n3,4\n"
        upload_resp = test_client.post(
            "/api/datasets/upload",
            files={"file": ("get_test.csv", csv_content, "text/csv")},
        )
        ds_id = upload_resp.json()["dataset_id"]

        get_resp = test_client.get(f"/api/datasets/{ds_id}")
        assert get_resp.status_code == status.HTTP_200_OK
        assert get_resp.json()["original_filename"] == "get_test.csv"
        assert get_resp.json()["row_count"] == 2
        assert get_resp.json()["column_count"] == 2

    def test_upload_then_delete(self, test_client):
        """Upload a CSV and delete it."""
        csv_content = b"x,y\n1,2\n"
        upload_resp = test_client.post(
            "/api/datasets/upload",
            files={"file": ("del_test.csv", csv_content, "text/csv")},
        )
        ds_id = upload_resp.json()["dataset_id"]

        del_resp = test_client.delete(f"/api/datasets/{ds_id}")
        assert del_resp.status_code == status.HTTP_200_OK
        assert del_resp.json()["success"] is True

        # Verify it's gone
        get_resp = test_client.get(f"/api/datasets/{ds_id}")
        assert get_resp.status_code == status.HTTP_404_NOT_FOUND

    def test_delete_nonexistent(self, test_client):
        """Delete a non-existent dataset returns 404."""
        resp = test_client.delete("/api/datasets/nonexistent-id")
        assert resp.status_code == status.HTTP_404_NOT_FOUND

    def test_get_nonexistent(self, test_client):
        """Get a non-existent dataset returns 404."""
        resp = test_client.get("/api/datasets/nonexistent-id")
        assert resp.status_code == status.HTTP_404_NOT_FOUND

    def test_upload_profile_shape(self, test_client):
        """Verify profiling returns correct shape and dtypes."""
        csv_content = b"num,cat,date\n1,a,2021-01-01\n2,b,2021-01-02\n3,c,2021-01-03\n"
        resp = test_client.post(
            "/api/datasets/upload",
            files={"file": ("profile_test.csv", csv_content, "text/csv")},
        )
        profile = resp.json()["profile"]
        assert profile["shape"] == [3, 3]
        assert profile["dtypes"]["num"] == "numeric"
        assert profile["nulls"]["num"]["null_count"] == 0
        assert profile["duplicates"]["duplicate_count"] == 0

    def test_upload_large_file_returns_413(self, test_client, monkeypatch):
        """Override max upload size to 1 byte and verify 413."""
        from app.config import settings as app_settings

        monkeypatch.setattr(app_settings, "max_upload_size_mb", 0.000001)  # ~1 byte

        csv_content = b"x,y\n" + b"1,2\n" * 100  # large enough
        resp = test_client.post(
            "/api/datasets/upload",
            files={"file": ("big.csv", csv_content, "text/csv")},
        )
        assert resp.status_code == status.HTTP_413_CONTENT_TOO_LARGE

    # ── Column Distribution Tests ─────────────────────────────────

    def test_column_distribution_numeric(self, test_client):
        """Distribution for a numeric column returns histogram bins."""
        csv = b"num,cat\n1.0,a\n2.0,b\n3.0,c\n4.0,a\n5.0,b\n"
        up = test_client.post(
            "/api/datasets/upload", files={"file": ("dist.csv", csv, "text/csv")}
        )
        ds_id = up.json()["dataset_id"]

        resp = test_client.get(f"/api/datasets/{ds_id}/column/num/distribution")
        assert resp.status_code == status.HTTP_200_OK
        data = resp.json()
        assert data["column"] == "num"
        assert data["dtype"] == "numeric"
        assert data["histogram"] is not None
        assert len(data["histogram"]) > 0
        assert "bin_start" in data["histogram"][0]
        assert "bin_end" in data["histogram"][0]
        assert "count" in data["histogram"][0]
        assert data["total_count"] == 5

    def test_column_distribution_categorical(self, test_client):
        """Distribution for a categorical column returns value counts."""
        csv = b"num,cat\na,x\nb,y\nc,x\nd,y\ne,z\n"
        up = test_client.post(
            "/api/datasets/upload", files={"file": ("cat_dist.csv", csv, "text/csv")}
        )
        ds_id = up.json()["dataset_id"]

        resp = test_client.get(f"/api/datasets/{ds_id}/column/cat/distribution")
        assert resp.status_code == status.HTTP_200_OK
        data = resp.json()
        assert data["column"] == "cat"
        assert data["dtype"] == "categorical"
        assert data["value_counts"] is not None
        assert len(data["value_counts"]) > 0
        assert "value" in data["value_counts"][0]
        assert "count" in data["value_counts"][0]
        assert data["total_count"] == 5

    def test_column_distribution_nonexistent_column(self, test_client):
        """Distribution for a nonexistent column returns 404."""
        csv = b"a,b\n1,2\n"
        up = test_client.post(
            "/api/datasets/upload", files={"file": ("badcol.csv", csv, "text/csv")}
        )
        ds_id = up.json()["dataset_id"]

        resp = test_client.get(f"/api/datasets/{ds_id}/column/nonexistent/distribution")
        assert resp.status_code == status.HTTP_404_NOT_FOUND

    def test_column_stats_numeric(self, test_client):
        """Stats endpoint returns correct summary statistics."""
        csv = b"val\n1\n2\n3\n4\n5\n6\n7\n8\n9\n10\n"
        up = test_client.post(
            "/api/datasets/upload", files={"file": ("stats.csv", csv, "text/csv")}
        )
        ds_id = up.json()["dataset_id"]

        resp = test_client.get(f"/api/datasets/{ds_id}/column/val/stats")
        assert resp.status_code == status.HTTP_200_OK
        data = resp.json()
        assert data["column"] == "val"
        assert data["min"] == 1.0
        assert data["max"] == 10.0
        assert data["median"] is not None
        assert data["q1"] is not None
        assert data["q3"] is not None
        assert data["mean"] is not None
        assert data["null_count"] == 0
        assert data["total_count"] == 10

    def test_column_stats_non_numeric_returns_400(self, test_client):
        """Stats for a non-numeric column returns 400."""
        csv = b"txt\nhello\nworld\n"
        up = test_client.post(
            "/api/datasets/upload", files={"file": ("nonnum.csv", csv, "text/csv")}
        )
        ds_id = up.json()["dataset_id"]

        resp = test_client.get(f"/api/datasets/{ds_id}/column/txt/stats")
        assert resp.status_code == status.HTTP_400_BAD_REQUEST

    def test_column_stats_nonexistent_dataset(self, test_client):
        """Stats for nonexistent dataset returns 404."""
        resp = test_client.get("/api/datasets/fake-id/column/x/stats")
        assert resp.status_code == status.HTTP_404_NOT_FOUND

    def test_null_matrix_endpoint(self, test_client):
        """Null matrix returns sampled boolean matrix."""
        csv = b"a,b,c\n1,,3\n,5,6\n7,8,\n"
        up = test_client.post(
            "/api/datasets/upload", files={"file": ("nullmat.csv", csv, "text/csv")}
        )
        ds_id = up.json()["dataset_id"]

        resp = test_client.get(f"/api/datasets/{ds_id}/null-matrix?max_rows=10")
        assert resp.status_code == status.HTTP_200_OK
        data = resp.json()
        assert "columns" in data
        assert "null_matrix" in data
        assert len(data["columns"]) == 3  # a, b, c
        assert len(data["null_matrix"]) == 3  # 3 rows
        assert len(data["null_matrix"][0]) == 3  # 3 cols per row
        assert data["total_rows"] == 3
        assert data["sampled_rows"] == 3
