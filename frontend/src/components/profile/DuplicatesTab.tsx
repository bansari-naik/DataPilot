import { motion } from "framer-motion";
import { Copy, Percent, Users, CheckCircle2, AlertTriangle, ArrowRight } from "lucide-react";
import type { ProfileResult } from "@/types/profile";

interface DuplicatesTabProps {
  profile: ProfileResult;
}

const item = {
  hidden: { opacity: 0, y: 8 },
  show: { opacity: 1, y: 0, transition: { duration: 0.3 } },
};

export function DuplicatesTab({ profile }: DuplicatesTabProps) {
  const { duplicate_count, duplicate_rows } = profile.duplicates;
  const totalRows = profile.shape[0];
  const dupPct = totalRows > 0 ? (duplicate_count / totalRows) * 100 : 0;
  const uniquePct = 100 - dupPct;

  return (
    <motion.div className="space-y-4" initial="hidden" animate="show" variants={{ show: { transition: { staggerChildren: 0.06 } } }}>
      {/* ─── KPI Cards ──────────────────────────────── */}
      <motion.div variants={item} className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        <div className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-4">
          <div className="flex items-center gap-2 mb-2">
            <div className={`w-7 h-7 rounded-lg flex items-center justify-center ${duplicate_count > 0 ? "bg-rose-50 text-rose-600" : "bg-emerald-50 text-emerald-600"}`}>
              <Copy size={14} />
            </div>
            <span className="text-[11px] font-medium uppercase tracking-wider text-zinc-400">Duplicate Rows</span>
          </div>
          <p className="text-[22px] font-bold tracking-tight text-zinc-900">
            {duplicate_count.toLocaleString()}
          </p>
        </div>

        <div className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-4">
          <div className="flex items-center gap-2 mb-2">
            <div className={`w-7 h-7 rounded-lg flex items-center justify-center ${dupPct > 0 ? "bg-amber-50 text-amber-600" : "bg-emerald-50 text-emerald-600"}`}>
              <Percent size={14} />
            </div>
            <span className="text-[11px] font-medium uppercase tracking-wider text-zinc-400">Duplicate %</span>
          </div>
          <p className="text-[22px] font-bold tracking-tight text-zinc-900">
            {dupPct.toFixed(1)}%
          </p>
        </div>

        <div className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-4">
          <div className="flex items-center gap-2 mb-2">
            <div className="w-7 h-7 rounded-lg flex items-center justify-center bg-indigo-50 text-indigo-600">
              <Users size={14} />
            </div>
            <span className="text-[11px] font-medium uppercase tracking-wider text-zinc-400">Unique Rows</span>
          </div>
          <p className="text-[22px] font-bold tracking-tight text-zinc-900">
            {(totalRows - duplicate_count).toLocaleString()}
          </p>
        </div>
      </motion.div>

      <motion.div variants={item} className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* ─── Donut Chart ────────────────────────────── */}
        <div className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-4">
          <h3 className="text-[14px] font-semibold text-zinc-900 mb-4">Duplicate Distribution</h3>
          <div className="flex items-center justify-center" style={{ height: "220px" }}>
            <svg viewBox="0 0 200 200" width="200" height="200" aria-label={`Donut chart: ${dupPct.toFixed(1)}% duplicates`}>
              <circle cx="100" cy="100" r="80" fill="none" stroke="#f4f4f5" strokeWidth="24" />
              <circle
                cx="100" cy="100" r="80" fill="none"
                stroke="#10b981" strokeWidth="24"
                strokeDasharray={`${(uniquePct / 100) * 502.65} 502.65`}
                strokeDashoffset="0"
                transform="rotate(-90 100 100)"
                style={{ transition: "stroke-dasharray 0.5s ease" }}
              />
              {dupPct > 0 && (
                <circle
                  cx="100" cy="100" r="80" fill="none"
                  stroke="#f43f5e" strokeWidth="24"
                  strokeDasharray={`${(dupPct / 100) * 502.65} 502.65`}
                  strokeDashoffset={`${-(uniquePct / 100) * 502.65}`}
                  transform="rotate(-90 100 100)"
                  style={{ transition: "stroke-dasharray 0.5s ease" }}
                />
              )}
              <text x="100" y="95" textAnchor="middle" fontSize="28" fontWeight="700" fill="rgb(24,24,27)">
                {dupPct.toFixed(1)}%
              </text>
              <text x="100" y="115" textAnchor="middle" fontSize="11" fontWeight="500" fill="rgb(113,113,122)">
                duplicates
              </text>
            </svg>
          </div>
          <div className="flex items-center justify-center gap-6 mt-2">
            <div className="flex items-center gap-2">
              <div className="w-2.5 h-2.5 rounded-full bg-emerald-500" aria-hidden="true" />
              <span className="text-[12px] text-zinc-500">Unique ({(totalRows - duplicate_count).toLocaleString()})</span>
            </div>
            <div className="flex items-center gap-2">
              <div className="w-2.5 h-2.5 rounded-full bg-rose-500" aria-hidden="true" />
              <span className="text-[12px] text-zinc-500">Duplicates ({duplicate_count.toLocaleString()})</span>
            </div>
          </div>
        </div>

        {/* ─── AI Recommendation / Empty State ────────── */}
        <div className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-4">
          <h3 className="text-[14px] font-semibold text-zinc-900 mb-3">Recommendation</h3>
          {duplicate_count === 0 ? (
            <div className="flex flex-col items-center text-center py-6">
              <div className="w-14 h-14 rounded-2xl bg-emerald-50 flex items-center justify-center mb-3">
                <CheckCircle2 size={24} className="text-emerald-500" />
              </div>
              <h3 className="text-[15px] font-semibold text-emerald-700 mb-1">All Clear!</h3>
              <p className="text-[13px] text-zinc-500">No duplicate rows detected. Your dataset has clean, unique records.</p>
            </div>
          ) : (
            <div className="space-y-3">
              <div className={`p-3 rounded-xl text-[13px] leading-relaxed ${
                dupPct > 10 ? "bg-rose-50 text-rose-700 border border-rose-200/60" : "bg-amber-50 text-amber-700 border border-amber-200/60"
              }`}>
                <strong>{dupPct.toFixed(1)}% duplication detected.</strong>{" "}
                {dupPct > 10
                  ? "High duplication rate. Consider removing duplicates to improve model quality and reduce noise."
                  : "Moderate duplication. Duplicates may affect aggregation results but impact is minimal."}
              </div>
              <div className="space-y-2 text-[13px] text-zinc-600">
                <p className="flex items-start gap-2">
                  <span className="text-zinc-400 mt-0.5">•</span>
                  {duplicate_count} row{duplicate_count !== 1 ? "s" : ""} out of {totalRows.toLocaleString()} are duplicates.
                </p>
                {dupPct > 5 && (
                  <p className="flex items-start gap-2">
                    <span className="text-zinc-400 mt-0.5">•</span>
                    Removing duplicates would keep {(totalRows - duplicate_count).toLocaleString()} unique rows.
                  </p>
                )}
              </div>
            </div>
          )}
        </div>
      </motion.div>

      {/* ─── Duplicate Row Indices ─────────────────── */}
      {duplicate_rows.length > 0 && (
        <motion.div variants={item} className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)]">
          <div className="p-4 pb-0">
            <h3 className="text-[14px] font-semibold text-zinc-900 mb-0.5">Duplicate Row Indices</h3>
            <p className="text-[12px] text-zinc-500">
              {duplicate_rows.length} row{duplicate_rows.length !== 1 ? "s" : ""} identified as duplicates.
            </p>
          </div>
          <div className="p-4">
            {duplicate_rows.length <= 30 ? (
              <div className="flex flex-wrap gap-1.5">
                {duplicate_rows.map((idx) => (
                  <span key={idx} className="px-2 py-0.5 rounded text-[11px] font-medium bg-rose-50 text-rose-600">
                    Row {idx}
                  </span>
                ))}
              </div>
            ) : (
              <div className="space-y-2">
                <div className="flex flex-wrap gap-1.5">
                  {duplicate_rows.slice(0, 30).map((idx) => (
                    <span key={idx} className="px-2 py-0.5 rounded text-[11px] font-medium bg-rose-50 text-rose-600">
                      Row {idx}
                    </span>
                  ))}
                </div>
                <p className="text-[12px] text-zinc-500">
                  ...and {(duplicate_rows.length - 30).toLocaleString()} more
                </p>
              </div>
            )}
          </div>
        </motion.div>
      )}
    </motion.div>
  );
}
