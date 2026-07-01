import { describe, it, expect, vi, beforeEach } from "vitest";
import { renderHook, act } from "@testing-library/react";
import { useUpload } from "@/hooks/useUpload";

// Mock the uploadDataset function
vi.mock("@/api/endpoints", () => ({
  uploadDataset: vi.fn(),
}));

import { uploadDataset } from "@/api/endpoints";

const mockUpload = uploadDataset as unknown as ReturnType<typeof vi.fn>;

beforeEach(() => {
  mockUpload.mockReset();
});

describe("useUpload", () => {
  it("starts with idle state", () => {
    const { result } = renderHook(() => useUpload());

    expect(result.current.isUploading).toBe(false);
    expect(result.current.progress).toBe(0);
    expect(result.current.error).toBeNull();
    expect(result.current.result).toBeNull();
  });

  it("transitions to uploading then success", async () => {
    const mockResponse = { dataset_id: "1", message: "ok", profile: {} } as any;
    mockUpload.mockResolvedValueOnce(mockResponse);

    const { result } = renderHook(() => useUpload());
    const file = new File(["a,b,c\n1,2,3"], "test.csv", { type: "text/csv" });

    let promise: Promise<any>;
    act(() => {
      promise = result.current.upload(file);
    });

    // Should be uploading
    expect(result.current.isUploading).toBe(true);

    await act(async () => {
      await promise;
    });

    expect(result.current.isUploading).toBe(false);
    expect(result.current.result?.dataset_id).toBe("1");
    expect(result.current.error).toBeNull();
  });

  it("captures error on failure", async () => {
    mockUpload.mockRejectedValueOnce(new Error("Network error"));

    const { result } = renderHook(() => useUpload());
    const file = new File(["a,b,c"], "test.csv", { type: "text/csv" });

    await act(async () => {
      try {
        await result.current.upload(file);
      } catch {
        // expected
      }
    });

    expect(result.current.isUploading).toBe(false);
    expect(result.current.error).toBe("Network error");
  });
});
