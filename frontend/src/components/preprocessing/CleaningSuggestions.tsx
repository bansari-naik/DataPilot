import { motion } from "framer-motion";
import { CheckCircle2, Trash2, ShieldAlert, Eye } from "lucide-react";
import type { CleaningSuggestion } from "@/types/pipeline";

interface CleaningSuggestionsProps {
  cleaningPlan: CleaningSuggestion;
}

const actionConfig: Record<string, { icon: typeof Trash2; label: string; className: string }> = {
  drop: { icon: Trash2, label: "Drop", className: "bg-rose-50 text-rose-600" },
  cap: { icon: ShieldAlert, label: "Cap/Floor", className: "bg-amber-50 text-amber-600" },
  review: { icon: Eye, label: "Review", className: "bg-indigo-50 text-indigo-600" },
};

const item = {
  hidden: { opacity: 0, y: 8 },
  show: { opacity: 1, y: 0, transition: { duration: 0.3 } },
};

export function CleaningSuggestions({ cleaningPlan }: CleaningSuggestionsProps) {
  const reasoningEntries = Object.entries(cleaningPlan.reasoning);

  if (reasoningEntries.length === 0) {
    return (
      <motion.div
        className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-12"
        initial={{ opacity: 0, scale: 0.98 }}
        animate={{ opacity: 1, scale: 1 }}
      >
        <div className="flex flex-col items-center text-center">
          <div className="w-14 h-14 rounded-2xl bg-emerald-50 flex items-center justify-center mb-3">
            <CheckCircle2 size={24} className="text-emerald-500" />
          </div>
          <h3 className="text-[15px] font-semibold text-emerald-700 mb-1">No Cleaning Actions Needed</h3>
          <p className="text-[13px] text-zinc-500">The dataset looks clean — no duplicates or outlier treatment required.</p>
        </div>
      </motion.div>
    );
  }

  return (
    <motion.div variants={item} className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)]">
      <div className="p-4 pb-0">
        <h3 className="text-[14px] font-semibold text-zinc-900 mb-0.5">Cleaning Suggestions</h3>
        <p className="text-[12px] text-zinc-500">Recommended actions for data quality issues.</p>
      </div>
      <div className="p-4">
        <div className="space-y-2">
          {reasoningEntries.map(([key, text]) => {
            const action = key.startsWith("outlier_")
              ? (cleaningPlan.outlier_actions[key.replace("outlier_", "")] || "none")
              : cleaningPlan.duplicate_action;
            const config = actionConfig[action] || { icon: Eye, label: "None", className: "bg-zinc-100 text-zinc-500" };
            const Icon = config.icon;

            return (
              <div
                key={key}
                className="flex items-start gap-3 p-3 rounded-lg bg-zinc-50"
              >
                <div className={`flex-shrink-0 mt-0.5 w-6 h-6 rounded-md flex items-center justify-center ${config.className}`}>
                  <Icon size={12} />
                </div>
                <div>
                  <p className="text-[13px] font-medium text-zinc-800">
                    {key === "duplicates"
                      ? "Duplicates"
                      : key.replace("outlier_", "Outlier: ")}
                  </p>
                  <p className="text-[12px] mt-0.5 leading-relaxed text-zinc-500">
                    {text}
                  </p>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </motion.div>
  );
}
