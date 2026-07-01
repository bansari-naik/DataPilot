import { useState } from "react";
import { motion } from "framer-motion";
import { Target, Loader2, Play, RefreshCw } from "lucide-react";
import type { ProfileResult } from "@/types/profile";

interface TargetSelectorProps {
  profile: ProfileResult;
  onRunInsights: (targetColumn: string) => void;
  isLoading: boolean;
  hasResult: boolean;
}

export function TargetSelector({
  profile,
  onRunInsights,
  isLoading,
  hasResult,
}: TargetSelectorProps) {
  const [selectedTarget, setSelectedTarget] = useState<string>("");
  const columnNames = Object.keys(profile.dtypes).sort();

  const handleRun = () => {
    if (selectedTarget) {
      onRunInsights(selectedTarget);
    }
  };

  return (
    <div className="flex items-center gap-3 flex-wrap">
      <div className="flex flex-col gap-1.5 flex-1 min-w-[200px]">
        <label
          htmlFor="target-column"
          className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-zinc-500"
        >
          <Target size={12} />
          Target Column
        </label>
        <select
          id="target-column"
          value={selectedTarget}
          onChange={(e) => setSelectedTarget(e.target.value)}
          className="w-full rounded-lg px-3 py-2 text-[13px] font-medium bg-white border border-zinc-200 text-zinc-700 outline-none focus:border-indigo-400 focus:ring-2 focus:ring-indigo-100 transition-all"
          disabled={isLoading}
        >
          <option value="">Select a column to predict...</option>
          {columnNames.map((col) => (
            <option key={col} value={col}>
              {col} ({profile.dtypes[col]})
            </option>
          ))}
        </select>
      </div>

      <button
        className={`inline-flex items-center gap-2 px-4 py-2 rounded-lg text-[13px] font-medium transition-all ${
          hasResult
            ? "bg-white border border-zinc-200 text-zinc-700 hover:bg-zinc-50"
            : "bg-indigo-600 text-white hover:bg-indigo-700 shadow-[0_1px_2px_rgba(79,70,229,0.3)]"
        }`}
        style={{ marginTop: "18px" }}
        onClick={handleRun}
        disabled={!selectedTarget || isLoading}
      >
        {isLoading ? (
          <>
            <Loader2 size={14} className="animate-spin" />
            Running...
          </>
        ) : hasResult ? (
          <>
            <RefreshCw size={14} />
            Re-run Insights
          </>
        ) : (
          <>
            <Play size={14} />
            Run Insights
          </>
        )}
      </button>
    </div>
  );
}
