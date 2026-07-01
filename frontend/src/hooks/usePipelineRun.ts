import { useState, useCallback, useRef } from "react";
import { triggerRun, getRunStatus } from "@/api/endpoints";
import type {
  RunStatus,
  RunStep,
  CleaningSuggestion,
  PreprocessingPlanResponse,
  FeatureImportanceResult,
  ExplanationResult,
} from "@/types/pipeline";
import type { ProfileResult } from "@/types/profile";

interface UsePipelineRunReturn {
  startRun: (datasetId: string, targetColumn?: string) => Promise<string>;
  pollStatus: (runId: string) => Promise<void>;
  runId: string | null;
  status: RunStatus | null;
  steps: RunStep[];
  profile: ProfileResult | null;
  cleaningPlan: CleaningSuggestion | null;
  preprocessingPlan: PreprocessingPlanResponse | null;
  featureImportance: FeatureImportanceResult | null;
  explanation: ExplanationResult | null;
  isPolling: boolean;
  error: string | null;
}

export function usePipelineRun(): UsePipelineRunReturn {
  const [runId, setRunId] = useState<string | null>(null);
  const [status, setStatus] = useState<RunStatus | null>(null);
  const [steps, setSteps] = useState<RunStep[]>([]);
  const [profile, setProfile] = useState<ProfileResult | null>(null);
  const [cleaningPlan, setCleaningPlan] = useState<CleaningSuggestion | null>(null);
  const [preprocessingPlan, setPreprocessingPlan] = useState<PreprocessingPlanResponse | null>(null);
  const [featureImportance, setFeatureImportance] = useState<FeatureImportanceResult | null>(null);
  const [explanation, setExplanation] = useState<ExplanationResult | null>(null);
  const [isPolling, setIsPolling] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const pollingRef = useRef<number | null>(null);

  const startRun = useCallback(
    async (datasetId: string, targetColumn?: string): Promise<string> => {
      setError(null);
      setProfile(null);
      setCleaningPlan(null);
      setPreprocessingPlan(null);
      setFeatureImportance(null);
      setExplanation(null);
      setSteps([]);

      console.debug(
        `[usePipelineRun] Starting run for dataset: ${datasetId} target: ${targetColumn ?? "(none)"}`,
      );
      const { run_id } = await triggerRun(datasetId, targetColumn);
      console.debug(`[usePipelineRun] Run started: ${run_id}`);
      setRunId(run_id);
      setStatus("running");
      return run_id;
    },
    [],
  );

  const pollStatus = useCallback(async (rid: string) => {
    setIsPolling(true);
    setError(null);

    const poll = async () => {
      try {
        console.debug(`[usePipelineRun] Polling run: ${rid}`);
        const response = await getRunStatus(rid);
        setStatus(response.status);
        setSteps(response.steps);

        console.debug(
          `[usePipelineRun] Status: ${response.status}, steps: ${response.steps.length}`,
        );

        if (response.status === "completed") {
          // Helper to parse result_json safely
          const parseResult = <T>(step: RunStep | undefined): T | null => {
            if (!step?.result_json) return null;
            try {
              return JSON.parse(step.result_json) as T;
            } catch {
              return null;
            }
          };

          // Extract profile from profiler step
          const profilerStep = response.steps.find(
            (s) => s.step_name === "profiler",
          );
          const profileData = parseResult<ProfileResult>(profilerStep);
          if (profileData) setProfile(profileData);

          // Extract cleaning plan from cleaner step
          const cleanerStep = response.steps.find(
            (s) => s.step_name === "cleaner",
          );
          const cleaningData = parseResult<CleaningSuggestion>(cleanerStep);
          if (cleaningData) setCleaningPlan(cleaningData);

          // Extract preprocessing plan from preprocessor step
          const preprocessorStep = response.steps.find(
            (s) => s.step_name === "preprocessor",
          );
          const preprocData = parseResult<PreprocessingPlanResponse>(preprocessorStep);
          if (preprocData) setPreprocessingPlan(preprocData);

          // Extract feature importance from insight_agent step
          const insightStep = response.steps.find(
            (s) => s.step_name === "insight_agent",
          );
          const insightData = parseResult<FeatureImportanceResult>(insightStep);
          if (insightData) setFeatureImportance(insightData);

          // Extract explanation from explainer_agent step
          const explainerStep = response.steps.find(
            (s) => s.step_name === "explainer_agent",
          );
          const explanationData = parseResult<ExplanationResult>(explainerStep);
          if (explanationData) setExplanation(explanationData);

          setIsPolling(false);
          return;
        }

        if (response.status === "failed") {
          const failedStep = response.steps.find((s) => s.error_message);
          setError(failedStep?.error_message ?? "Pipeline run failed");
          setIsPolling(false);
          return;
        }

        // Continue polling
        pollingRef.current = window.setTimeout(poll, 2000);
      } catch (err) {
        const message = err instanceof Error ? err.message : "Polling failed";
        console.debug(`[usePipelineRun] Poll error: ${message}`);
        setError(message);
        setIsPolling(false);
      }
    };

    poll();
  }, []);

  return {
    startRun,
    pollStatus,
    runId,
    status,
    steps,
    profile,
    cleaningPlan,
    preprocessingPlan,
    featureImportance,
    explanation,
    isPolling,
    error,
  };
}
