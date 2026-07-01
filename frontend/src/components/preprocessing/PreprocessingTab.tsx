import { useCallback } from "react";
import { motion } from "framer-motion";
import { Download } from "lucide-react";
import type { CleaningSuggestion, PreprocessingPlanResponse } from "@/types/pipeline";
import { CleaningSuggestions } from "./CleaningSuggestions";
import { StrategyCards } from "./StrategyCards";

interface PreprocessingTabProps {
  cleaningPlan: CleaningSuggestion;
  preprocessingPlan: PreprocessingPlanResponse;
  runId: string;
}

const item = {
  hidden: { opacity: 0, y: 8 },
  show: { opacity: 1, y: 0, transition: { duration: 0.3 } },
};

export function PreprocessingTab({
  cleaningPlan,
  preprocessingPlan,
  runId,
}: PreprocessingTabProps) {
  const API_BASE = import.meta.env.VITE_API_BASE || "/api";

  const handleDownload = useCallback(() => {
    const url = `${API_BASE}/export/cleaned-csv/${runId}`;
    window.open(url, "_blank");
  }, [API_BASE, runId]);

  return (
    <motion.div className="space-y-4" initial="hidden" animate="show" variants={{ show: { transition: { staggerChildren: 0.06 } } }}>
      <CleaningSuggestions cleaningPlan={cleaningPlan} />
      <StrategyCards preprocessingPlan={preprocessingPlan} />

      {/* Download Card */}
      <motion.div variants={item} className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-5">
        <div className="flex items-center gap-3 mb-3">
          <div className="w-8 h-8 rounded-lg bg-emerald-50 flex items-center justify-center text-emerald-600">
            <Download size={16} />
          </div>
          <div>
            <p className="text-[13px] font-semibold text-zinc-900">Download Processed Data</p>
            <p className="text-[12px] text-zinc-500">Cleaned, encoded, and preprocessed CSV file.</p>
          </div>
        </div>
        <p className="text-[12px] text-zinc-500 mb-3 leading-relaxed">
          Includes encoded categorical columns, scaled numeric columns, and extracted datetime features.
        </p>
        <button
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg text-[13px] font-medium bg-indigo-600 text-white hover:bg-indigo-700 transition-colors shadow-[0_1px_2px_rgba(79,70,229,0.3)]"
          onClick={handleDownload}
        >
          <Download size={14} />
          Download Processed CSV
        </button>
      </motion.div>
    </motion.div>
  );
}
