import { motion } from "framer-motion";
import { Activity, CheckCircle2, AlertTriangle } from "lucide-react";
import type { HealthScore } from "@/types/profile";

interface HealthScoreCardProps {
  healthScore: HealthScore;
}

function getScoreColor(score: number): string {
  if (score >= 80) return "emerald";
  if (score >= 60) return "indigo";
  if (score >= 40) return "amber";
  return "rose";
}

function getScoreBgClass(color: string): string {
  const map: Record<string, string> = {
    emerald: "bg-emerald-50 text-emerald-700 border-emerald-200/60",
    indigo: "bg-indigo-50 text-indigo-700 border-indigo-200/60",
    amber: "bg-amber-50 text-amber-700 border-amber-200/60",
    rose: "bg-rose-50 text-rose-700 border-rose-200/60",
  };
  return map[color] || "bg-zinc-50 text-zinc-700 border-zinc-200/60";
}

function getScoreRingColor(color: string): string {
  const map: Record<string, string> = {
    emerald: "stroke-emerald-500",
    indigo: "stroke-indigo-500",
    amber: "stroke-amber-500",
    rose: "stroke-rose-500",
  };
  return map[color] || "stroke-zinc-400";
}

function getScoreLabel(score: number): string {
  if (score >= 80) return "Excellent";
  if (score >= 60) return "Good";
  if (score >= 40) return "Fair";
  return "Poor";
}

const subScoreItems = [
  { key: "completeness", label: "Completeness", pct: 25 },
  { key: "duplicate_rate", label: "Duplicates", pct: 20 },
  { key: "outlier_rate", label: "Outliers", pct: 20 },
  { key: "leakage_risk", label: "Leakage Risk", pct: 20 },
  { key: "correlation_quality", label: "Correlation", pct: 15 },
] as const;

export function HealthScoreCard({ healthScore }: HealthScoreCardProps) {
  const overall = healthScore.overall;
  const color = getScoreColor(overall);
  const circumference = 2 * Math.PI * 36;
  const offset = circumference - (overall / 100) * circumference;

  return (
    <motion.div
      className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-5"
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3 }}
    >
      {/* Overall Score — Circular Gauge */}
      <div className="flex items-center gap-5 mb-4">
        <div className="relative flex items-center justify-center w-24 h-24 flex-shrink-0">
          <svg className="w-24 h-24 -rotate-90" viewBox="0 0 80 80">
            {/* Background circle */}
            <circle
              cx="40" cy="40" r="36"
              fill="none"
              stroke="rgb(228, 228, 231)"
              strokeWidth="5"
            />
            {/* Foreground score arc */}
            <circle
              cx="40" cy="40" r="36"
              fill="none"
              className={getScoreRingColor(color)}
              strokeWidth="5"
              strokeLinecap="round"
              strokeDasharray={circumference}
              strokeDashoffset={offset}
              style={{ transition: "stroke-dashoffset 0.8s ease" }}
            />
          </svg>
          <div className="absolute flex flex-col items-center">
            <span className="text-[22px] font-bold text-zinc-900 leading-none">{overall}</span>
            <span className="text-[10px] font-medium text-zinc-400 mt-0.5">/ 100</span>
          </div>
        </div>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1">
            <Activity size={16} className="text-zinc-400" />
            <h3 className="text-[14px] font-semibold text-zinc-900">Dataset Health</h3>
          </div>
          <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-[12px] font-bold border ${getScoreBgClass(color)}`}>
            {getScoreLabel(overall)}
          </span>
        </div>
      </div>

      {/* Sub-Score Bar Chart */}
      <div className="space-y-2.5">
        {subScoreItems.map((item) => {
          const value = healthScore[item.key as keyof HealthScore] as number;
          const itemColor = getScoreColor(value);
          const itemBgClass = getScoreBgClass(itemColor);
          return (
            <div key={item.key}>
              <div className="flex items-center justify-between mb-1">
                <span className="text-[12px] font-medium text-zinc-600">{item.label}</span>
                <div className="flex items-center gap-2">
                  <span className="text-[12px] font-semibold text-zinc-800">{Math.round(value)}</span>
                  <span className="text-[10px] text-zinc-400">({item.pct}%)</span>
                </div>
              </div>
              <div className="w-full h-1.5 bg-zinc-100 rounded-full overflow-hidden">
                <motion.div
                  className={`h-full rounded-full ${
                    itemColor === "emerald" ? "bg-emerald-500" :
                    itemColor === "indigo" ? "bg-indigo-500" :
                    itemColor === "amber" ? "bg-amber-500" :
                    "bg-rose-500"
                  }`}
                  initial={{ width: 0 }}
                  animate={{ width: `${Math.round(value)}%` }}
                  transition={{ duration: 0.6, ease: "easeOut" }}
                />
              </div>
            </div>
          );
        })}
      </div>

      {/* Checks Summary */}
      <div className="mt-4 pt-3 border-t border-zinc-100">
        <div className="flex items-center gap-3 text-[12px]">
          {overall >= 60 ? (
            <span className="flex items-center gap-1 text-emerald-600">
              <CheckCircle2 size={14} /> Healthy
            </span>
          ) : (
            <span className="flex items-center gap-1 text-amber-600">
              <AlertTriangle size={14} /> Needs attention
            </span>
          )}
          <span className="text-zinc-300">·</span>
          <span className="text-zinc-500">
            {subScoreItems.filter((i) => (healthScore[i.key as keyof HealthScore] as number) >= 60).length} of {subScoreItems.length} sub-scores ≥ 60
          </span>
        </div>
      </div>
    </motion.div>
  );
}
