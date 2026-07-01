import { motion } from "framer-motion";
import { Hash, GitBranch, TrendingUp, ArrowRight } from "lucide-react";
import type { ProfileResult } from "@/types/profile";
import { CorrelationHeatmap } from "@/charts/CorrelationHeatmap";

interface CorrelationTabProps {
  profile: ProfileResult;
}

const item = {
  hidden: { opacity: 0, y: 8 },
  show: { opacity: 1, y: 0, transition: { duration: 0.3 } },
};

export function CorrelationTab({ profile }: CorrelationTabProps) {
  if (!profile.correlation_matrix) {
    return (
      <motion.div
        className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-12"
        initial={{ opacity: 0, scale: 0.98 }}
        animate={{ opacity: 1, scale: 1 }}
      >
        <div className="flex flex-col items-center text-center">
          <div className="w-14 h-14 rounded-2xl bg-zinc-100 flex items-center justify-center mb-3">
            <Hash size={24} className="text-zinc-400" />
          </div>
          <h3 className="text-[15px] font-semibold text-zinc-900 mb-1">No Correlation Data</h3>
          <p className="text-[13px] text-zinc-500">Correlation requires at least 2 numeric columns. This dataset may not have enough numeric data.</p>
        </div>
      </motion.div>
    );
  }

  const columnNames = Object.keys(profile.correlation_matrix);
  const numericCols = Object.values(profile.dtypes).filter((d) => d === "numeric").length;

  // Find strongest correlations
  const correlations: { from: string; to: string; value: number }[] = [];
  for (let i = 0; i < columnNames.length; i++) {
    for (let j = i + 1; j < columnNames.length; j++) {
      const val = profile.correlation_matrix[columnNames[i]]?.[columnNames[j]] ?? 0;
      correlations.push({ from: columnNames[i], to: columnNames[j], value: val });
    }
  }
  correlations.sort((a, b) => Math.abs(b.value) - Math.abs(a.value));
  const topCorrelations = correlations.slice(0, 5);

  return (
    <motion.div className="space-y-4" initial="hidden" animate="show" variants={{ show: { transition: { staggerChildren: 0.06 } } }}>
      {/* ─── Summary Bar ────────────────────────────── */}
      <motion.div variants={item} className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        <div className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-4">
          <span className="text-[11px] font-medium uppercase tracking-wider text-zinc-400">Numeric Columns</span>
          <p className="text-[22px] font-bold tracking-tight text-zinc-900 mt-1">{numericCols}</p>
        </div>
        <div className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-4">
          <span className="text-[11px] font-medium uppercase tracking-wider text-zinc-400">Correlation Pairs</span>
          <p className="text-[22px] font-bold tracking-tight text-zinc-900 mt-1">{correlations.length}</p>
        </div>
        <div className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-4">
          <span className="text-[11px] font-medium uppercase tracking-wider text-zinc-400">Strongest Correlation</span>
          <p className="text-[22px] font-bold tracking-tight text-indigo-600 mt-1">
            {topCorrelations.length > 0 ? Math.abs(topCorrelations[0].value).toFixed(3) : "N/A"}
          </p>
          {topCorrelations.length > 0 && (
            <p className="text-[11px] text-zinc-400 mt-0.5">
              {topCorrelations[0].from} ↔ {topCorrelations[0].to}
            </p>
          )}
        </div>
      </motion.div>

      {/* ─── Heatmap ─────────────────────────────────── */}
      <motion.div variants={item} className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-4">
        <div className="flex items-center gap-2 mb-1">
          <TrendingUp size={14} className="text-zinc-400" />
          <h3 className="text-[14px] font-semibold text-zinc-900">Correlation Heatmap</h3>
        </div>
        <p className="text-[12px] text-zinc-500 mb-4">
          Pearson correlation coefficients between numeric columns. Values range from -1 (strong negative) to +1 (strong positive).
        </p>
        <CorrelationHeatmap matrix={profile.correlation_matrix} />
      </motion.div>

      {/* ─── Top Correlations List ─────────────────── */}
      {topCorrelations.length > 0 && (
        <motion.div variants={item} className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)]">
          <div className="p-4 pb-0">
            <h3 className="text-[14px] font-semibold text-zinc-900 mb-0.5">Strongest Correlations</h3>
            <p className="text-[12px] text-zinc-500">Top {topCorrelations.length} pairwise correlations.</p>
          </div>
          <div className="p-4">
            <div className="space-y-2">
              {topCorrelations.map((corr, i) => {
                const absVal = Math.abs(corr.value);
                const barWidth = absVal * 100;
                const color =
                  corr.value > 0.7 ? "#10b981" :
                  corr.value > 0.3 ? "#6366f1" :
                  corr.value > -0.3 ? "#f59e0b" :
                  "#f43f5e";
                const textColor =
                  corr.value > 0.7 ? "text-emerald-600" :
                  corr.value > 0.3 ? "text-indigo-600" :
                  corr.value > -0.3 ? "text-amber-600" :
                  "text-rose-600";

                return (
                  <div key={i} className={`flex items-center gap-3 p-2.5 rounded-lg ${i === 0 ? "bg-zinc-50" : ""}`}>
                    <span className="font-mono text-[11px] w-8 text-right text-zinc-400">
                      #{i + 1}
                    </span>
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 mb-1.5">
                        <span className="text-[12px] font-medium text-zinc-800 truncate">{corr.from}</span>
                        <ArrowRight size={12} className="text-zinc-300 flex-shrink-0" />
                        <span className="text-[12px] font-medium text-zinc-800 truncate">{corr.to}</span>
                      </div>
                      <div className="w-full h-1.5 rounded-full bg-zinc-100 overflow-hidden">
                        <div
                          className="h-full rounded-full transition-all duration-500"
                          style={{ width: `${barWidth}%`, background: color }}
                        />
                      </div>
                    </div>
                    <span className={`font-mono text-[13px] font-bold flex-shrink-0 ${textColor}`}>
                      {corr.value > 0 ? "+" : ""}{corr.value.toFixed(3)}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>
        </motion.div>
      )}
    </motion.div>
  );
}
