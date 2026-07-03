import { motion } from "framer-motion";
import { CheckCircle2, AlertCircle, BarChart3, Activity } from "lucide-react";
import type { ProfileResult } from "@/types/profile";
import { BarChart } from "@/charts/BarChart";
import { MissingValueMatrix } from "@/charts/MissingValueMatrix";

interface NullsTabProps {
  profile: ProfileResult;
  datasetId?: string;
}

const item = {
  hidden: { opacity: 0, y: 8 },
  show: { opacity: 1, y: 0, transition: { duration: 0.3 } },
};

export function NullsTab({ profile, datasetId }: NullsTabProps) {
  const nullEntries = Object.entries(profile.nulls).filter(
    ([_, info]) => info.null_count > 0,
  );
  const totalNulls = nullEntries.reduce((sum, [_, info]) => sum + info.null_count, 0);
  const [rows, cols] = profile.shape;
  const totalCells = rows * cols;

  if (nullEntries.length === 0) {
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
          <h3 className="text-[15px] font-semibold text-emerald-700 mb-1">No Missing Values</h3>
          <p className="text-[13px] text-zinc-500">All {cols} columns have complete data across all {rows.toLocaleString()} rows.</p>
        </div>
      </motion.div>
    );
  }

  const chartData = nullEntries.map(([col, info]) => ({
    column: col,
    null_pct: info.null_pct,
  }));

  return (
    <motion.div className="space-y-4" initial="hidden" animate="show" variants={{ show: { transition: { staggerChildren: 0.06 } } }}>
      {/* ─── Summary Cards ──────────────────────────── */}
      <motion.div variants={item} className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        <div className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-4">
          <span className="text-[11px] font-medium uppercase tracking-wider text-zinc-400">Columns with Missing Data</span>
          <p className="text-[22px] font-bold tracking-tight text-zinc-900 mt-1">
            {nullEntries.length} <span className="text-[13px] font-normal text-zinc-400">/ {cols}</span>
          </p>
        </div>
        <div className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-4">
          <span className="text-[11px] font-medium uppercase tracking-wider text-zinc-400">Total Missing Values</span>
          <p className="text-[22px] font-bold tracking-tight text-zinc-900 mt-1">
            {totalNulls.toLocaleString()}
          </p>
        </div>
        <div className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-4">
          <span className="text-[11px] font-medium uppercase tracking-wider text-zinc-400">Overall Completeness</span>
          <p className="text-[22px] font-bold tracking-tight text-emerald-600 mt-1">
            {(((totalCells - totalNulls) / totalCells) * 100).toFixed(1)}%
          </p>
        </div>
      </motion.div>

      {/* ─── Chart ───────────────────────────────────── */}
      <motion.div variants={item} className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-4">
        <div className="flex items-center gap-2 mb-1">
          <BarChart3 size={14} className="text-zinc-400" />
          <h3 className="text-[14px] font-semibold text-zinc-900">Missing Values by Column</h3>
        </div>
        <p className="text-[12px] text-zinc-500 mb-4">Percentage of null values per column.</p>
        <BarChart
          data={chartData}
          xKey="column"
          yKey="null_pct"
          title="Null Percentage (%)"
          yLabel="Null %"
        />
      </motion.div>

      {/* ─── Detail Table ────────────────────────────── */}
      <motion.div variants={item} className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)]">
        <div className="p-4 pb-0">
          <h3 className="text-[14px] font-semibold text-zinc-900 mb-0.5">Detailed View</h3>
          <p className="text-[12px] text-zinc-500">
            {nullEntries.length} column{nullEntries.length !== 1 ? "s" : ""} with missing data.
          </p>
        </div>
        <div className="p-4">
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-[13px]">
              <thead>
                <tr>
                  <th className="px-4 py-2.5 text-left text-[11px] font-medium uppercase tracking-wider text-zinc-400 bg-zinc-50 first:rounded-t-lg last:rounded-t-lg">Column</th>
                  <th className="px-4 py-2.5 text-right text-[11px] font-medium uppercase tracking-wider text-zinc-400 bg-zinc-50">Null Count</th>
                  <th className="px-4 py-2.5 text-right text-[11px] font-medium uppercase tracking-wider text-zinc-400 bg-zinc-50">Null %</th>
                  <th className="px-4 py-2.5 text-right text-[11px] font-medium uppercase tracking-wider text-zinc-400 bg-zinc-50 first:rounded-t-lg last:rounded-t-lg">Status</th>
                </tr>
              </thead>
              <tbody>
                {nullEntries.map(([col, info]) => (
                  <tr key={col} className="border-t border-zinc-100 hover:bg-zinc-50/50 transition-colors">
                    <td className="px-4 py-2.5">
                      <span className="font-medium text-zinc-800">{col}</span>
                    </td>
                    <td className="px-4 py-2.5 text-right">
                      <span className="font-mono text-zinc-700">{info.null_count.toLocaleString()}</span>
                    </td>
                    <td className="px-4 py-2.5 text-right">
                      <span className="font-mono text-zinc-700">{info.null_pct.toFixed(1)}%</span>
                    </td>
                    <td className="px-4 py-2.5 text-right">
                      <span className={`px-2 py-0.5 rounded text-[11px] font-medium ${
                        info.null_pct > 50 ? "bg-rose-50 text-rose-600" : info.null_pct > 20 ? "bg-amber-50 text-amber-600" : "bg-emerald-50 text-emerald-600"
                      }`}>
                        {info.null_pct > 50 ? "Critical" : info.null_pct > 20 ? "Moderate" : "Low"}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </motion.div>

      {/* ─── Missing Value Matrix ─────────────────────── */}
      {datasetId && nullEntries.length > 0 && (
        <motion.div variants={item} className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-4">
          <div className="flex items-center gap-2 mb-1">
            <Activity size={14} className="text-zinc-400" />
            <h3 className="text-[14px] font-semibold text-zinc-900">Missing Value Pattern</h3>
          </div>
          <p className="text-[12px] text-zinc-500 mb-4">
            Heatmap showing null presence per column (sampled rows). Blue = present, white = null.
          </p>
          <MissingValueMatrix datasetId={datasetId} />
        </motion.div>
      )}
    </motion.div>
  );
}
