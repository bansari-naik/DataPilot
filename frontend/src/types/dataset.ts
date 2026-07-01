export interface DatasetResponse {
  id: string;
  filename: string;
  original_filename: string;
  uploaded_at: string;
  row_count: number;
  column_count: number;
  file_size_bytes: number;
}

export interface DatasetListResponse {
  datasets: DatasetResponse[];
}

export interface UploadResponse {
  dataset_id: string;
  message: string;
  profile: Record<string, unknown>;
}
