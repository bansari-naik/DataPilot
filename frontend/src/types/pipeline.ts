export type RunStatus = "pending" | "running" | "completed" | "failed";

export interface RunStep {
  id: string;
  run_id?: string;
  step_name: string;
  status: RunStatus;
  result_json: string | null;
  error_message: string | null;
  started_at: string | null;
  completed_at: string | null;
}

export interface RunStatusResponse {
  id: string;
  run_id?: string;
  dataset_id: string;
  status: RunStatus;
  created_at: string;
  completed_at: string | null;
  steps: RunStep[];
}

export interface CleaningSuggestion {
  duplicate_action: string;
  outlier_actions: Record<string, string>;
  reasoning: Record<string, string>;
}

export interface PreprocessingPlanResponse {
  encoding_strategies: Record<string, string>;
  scaling_strategies: Record<string, string>;
  datetime_features: Record<string, string[]>;
  confidence?: Record<string, { encoding?: number; scaling?: number }>;
}

// ── Explanation / LLM (M6) ──

export interface SseEvent {
  event: "step-started" | "step-completed" | "step-failed" | "run-completed" | "run-failed";
  data: Record<string, unknown>;
}

export interface StepProgress {
  step_name: string;
  status: "pending" | "running" | "completed" | "failed";
  message?: string;
}

export interface ExplanationResult {
  dataset_summary: string;
  column_explanations: Array<{
    column: string;
    issue_found: string;
    action_taken: string;
    reasoning: string;
    alternative_considered?: string;
    why_rejected?: string;
  }>;
  overall_recommendation: string;
  llm_available: boolean;
  llm_model: string | null;
}

// ── Feature Importance / Insights (M5) ──

export interface FeatureImportanceResult {
  target_column: string;
  task: "regression" | "classification";
  metrics: Record<string, number>;
  feature_importance: Record<string, number>;
  shap_values: number[][];
  shap_expected_value: number;
  feature_names: string[];
}
