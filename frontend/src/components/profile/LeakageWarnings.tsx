import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  AlertTriangle,
  ChevronDown,
  ChevronUp,
  Key,
  EqualApproximately,
  Columns3,
  Target,
  Copy,
} from "lucide-react";
import type { LeakageWarning } from "@/types/profile";

interface LeakageWarningsProps {
  warnings: LeakageWarning[];
}

const warningTypeConfig: Record<string, { label: string; icon: React.ElementType; color: string }> = {
  id_like: {
    label: "ID-like Column",
    icon: Key,
    color: "bg-violet-50 text-violet-700 border-violet-200/60",
  },
  near_constant: {
    label: "Near-constant",
    icon: EqualApproximately,
    color: "bg-amber-50 text-amber-700 border-amber-200/60",
  },
  near_duplicate_column: {
    label: "Duplicate Column",
    icon: Columns3,
    color: "bg-orange-50 text-orange-700 border-orange-200/60",
  },
  target_leakage: {
    label: "Target Leakage",
    icon: Target,
    color: "bg-rose-50 text-rose-700 border-rose-200/60",
  },
  target_duplication: {
    label: "Target Duplicate",
    icon: Copy,
    color: "bg-red-50 text-red-700 border-red-200/60",
  },
};

function getSeverityColor(score: number): string {
  if (score >= 0.8) return "bg-red-500";
  if (score >= 0.5) return "bg-amber-500";
  return "bg-zinc-300";
}

function getDefaultConfig(warning: LeakageWarning) {
  return {
    label: warning.warning_type.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase()),
    icon: AlertTriangle,
    color: "bg-zinc-50 text-zinc-700 border-zinc-200/60",
  };
}

export function LeakageWarnings({ warnings }: LeakageWarningsProps) {
  const [isExpanded, setIsExpanded] = useState(true);

  if (warnings.length === 0) {
    return (
      <motion.div
        className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-5"
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
      >
        <div className="flex items-center gap-2 mb-1">
          <AlertTriangle size={16} className="text-emerald-500" />
          <h3 className="text-[14px] font-semibold text-zinc-900">Data Leakage</h3>
        </div>
        <p className="text-[13px] text-zinc-500 mt-1">
          No leakage warnings detected. Dataset looks clean.
        </p>
      </motion.div>
    );
  }

  const highSeverity = warnings.filter((w) => w.score >= 0.7).length;

  return (
    <motion.div
      className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] overflow-hidden"
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
    >
      {/* Header — always visible */}
      <button
        className="w-full flex items-center justify-between p-4 hover:bg-zinc-50/50 transition-colors"
        onClick={() => setIsExpanded(!isExpanded)}
        aria-expanded={isExpanded}
        aria-controls="leakage-warnings-list"
      >
        <div className="flex items-center gap-2.5">
          <AlertTriangle size={16} className="text-amber-500" />
          <div className="text-left">
            <h3 className="text-[14px] font-semibold text-zinc-900">
              {warnings.length} Leakage Warning{warnings.length !== 1 ? "s" : ""}
            </h3>
            {highSeverity > 0 && (
              <p className="text-[11px] text-amber-600 mt-0.5">
                {highSeverity} high-severity issue{highSeverity !== 1 ? "s" : ""} found
              </p>
            )}
          </div>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-[11px] text-zinc-400 font-medium">
            {isExpanded ? "Hide" : "Show"}
          </span>
          {isExpanded ? <ChevronUp size={14} className="text-zinc-400" /> : <ChevronDown size={14} className="text-zinc-400" />}
        </div>
      </button>

      {/* Expandable list */}
      <AnimatePresence initial={false}>
        {isExpanded && (
          <motion.div
            id="leakage-warnings-list"
            key="content"
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.2, ease: "easeInOut" }}
            className="border-t border-zinc-100"
          >
            <div className="divide-y divide-zinc-100">
              {warnings.map((warning, i) => {
                const config = warningTypeConfig[warning.warning_type] || getDefaultConfig(warning);
                const Icon = config.icon;
                return (
                  <motion.div
                    key={`${warning.column}-${warning.warning_type}-${i}`}
                    className="p-4 hover:bg-zinc-50/50 transition-colors"
                    initial={{ opacity: 0, x: -8 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: i * 0.03, duration: 0.2 }}
                  >
                    <div className="flex items-start gap-3">
                      {/* Severity indicator */}
                      <div className="flex flex-col items-center gap-1.5 mt-0.5">
                        <div className={`w-2.5 h-2.5 rounded-full ${getSeverityColor(warning.score)}`} />
                        <span className="text-[9px] font-medium text-zinc-400 uppercase">
                          {Math.round(warning.score * 100)}
                        </span>
                      </div>

                      {/* Content */}
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2 flex-wrap mb-1">
                          <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-medium border ${config.color}`}>
                            <Icon size={11} />
                            {config.label}
                          </span>
                          {warning.column && (
                            <span className="text-[12px] font-mono font-medium text-zinc-700">
                              {warning.column}
                            </span>
                          )}
                          {warning.col_1 && warning.col_2 && (
                            <span className="text-[12px] font-mono font-medium text-zinc-700">
                              {warning.col_1} ↔ {warning.col_2}
                            </span>
                          )}
                        </div>
                        <p className="text-[12px] text-zinc-500 leading-relaxed">
                          {warning.detail}
                        </p>
                      </div>
                    </div>
                  </motion.div>
                );
              })}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}
