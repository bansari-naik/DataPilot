import { request } from "./client";
import type { DatasetResponse, DatasetListResponse, UploadResponse } from "@/types/dataset";
import type { RunStatusResponse } from "@/types/pipeline";

const API_BASE = import.meta.env.VITE_API_BASE || "/api";

export function uploadDataset(
  file: File,
  onProgress?: (pct: number) => void,
): Promise<UploadResponse> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();

    xhr.upload.addEventListener("progress", (event) => {
      if (event.lengthComputable && onProgress) {
        const pct = Math.round((event.loaded / event.total) * 100);
        onProgress(pct);
      }
    });

    xhr.addEventListener("load", () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        try {
          const data = JSON.parse(xhr.responseText);
          resolve(data);
        } catch {
          reject(new Error("Invalid JSON response"));
        }
      } else {
        reject(new Error(`Upload failed: ${xhr.status} ${xhr.statusText}`));
      }
    });

    xhr.addEventListener("error", () => {
      reject(new Error("Network error during upload"));
    });

    xhr.open("POST", `${API_BASE}/datasets/upload`);
    const formData = new FormData();
    formData.append("file", file);
    xhr.send(formData);
  });
}

export function listDatasets(): Promise<DatasetListResponse> {
  return request<DatasetListResponse>("/datasets/");
}

export function getDataset(id: string): Promise<DatasetResponse> {
  return request<DatasetResponse>(`/datasets/${id}`);
}

export function deleteDataset(id: string): Promise<void> {
  return request<void>(`/datasets/${id}`, { method: "DELETE" });
}

export function triggerRun(
  datasetId: string,
  targetColumn?: string,
): Promise<{ run_id: string }> {
  const body: Record<string, unknown> = { dataset_id: datasetId };
  if (targetColumn) {
    body.target_column = targetColumn;
  }
  return request<{ run_id: string }>("/pipeline/run", {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export function getRunStatus(runId: string): Promise<RunStatusResponse> {
  return request<RunStatusResponse>(`/pipeline/run/${runId}`);
}
