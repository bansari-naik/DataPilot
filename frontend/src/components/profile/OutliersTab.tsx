import { motion } from "framer-motion";
import { CheckCircle2, AlertTriangle, BarChart3, Box } from "lucide-react";
import type { ProfileResult } from "@/types/profile";
import { BoxplotChart } from "@/charts/BoxplotChart";

interface OutliersTabProps {
  profile: ProfileResult;
  datasetId?: string;
}

const item = {
  hidden: { opacity: 0, y: 8 },
  show: { opacity: 1, y: 0, transition: { duration: 0.3 } },
};

export function OutliersTab({ profile, datasetId }: OutliersTabProps) {
  const outlierEntries = Object.entries(profile.outliers).filter(
    ([_, info]) => info.outlier_count > 0,
  );
  const totalOutliers = outlierEntries.reduce(
    (sum, [_, info]) => sum + info.outlier_count,
    0,
  );
  const totalRows = profile.shape[0];

  if (outlierEntries.length === 0) {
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
          <h3 className="text-[15px] font-semibold text-emerald-700 mb-1">No Outliers Detected</h3>
          <p className="text-[13px] text-zinc-500">All numeric columns have data within expected bounds (IQR method).</p>
        </div>
      </motion.div>
    );
  }

  return (
    <motion.div className="space-y-4" initial="hidden" animate="show" variants={{ show: { transition: { staggerChildren: 0.06 } } }}>
      {/* ─── Summary Cards ──────────────────────────── */}
      <motion.div variants={item} className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        <div className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-4">
          <span className="text-[11px] font-medium uppercase tracking-wider text-zinc-400">Columns with Outliers</span>
          <p className="text-[22px] font-bold tracking-tight text-zinc-900 mt-1">{outlierEntries.length}</p>
        </div>
        <div className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-4">
          <span className="text-[11px] font-medium uppercase tracking-wider text-zinc-400">Total Outlier Points</span>
          <p className="text-[22px] font-bold tracking-tight text-zinc-900 mt-1">{totalOutliers.toLocaleString()}</p>
        </div>
        <div className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-4">
          <span className="text-[11px] font-medium uppercase tracking-wider text-zinc-400">Outlier Rate</span>
          <p className={`text-[22px] font-bold tracking-tight mt-1 ${totalOutliers > totalRows * 0.05 ? "text-amber-600" : "text-emerald-600"}`}>
            {((totalOutliers / (totalRows * outlierEntries.length || 1)) * 100).toFixed(1)}%
          </p>
        </div>
      </motion.div>

      {/* ─── Outlier Details Table ─────────────────── */}
      <motion.div variants={item} className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)]">
        <div className="p-4 pb-0">
          <div className="flex items-center gap-2 mb-0.5">
            <AlertTriangle size={14} className="text-amber-500" />
            <h3 className="text-[14px] font-semibold text-zinc-900">Outliers per Column (IQR Method)</h3>
          </div>
          <p className="text-[12px] text-zinc-500">
            {outlierEntries.length} column{outlierEntries.length !== 1 ? "s" : ""} with outlier values detected.
          </p>
        </div>
        <div className="p-4">
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-[13px]">
              <thead>
                <tr>
                  <th className="px-4 py-2.5 text-left text-[11px] font-medium uppercase tracking-wider text-zinc-400 bg-zinc-50 first:rounded-t-lg last:rounded-t-lg">Column</th>
                  <th className="px-4 py-2.5 text-right text-[11px] font-medium uppercase tracking-wider text-zinc-400 bg-zinc-50">Outliers</th>
                  <th className="px-4 py-2.5 text-right text-[11px] font-medium uppercase tracking-wider text-zinc-400 bg-zinc-50">Outlier %</th>
                  <th className="px-4 py-2.5 text-right text-[11px] font-medium uppercase tracking-wider text-zinc-400 bg-zinc-50">Lower Bound</th>
                  <th className="px-4 py-2.5 text-right text-[11px] font-medium uppercase tracking-wider text-zinc-400 bg-zinc-50">Upper Bound</th>
                  <th className="px-4 py-2.5 text-left text-[11px] font-medium uppercase tracking-wider text-zinc-400 bg-zinc-50 first:rounded-t-lg last:rounded-t-lg">Sample Indices</th>
                </tr>
              </thead>
              <tbody>
                {outlierEntries.map(([col, info]) => {
                  const pct = (info.outlier_count / totalRows) * 100;
                  return (
                    <tr key={col} className="border-t border-zinc-100 hover:bg-zinc-50/50 transition-colors">
                      <td className="px-4 py-2.5">
                        <span className="font-medium text-zinc-800">{col}</span>
                      </td>
                      <td className="px-4 py-2.5 text-right">
                        <span className="font-mono font-medium text-zinc-700">{info.outlier_count.toLocaleString()}</span>
                      </td>
                      <td className="px-4 py-2.5 text-right">
                        <span className={`px-2 py-0.5 rounded text-[11px] font-medium ${pct > 5 ? "bg-amber-50 text-amber-600" : "bg-indigo-50 text-indigo-600"}`}>
                          {pct.toFixed(1)}%
                        </span>
                      </td>
                      <td className="px-4 py-2.5 text-right">
                        <span className="font-mono text-zinc-500">{info.lower_bound.toFixed(3)}</span>
                      </td>
                      <td className="px-4 py-2.5 text-right">
                        <span className="font-mono text-zinc-500">{info.upper_bound.toFixed(3)}</span>
                      </td>
                      <td className="px-4 py-2.5">
                        <span className="font-mono text-[11px] text-zinc-400">
                          {info.outlier_indices.slice(0, 5).join(", ")}
                          {info.outlier_indices.length > 5 ? ` +${info.outlier_indices.length - 5} more` : ""}
                        </span>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      </motion.div>

      {/* ─── Boxplots ──────────────────────────────────── */}
      {datasetId && (
        <motion.div variants={item} className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-4">
          <div className="flex items-center gap-2 mb-1">
            <Box size={14} className="text-zinc-400" />
            <h3 className="text-[14px] font-semibold text-zinc-900">Per-Column Box Plots</h3>
          </div>
          <p className="text-[12px] text-zinc-500 mb-4">
            Distribution of numeric columns showing min, Q1, median, Q3, max.
          </p>
          <BoxplotChart
            datasetId={datasetId}
            numericColumns={Object.entries(profile.dtypes)
              .filter(([_, dtype]) => dtype === "numeric")
              .map(([col]) => col)}
          />
        </motion.div>
      )}
    </motion.div>
  );
}
