import { motion } from "framer-motion";
import { CheckCircle2, AlertTriangle, List, Table2, Columns3, AlertCircle } from "lucide-react";
import type { ProfileResult } from "@/types/profile";
import { DataQualityBarChart } from "@/charts/DataQualityBarChart";

interface OverviewTabProps {
  profile: ProfileResult;
  datasetId?: string;
}

const dtypeColors: Record<string, string> = {
  numeric: "bg-indigo-50 text-indigo-600",
  text: "bg-violet-50 text-violet-600",
  datetime: "bg-amber-50 text-amber-600",
  boolean: "bg-emerald-50 text-emerald-600",
};

const item = {
  hidden: { opacity: 0, y: 8 },
  show: { opacity: 1, y: 0, transition: { duration: 0.3 } },
};

export function OverviewTab({ profile }: OverviewTabProps) {
  const [rows, cols] = profile.shape;
  const totalCells = rows * cols;
  const dtypeEntries = Object.entries(profile.dtypes);
  const dtypeCounts = dtypeEntries.reduce(
    (acc, [_, dtype]) => {
      acc[dtype] = (acc[dtype] || 0) + 1;
      return acc;
    },
    {} as Record<string, number>,
  );

  // ─── Compute health metrics ──────────────────────
  const totalNulls = Object.values(profile.nulls).reduce((sum, n) => sum + n.null_count, 0);
  const totalOutliers = Object.values(profile.outliers).reduce((sum, o) => sum + o.outlier_count, 0);
  const duplicateCount = profile.duplicates.duplicate_count;

  const nullPenalty = totalCells > 0 ? (totalNulls / totalCells) * 40 : 0;
  const dupPenalty = rows > 0 ? (duplicateCount / rows) * 30 : 0;
  const outlierPenalty = totalCells > 0 ? (totalOutliers / totalCells) * 30 : 0;
  const healthScore = Math.max(0, Math.round(100 - nullPenalty - dupPenalty - outlierPenalty));

  const noMissingValues = totalNulls === 0;
  const noDuplicates = duplicateCount === 0;
  const noOutliers = totalOutliers === 0;
  const highCompleteness = totalCells > 0 ? ((totalCells - totalNulls) / totalCells) * 100 >= 95 : true;

  const healthChecks = [
    { label: "No Missing Values", pass: noMissingValues },
    { label: "No Duplicate Rows", pass: noDuplicates },
    { label: "No Outliers Detected", pass: noOutliers },
    { label: "High Completeness (≥95%)", pass: highCompleteness },
  ];

  const passedChecks = healthChecks.filter(c => c.pass).length;

  const healthBadgeClass = healthScore >= 90
    ? "bg-emerald-50 text-emerald-700 border-emerald-200/60"
    : healthScore >= 70
      ? "bg-indigo-50 text-indigo-700 border-indigo-200/60"
      : healthScore >= 50
        ? "bg-amber-50 text-amber-700 border-amber-200/60"
        : "bg-rose-50 text-rose-700 border-rose-200/60";

  return (
    <motion.div className="space-y-4" initial="hidden" animate="show" variants={{ show: { transition: { staggerChildren: 0.06 } } }}>
      {/* ─── Dataset Health Section ───────────────────── */}
      <motion.div variants={item} className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-5">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h3 className="text-[14px] font-semibold text-zinc-900">Dataset Health</h3>
            <p className="text-[12px] text-zinc-500 mt-0.5">
              {passedChecks} of {healthChecks.length} checks passed
            </p>
          </div>
          <span className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-[14px] font-bold border ${healthBadgeClass}`}>
            {healthScore}%
          </span>
        </div>
        <div className="space-y-0">
          {healthChecks.map((check, i) => (
            <motion.div
              key={i}
              className="flex items-center gap-3 py-2.5 border-b border-zinc-100 last:border-b-0"
              variants={item}
            >
              {check.pass ? (
                <CheckCircle2 size={16} className="text-emerald-500 flex-shrink-0" />
              ) : (
                <AlertTriangle size={16} className="text-amber-500 flex-shrink-0" />
              )}
              <span className="text-[13px] font-medium text-zinc-700">{check.label}</span>
            </motion.div>
          ))}
        </div>
      </motion.div>

      {/* ─── Quick Stats ────────────────────────────── */}
      <motion.div variants={item} className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        <div className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-4">
          <div className="flex items-center gap-2 mb-3">
            <div className="w-7 h-7 rounded-lg bg-indigo-50 flex items-center justify-center text-indigo-600">
              <Table2 size={14} />
            </div>
            <span className="text-[13px] font-semibold text-zinc-900">Total Cells</span>
          </div>
          <p className="text-[22px] font-bold tracking-tight text-zinc-900">
            {(rows * cols).toLocaleString()}
          </p>
        </div>

        <div className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-4">
          <div className="flex items-center gap-2 mb-3">
            <div className="w-7 h-7 rounded-lg bg-emerald-50 flex items-center justify-center text-emerald-600">
              <CheckCircle2 size={14} />
            </div>
            <span className="text-[13px] font-semibold text-zinc-900">Complete Cells</span>
          </div>
          <p className="text-[22px] font-bold tracking-tight text-zinc-900">
            {(totalCells - totalNulls).toLocaleString()}
          </p>
          <p className="text-[11px] text-zinc-400 mt-0.5">
            {(((totalCells - totalNulls) / totalCells) * 100).toFixed(1)}% completeness
          </p>
        </div>

        <div className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-4">
          <div className="flex items-center gap-2 mb-3">
            <div className="w-7 h-7 rounded-lg bg-violet-50 flex items-center justify-center text-violet-600">
              <Columns3 size={14} />
            </div>
            <span className="text-[13px] font-semibold text-zinc-900">Data Types</span>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {Object.entries(dtypeCounts).map(([dtype, count]) => (
              <span key={dtype} className={`px-2 py-0.5 rounded text-[11px] font-medium ${dtypeColors[dtype] || "bg-zinc-100 text-zinc-500"}`}>
                {count} {dtype}
              </span>
            ))}
          </div>
        </div>
      </motion.div>

      {/* ─── Column Types Table ─────────────────────── */}
      <motion.div variants={item} className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)]">
        <div className="p-4 pb-0">
          <h3 className="text-[14px] font-semibold text-zinc-900 mb-0.5">Column Data Types</h3>
          <p className="text-[12px] text-zinc-500">
            {dtypeEntries.length} columns detected across {Object.keys(dtypeCounts).length} data types.
          </p>
        </div>
        <div className="p-4">
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-[13px]">
              <thead>
                <tr>
                  <th className="px-4 py-2.5 text-left text-[11px] font-medium uppercase tracking-wider text-zinc-400 bg-zinc-50 first:rounded-t-lg last:rounded-t-lg">Column Name</th>
                  <th className="px-4 py-2.5 text-left text-[11px] font-medium uppercase tracking-wider text-zinc-400 bg-zinc-50">Data Type</th>
                  <th className="px-4 py-2.5 text-right text-[11px] font-medium uppercase tracking-wider text-zinc-400 bg-zinc-50 first:rounded-t-lg last:rounded-t-lg">Index</th>
                </tr>
              </thead>
              <tbody>
                {dtypeEntries.map(([col, dtype], i) => (
                  <tr key={col} className="border-t border-zinc-100 hover:bg-zinc-50/50 transition-colors">
                    <td className="px-4 py-2.5">
                      <span className="font-medium text-zinc-800">{col}</span>
                    </td>
                    <td className="px-4 py-2.5">
                      <span className={`px-2 py-0.5 rounded text-[11px] font-medium ${dtypeColors[dtype] || "bg-zinc-100 text-zinc-500"}`}>
                        {dtype}
                      </span>
                    </td>
                    <td className="px-4 py-2.5 text-right">
                      <span className="font-mono text-[11px] text-zinc-400">{i}</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </motion.div>

      {/* ─── Data Quality Bar Chart ──────────────────── */}
      <motion.div variants={item} className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-4">
        <div className="flex items-center gap-2 mb-1">
          <AlertCircle size={14} className="text-zinc-400" />
          <h3 className="text-[14px] font-semibold text-zinc-900">Data Quality per Column</h3>
        </div>
        <p className="text-[12px] text-zinc-500 mb-4">
          Grouped overview of null %, outlier %, and leakage risk per column.
        </p>
        <DataQualityBarChart
          profile={profile}
          leakageWarnings={profile.leakage_warnings}
        />
      </motion.div>
    </motion.div>
  );
}
