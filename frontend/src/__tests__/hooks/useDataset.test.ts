import { describe, it, expect, vi, beforeEach } from "vitest";
import { renderHook, waitFor } from "@testing-library/react";
import { useDataset } from "@/hooks/useDataset";

// Mock all the API functions
vi.mock("@/api/endpoints", () => ({
  getDataset: vi.fn(),
  triggerRun: vi.fn(),
  getRunStatus: vi.fn(),
}));

import { getDataset, triggerRun, getRunStatus } from "@/api/endpoints";

const mockGetDataset = getDataset as unknown as ReturnType<typeof vi.fn>;
const mockTriggerRun = triggerRun as unknown as ReturnType<typeof vi.fn>;
const mockGetRunStatus = getRunStatus as unknown as ReturnType<typeof vi.fn>;

beforeEach(() => {
  mockGetDataset.mockReset();
  mockTriggerRun.mockReset();
  mockGetRunStatus.mockReset();
});

describe("useDataset", () => {
  it("loads dataset, triggers run, polls and returns profile", async () => {
    const mockDataset = { id: "1", original_filename: "test.csv", row_count: 10, column_count: 3 };
    const mockProfileResult = {
      shape: [10, 3],
      dtypes: { col1: "int64" },
      nulls: {},
      duplicates: { duplicate_count: 0, duplicate_rows: [] },
      outliers: {},
      correlation_matrix: null,
    };

    mockGetDataset.mockResolvedValueOnce(mockDataset);
    mockTriggerRun.mockResolvedValueOnce({ run_id: "run-1" });

    // First poll returns running, second returns completed with profile
    mockGetRunStatus
      .mockResolvedValueOnce({
        run_id: "run-1",
        dataset_id: "1",
        status: "running",
        created_at: new Date().toISOString(),
        completed_at: null,
        steps: [],
      })
      .mockResolvedValueOnce({
        run_id: "run-1",
        dataset_id: "1",
        status: "completed",
        created_at: new Date().toISOString(),
        completed_at: new Date().toISOString(),
        steps: [
          {
            id: "step-1",
            run_id: "run-1",
            step_name: "profiler",
            status: "completed",
            result: mockProfileResult,
            error_message: null,
            started_at: new Date().toISOString(),
            completed_at: new Date().toISOString(),
          },
        ],
      });

    const { result } = renderHook(() => useDataset("1"));

    // Wait for loading to finish
    await waitFor(
      () => {
        expect(result.current.isLoading).toBe(false);
      },
      { timeout: 5000 },
    );

    expect(result.current.dataset?.id).toBe("1");
    expect(result.current.profile?.shape).toEqual([10, 3]);
    expect(result.current.error).toBeNull();
  });

  it("handles fetch error", async () => {
    mockGetDataset.mockRejectedValueOnce(new Error("Dataset not found"));

    const { result } = renderHook(() => useDataset("1"));

    await waitFor(
      () => {
        expect(result.current.isLoading).toBe(false);
      },
      { timeout: 5000 },
    );

    expect(result.current.dataset).toBeNull();
    expect(result.current.error).toBe("Dataset not found");
  });
});
