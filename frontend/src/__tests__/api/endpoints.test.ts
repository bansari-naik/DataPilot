import { describe, it, expect, vi, beforeEach } from "vitest";
import { listDatasets, getDataset, deleteDataset, triggerRun } from "@/api/endpoints";

const mockFetch = vi.fn();
(globalThis as any).fetch = mockFetch;

beforeEach(() => {
  mockFetch.mockReset();
});

describe("listDatasets", () => {
  it("returns dataset list on success", async () => {
    const mockResponse = { datasets: [{ id: "1", original_filename: "test.csv" }] };
    mockFetch.mockResolvedValueOnce({
      ok: true,
      headers: new Headers({ "content-type": "application/json" }),
      json: async () => mockResponse,
    });

    const result = await listDatasets();
    expect(result.datasets).toHaveLength(1);
    expect(result.datasets[0].original_filename).toBe("test.csv");
    expect(mockFetch).toHaveBeenCalledWith(
      expect.stringContaining("/datasets/"),
      expect.any(Object),
    );
  });

  it("throws ApiError on failure", async () => {
    mockFetch.mockResolvedValueOnce({
      ok: false,
      status: 500,
      headers: new Headers(),
      text: async () => "Server error",
    });

    await expect(listDatasets()).rejects.toThrow();
  });
});

describe("getDataset", () => {
  it("returns dataset by id", async () => {
    const mockResponse = { id: "42", original_filename: "data.csv", row_count: 100 };
    mockFetch.mockResolvedValueOnce({
      ok: true,
      headers: new Headers({ "content-type": "application/json" }),
      json: async () => mockResponse,
    });

    const result = await getDataset("42");
    expect(result.id).toBe("42");
    expect(result.row_count).toBe(100);
  });
});

describe("deleteDataset", () => {
  it("sends DELETE request", async () => {
    mockFetch.mockResolvedValueOnce({
      ok: true,
      headers: new Headers(),
    });

    await deleteDataset("1");
    expect(mockFetch).toHaveBeenCalledWith(
      expect.stringContaining("/datasets/1"),
      expect.objectContaining({ method: "DELETE" }),
    );
  });
});

describe("triggerRun", () => {
  it("posts dataset_id and returns run_id", async () => {
    mockFetch.mockResolvedValueOnce({
      ok: true,
      headers: new Headers({ "content-type": "application/json" }),
      json: async () => ({ run_id: "run-123" }),
    });

    const result = await triggerRun("ds-1");
    expect(result.run_id).toBe("run-123");
    expect(mockFetch).toHaveBeenCalledWith(
      expect.stringContaining("/pipeline/run"),
      expect.objectContaining({
        method: "POST",
        body: expect.stringContaining("ds-1"),
      }),
    );
  });
});
