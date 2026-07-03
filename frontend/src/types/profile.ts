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

export interface LeakageWarning {
  column: string;
  warning_type: string;
  detail: string;
  score: number;
  dominant_value?: string;
  prevalence_pct?: number;
  col_1?: string;
  col_2?: string;
  similarity?: number;
  metric?: string;
  target_column?: string;
  risk_type?: string;
}

export interface HealthScore {
  overall: number;
  completeness: number;
  duplicate_rate: number;
  outlier_rate: number;
  leakage_risk: number;
  correlation_quality: number;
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
  leakage_warnings?: LeakageWarning[];
  health_score?: HealthScore;
}
