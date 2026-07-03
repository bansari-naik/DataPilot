import { useState, useEffect, useCallback } from "react";
import { getDataset } from "@/api/endpoints";
import { usePipelineRun } from "./usePipelineRun";
import { usePipelineSSE } from "./usePipelineSSE";
import type { DatasetResponse } from "@/types/dataset";
import type { ProfileResult } from "@/types/profile";
import type {
  CleaningSuggestion,
  PreprocessingPlanResponse,
  FeatureImportanceResult,
  ExplanationResult,
  RunStep,
} from "@/types/pipeline";

interface UseDatasetReturn {
  dataset: DatasetResponse | null;
  profile: ProfileResult | null;
  cleaningPlan: CleaningSuggestion | null;
  preprocessingPlan: PreprocessingPlanResponse | null;
  featureImportance: FeatureImportanceResult | null;
  explanation: ExplanationResult | null;
  runId: string | null;
  isLoading: boolean;
  error: string | null;
  refetch: () => void;
  triggerWithTarget: (targetColumn: string) => Promise<void>;
  currentStep: string | null;
  pipelineSteps: RunStep[];
}

export function useDataset(datasetId: string | undefined): UseDatasetReturn {
  const [dataset, setDataset] = useState<DatasetResponse | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const {
    startRun,
    pollStatus,
    profile,
    cleaningPlan,
    preprocessingPlan,
    featureImportance,
    explanation,
    runId,
    isPolling,
  } = usePipelineRun();

  const {
    currentStep,
    steps: pipelineSteps,
  } = usePipelineSSE(runId);

  const fetch = useCallback(async () => {
    if (!datasetId) return;

    setIsLoading(true);
    setError(null);

    try {
      console.debug(`[useDataset] Fetching dataset: ${datasetId}`);
      const ds = await getDataset(datasetId);
      setDataset(ds);

      // Trigger pipeline run (without target column — just profiling + preprocessing)
      console.debug(`[useDataset] Triggering pipeline run`);
      const rid = await startRun(datasetId);
      await pollStatus(rid);
    } catch (err) {
      const message =
        err instanceof Error ? err.message : "Failed to load dataset";
      console.debug(`[useDataset] Error: ${message}`);
      setError(message);
    } finally {
      setIsLoading(false);
    }
  }, [datasetId, startRun, pollStatus]);

  const triggerWithTarget = useCallback(
    async (targetColumn: string) => {
      if (!datasetId) return;
      setIsLoading(true);
      setError(null);
      try {
        console.debug(
          `[useDataset] Triggering pipeline run with target: ${targetColumn}`,
        );
        const rid = await startRun(datasetId, targetColumn);
        await pollStatus(rid);
      } catch (err) {
        const message =
          err instanceof Error ? err.message : "Failed to run insights";
        console.debug(`[useDataset] Error: ${message}`);
        setError(message);
      } finally {
        setIsLoading(false);
      }
    },
    [datasetId, startRun, pollStatus],
  );

  useEffect(() => {
    fetch();
  }, [fetch]);

  return {
    dataset,
    profile,
    cleaningPlan,
    preprocessingPlan,
    featureImportance,
    explanation,
    runId,
    isLoading: isLoading || isPolling,
    error,
    refetch: fetch,
    triggerWithTarget,
    currentStep,
    pipelineSteps,
  };
}
