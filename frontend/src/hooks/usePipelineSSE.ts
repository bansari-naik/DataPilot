import { useState, useEffect, useRef, useCallback } from "react";
import { getRunStatus } from "@/api/endpoints";
import type {
  RunStatus,
  RunStep,
  StepProgress,
} from "@/types/pipeline";

const STEP_ORDER = [
  "profiler",
  "cleaner",
  "preprocessor",
  "insight_agent",
  "explainer_agent",
];

const API_BASE = import.meta.env.VITE_API_BASE || "/api";

interface UsePipelineSSEReturn {
  steps: RunStep[];
  currentStep: string | null;
  status: RunStatus | null;
  error: string | null;
  isLive: boolean;
}

export function usePipelineSSE(runId: string | null): UsePipelineSSEReturn {
  const [steps, setSteps] = useState<RunStep[]>([]);
  const [currentStep, setCurrentStep] = useState<string | null>(null);
  const [status, setStatus] = useState<RunStatus | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isLive, setIsLive] = useState(false);
  const eventSourceRef = useRef<EventSource | null>(null);
  const pollingRef = useRef<number | null>(null);

  const fallbackToPolling = useCallback(async () => {
    if (!runId) return;

    setIsLive(false);
    console.debug(`[usePipelineSSE] Falling back to polling for run ${runId}`);

    const poll = async () => {
      try {
        const response = await getRunStatus(runId);
        setStatus(response.status);
        setSteps(response.steps);

        // Determine current step from step statuses
        const sortedSteps = [...response.steps].sort(
          (a, b) => STEP_ORDER.indexOf(a.step_name) - STEP_ORDER.indexOf(b.step_name),
        );
        const runningStep = sortedSteps.find((s) => s.status === "pending" || s.status === "running");
        setCurrentStep(runningStep?.step_name ?? null);

        if (response.status === "completed" || response.status === "failed") {
          setCurrentStep(null);
          return;
        }

        pollingRef.current = window.setTimeout(poll, 2000);
      } catch (err) {
        const message = err instanceof Error ? err.message : "Polling failed";
        setError(message);
      }
    };

    poll();
  }, [runId]);

  useEffect(() => {
    if (!runId) return;

    // Check if EventSource is available
    if (typeof EventSource === "undefined") {
      fallbackToPolling();
      return;
    }

    const url = `${API_BASE}/pipeline/run/${runId}/stream`;
    console.debug(`[usePipelineSSE] Connecting to SSE: ${url}`);
    setIsLive(true);

    const es = new EventSource(url);
    eventSourceRef.current = es;

    es.addEventListener("step-started", (event: MessageEvent) => {
      try {
        const data = JSON.parse(event.data);
        setCurrentStep(data.step_name);
      } catch {
        // ignore parse errors
      }
    });

    es.addEventListener("step-completed", (event: MessageEvent) => {
      try {
        const data = JSON.parse(event.data);
        setSteps((prev) => {
          const existing = prev.find((s) => s.step_name === data.step_name);
          if (existing) {
            return prev.map((s) =>
              s.step_name === data.step_name
                ? { ...s, status: "completed" as const }
                : s,
            );
          }
          return [
            ...prev,
            {
              id: data.step_name,
              step_name: data.step_name,
              status: "completed" as const,
              result_json: null,
              error_message: null,
              started_at: null,
              completed_at: data.timestamp || null,
            },
          ];
        });
        setCurrentStep((prev) => (prev === data.step_name ? null : prev));
      } catch {
        // ignore parse errors
      }
    });

    es.addEventListener("step-failed", (event: MessageEvent) => {
      try {
        const data = JSON.parse(event.data);
        setSteps((prev) => {
          const existing = prev.find((s) => s.step_name === data.step_name);
          if (existing) {
            return prev.map((s) =>
              s.step_name === data.step_name
                ? { ...s, status: "failed" as const, error_message: data.message || null }
                : s,
            );
          }
          return [
            ...prev,
            {
              id: data.step_name,
              step_name: data.step_name,
              status: "failed" as const,
              result_json: null,
              error_message: data.message || null,
              started_at: null,
              completed_at: data.timestamp || null,
            },
          ];
        });
        setCurrentStep(null);
      } catch {
        // ignore parse errors
      }
    });

    es.addEventListener("run-completed", () => {
      setStatus("completed");
      setCurrentStep(null);
      es.close();
      setIsLive(false);
    });

    es.addEventListener("run-failed", (event: MessageEvent) => {
      try {
        const data = JSON.parse(event.data);
        setError(data.error || "Pipeline run failed");
      } catch {
        setError("Pipeline run failed");
      }
      setStatus("failed");
      setCurrentStep(null);
      es.close();
      setIsLive(false);
    });

    es.onerror = () => {
      console.debug("[usePipelineSSE] EventSource error, closing");
      es.close();
      setIsLive(false);
      fallbackToPolling();
    };

    return () => {
      es.close();
      if (pollingRef.current) {
        clearTimeout(pollingRef.current);
      }
    };
  }, [runId, fallbackToPolling]);

  return {
    steps,
    currentStep,
    status,
    error,
    isLive,
  };
}
