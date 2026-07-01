import { useState, useCallback } from "react";
import { uploadDataset } from "@/api/endpoints";
import type { UploadResponse } from "@/types/dataset";

interface UseUploadReturn {
  upload: (file: File) => Promise<UploadResponse>;
  isUploading: boolean;
  progress: number;
  error: string | null;
  result: UploadResponse | null;
}

export function useUpload(): UseUploadReturn {
  const [isUploading, setIsUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<UploadResponse | null>(null);

  const upload = useCallback(async (file: File): Promise<UploadResponse> => {
    setIsUploading(true);
    setProgress(0);
    setError(null);
    setResult(null);

    console.debug(`[useUpload] Starting upload: ${file.name} (${file.size} bytes)`);

    try {
      const response = await uploadDataset(file, (pct: number) => {
        setProgress(pct);
        console.debug(`[useUpload] Progress: ${pct}%`);
      });
      console.debug(`[useUpload] Upload complete:`, response);
      setResult(response);
      return response;
    } catch (err) {
      const message = err instanceof Error ? err.message : "Upload failed";
      console.debug(`[useUpload] Error: ${message}`);
      setError(message);
      throw err;
    } finally {
      setIsUploading(false);
    }
  }, []);

  return { upload, isUploading, progress, error, result };
}
