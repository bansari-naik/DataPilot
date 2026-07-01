export interface NullInfo {
  null_count: number;
  null_pct: number;
}

export interface OutlierInfo {
  lower_bound: number;
  upper_bound: number;
  outlier_count: number;
  outlier_indices: number[];
}

export interface ProfileResult {
  shape: [number, number];
  dtypes: Record<string, string>;
  nulls: Record<string, NullInfo>;
  duplicates: {
    duplicate_count: number;
    duplicate_rows: number[];
  };
  outliers: Record<string, OutlierInfo>;
  correlation_matrix: Record<string, Record<string, number>> | null;
}
