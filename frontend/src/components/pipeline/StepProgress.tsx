import { motion } from "framer-motion";
import { CheckCircle2, Loader2, Circle, XCircle } from "lucide-react";
import type { RunStep } from "@/types/pipeline";

const STEP_LABELS: Record<string, string> = {
  profiler: "Profiling",
  cleaner: "Cleaning",
  preprocessor: "Preprocessing",
  insight_agent: "Insights",
  explainer_agent: "Explanation",
};

const STEP_ORDER = [
  "profiler",
  "cleaner",
  "preprocessor",
  "insight_agent",
  "explainer_agent",
];

interface StepProgressProps {
  steps: RunStep[];
  currentStep: string | null;
}

export function StepProgress({ steps, currentStep }: StepProgressProps) {
  // Build step status map from completed steps + current step
  const completedSteps = new Set(
    steps.filter((s) => s.status === "completed").map((s) => s.step_name),
  );
  const failedSteps = new Set(
    steps.filter((s) => s.status === "failed").map((s) => s.step_name),
  );

  // Determine which steps should be shown (skip insight_agent if not in steps)
  const visibleSteps = STEP_ORDER.filter((name) => {
    if (name === "insight_agent") {
      return steps.some((s) => s.step_name === "insight_agent");
    }
    return true;
  });

  const getStepStatus = (stepName: string): "completed" | "running" | "failed" | "pending" => {
    if (completedSteps.has(stepName)) return "completed";
    if (failedSteps.has(stepName)) return "failed";
    if (currentStep === stepName) return "running";
    return "pending";
  };

  const getStepIcon = (status: string) => {
    switch (status) {
      case "completed":
        return <CheckCircle2 size={16} className="text-emerald-500" />;
      case "running":
        return (
          <motion.div
            animate={{ rotate: 360 }}
            transition={{ repeat: Infinity, duration: 1, ease: "linear" }}
          >
            <Loader2 size={16} className="text-indigo-500" />
          </motion.div>
        );
      case "failed":
        return <XCircle size={16} className="text-rose-500" />;
      default:
        return <Circle size={16} className="text-zinc-300" />;
    }
  };

  const getStepColor = (status: string): string => {
    switch (status) {
      case "completed":
        return "border-emerald-500 bg-emerald-50";
      case "running":
        return "border-indigo-500 bg-indigo-50";
      case "failed":
        return "border-rose-500 bg-rose-50";
      default:
        return "border-zinc-200 bg-zinc-50";
    }
  };

  const getTextColor = (status: string): string => {
    switch (status) {
      case "completed":
        return "text-emerald-700";
      case "running":
        return "text-indigo-700";
      case "failed":
        return "text-rose-700";
      default:
        return "text-zinc-400";
    }
  };

  return (
    <motion.div
      className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-5"
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
    >
      <h3 className="text-[14px] font-semibold text-zinc-900 mb-4">Pipeline Progress</h3>

      <div className="space-y-0">
        {visibleSteps.map((stepName, i) => {
          const status = getStepStatus(stepName);
          const label = STEP_LABELS[stepName] || stepName;
          const isLast = i === visibleSteps.length - 1;

          return (
            <div key={stepName} className="flex gap-3">
              {/* Timeline column */}
              <div className="flex flex-col items-center">
                <div className={`w-8 h-8 rounded-full border-2 flex items-center justify-center ${getStepColor(status)}`}>
                  {getStepIcon(status)}
                </div>
                {!isLast && (
                  <div
                    className={`w-0.5 h-8 ${
                      status === "completed" ? "bg-emerald-300" : "bg-zinc-200"
                    }`}
                  />
                )}
              </div>

              {/* Step info */}
              <div className={`pb-${isLast ? "0" : "6"} flex-1`}>
                <p className={`text-[13px] font-semibold ${getTextColor(status)}`}>
                  {label}
                </p>
                <p className="text-[11px] text-zinc-400 mt-0.5">
                  {status === "completed" && "Completed"}
                  {status === "running" && "Running..."}
                  {status === "failed" && "Failed"}
                  {status === "pending" && "Pending"}
                </p>
              </div>
            </div>
          );
        })}
      </div>
    </motion.div>
  );
}
