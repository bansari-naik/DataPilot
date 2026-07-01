import { motion } from "framer-motion";
import { Loader2, Lightbulb, Info } from "lucide-react";
import type { ExplanationResult } from "@/types/pipeline";
import { DatasetSummaryCard } from "./DatasetSummaryCard";
import { ColumnExplanationCard } from "./ColumnExplanationCard";
import { LlmUnavailableBanner } from "./LlmUnavailableBanner";

interface ExplanationPanelProps {
  explanation: ExplanationResult | null;
  isLoading: boolean;
}

const item = {
  hidden: { opacity: 0, y: 8 },
  show: { opacity: 1, y: 0, transition: { duration: 0.3 } },
};

export function ExplanationPanel({
  explanation,
  isLoading,
}: ExplanationPanelProps) {
  if (isLoading && !explanation) {
    return (
      <motion.div
        className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-12"
        initial={{ opacity: 0, scale: 0.98 }}
        animate={{ opacity: 1, scale: 1 }}
      >
        <div className="flex flex-col items-center text-center">
          <motion.div
            animate={{ rotate: 360 }}
            transition={{ repeat: Infinity, duration: 1, ease: "linear" }}
          >
            <Loader2 size={32} className="text-indigo-500" />
          </motion.div>
          <h3 className="text-[15px] font-semibold text-zinc-900 mt-4 mb-1">Generating AI Explanation</h3>
          <p className="text-[13px] text-zinc-500">This may take a moment if the LLM is loading for the first time.</p>
        </div>
      </motion.div>
    );
  }

  if (!explanation) {
    return (
      <motion.div
        className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-12"
        initial={{ opacity: 0, scale: 0.98 }}
        animate={{ opacity: 1, scale: 1 }}
      >
        <div className="flex flex-col items-center text-center">
          <div className="w-14 h-14 rounded-2xl bg-zinc-100 flex items-center justify-center mb-3">
            <Lightbulb size={24} className="text-zinc-400" />
          </div>
          <h3 className="text-[15px] font-semibold text-zinc-900 mb-1">No Explanation Available</h3>
          <p className="text-[13px] text-zinc-500">Run the pipeline first to generate AI-powered explanations.</p>
        </div>
      </motion.div>
    );
  }

  if (!explanation.llm_available) {
    return (
      <motion.div className="space-y-4" initial="hidden" animate="show" variants={{ show: { transition: { staggerChildren: 0.06 } } }}>
        <LlmUnavailableBanner modelName={explanation.llm_model} />
        {explanation.overall_recommendation && (
          <motion.div variants={item} className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-4">
            <p className="text-[13px] leading-relaxed text-zinc-600">
              {explanation.overall_recommendation}
            </p>
          </motion.div>
        )}
      </motion.div>
    );
  }

  return (
    <motion.div className="space-y-4" initial="hidden" animate="show" variants={{ show: { transition: { staggerChildren: 0.06 } } }}>
      {/* Dataset summary */}
      <DatasetSummaryCard summary={explanation.dataset_summary} />

      {/* Overall recommendation */}
      {explanation.overall_recommendation && (
        <motion.div
          variants={item}
          className="bg-indigo-50 rounded-xl border border-indigo-200/60 p-4"
        >
          <div className="flex items-start gap-3">
            <div className="w-7 h-7 rounded-lg bg-indigo-100 flex items-center justify-center text-indigo-600 flex-shrink-0">
              <Info size={14} />
            </div>
            <div>
              <p className="text-[12px] font-semibold text-indigo-700 mb-1">Key Recommendation</p>
              <p className="text-[13px] leading-relaxed text-indigo-800">
                {explanation.overall_recommendation}
              </p>
            </div>
          </div>
        </motion.div>
      )}

      {/* Per-column explanations */}
      {explanation.column_explanations.length > 0 && (
        <motion.div variants={item}>
          <h3 className="text-[14px] font-semibold text-zinc-900 mb-3">Column-Level Details</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {explanation.column_explanations.map((col) => (
              <ColumnExplanationCard
                key={col.column}
                column={col.column}
                issueFound={col.issue_found}
                actionTaken={col.action_taken}
                reasoning={col.reasoning}
              />
            ))}
          </div>
        </motion.div>
      )}

      {explanation.column_explanations.length === 0 && (
        <motion.div variants={item} className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-4 text-center">
          <p className="text-[13px] text-zinc-500">
            No columns required specific preprocessing actions. The dataset was clean and well-structured.
          </p>
        </motion.div>
      )}
    </motion.div>
  );
}
