import { motion } from "framer-motion";
import { Settings } from "lucide-react";
import type { PreprocessingPlanResponse } from "@/types/pipeline";

interface StrategyCardsProps {
  preprocessingPlan: PreprocessingPlanResponse;
}

const item = {
  hidden: { opacity: 0, y: 8 },
  show: { opacity: 1, y: 0, transition: { duration: 0.3 } },
};

export function StrategyCards({ preprocessingPlan }: StrategyCardsProps) {
  const { encoding_strategies, scaling_strategies, datetime_features } =
    preprocessingPlan;

  const allColumns = [
    ...new Set([
      ...Object.keys(encoding_strategies),
      ...Object.keys(scaling_strategies),
      ...Object.keys(datetime_features),
    ]),
  ];

  if (allColumns.length === 0) {
    return (
      <motion.div
        className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-12"
        initial={{ opacity: 0, scale: 0.98 }}
        animate={{ opacity: 1, scale: 1 }}
      >
        <div className="flex flex-col items-center text-center">
          <div className="w-14 h-14 rounded-2xl bg-zinc-100 flex items-center justify-center mb-3">
            <Settings size={24} className="text-zinc-400" />
          </div>
          <h3 className="text-[15px] font-semibold text-zinc-900 mb-1">No Preprocessing Strategies</h3>
          <p className="text-[13px] text-zinc-500">No encoding, scaling, or datetime features were selected.</p>
        </div>
      </motion.div>
    );
  }

  return (
    <motion.div variants={item} className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)]">
      <div className="p-4 pb-0">
        <h3 className="text-[14px] font-semibold text-zinc-900 mb-0.5">Preprocessing Strategy per Column</h3>
        <p className="text-[12px] text-zinc-500">
          {allColumns.length} column{allColumns.length !== 1 ? "s" : ""} with preprocessing applied.
        </p>
      </div>
      <div className="p-4">
        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-[13px]">
            <thead>
              <tr>
                <th className="px-4 py-2.5 text-left text-[11px] font-medium uppercase tracking-wider text-zinc-400 bg-zinc-50 first:rounded-t-lg last:rounded-t-lg">Column</th>
                <th className="px-4 py-2.5 text-left text-[11px] font-medium uppercase tracking-wider text-zinc-400 bg-zinc-50">Encoding</th>
                <th className="px-4 py-2.5 text-left text-[11px] font-medium uppercase tracking-wider text-zinc-400 bg-zinc-50">Scaling</th>
                <th className="px-4 py-2.5 text-left text-[11px] font-medium uppercase tracking-wider text-zinc-400 bg-zinc-50 first:rounded-t-lg last:rounded-t-lg">Datetime Features</th>
              </tr>
            </thead>
            <tbody>
              {allColumns.map((col) => (
                <tr key={col} className="border-t border-zinc-100 hover:bg-zinc-50/50 transition-colors">
                  <td className="px-4 py-2.5">
                    <span className="font-medium text-zinc-800">{col}</span>
                  </td>
                  <td className="px-4 py-2.5">
                    <span className="px-2 py-0.5 rounded text-[11px] font-medium bg-violet-50 text-violet-600">
                      {encoding_strategies[col] || "none"}
                    </span>
                  </td>
                  <td className="px-4 py-2.5">
                    <span className="px-2 py-0.5 rounded text-[11px] font-medium bg-indigo-50 text-indigo-600">
                      {scaling_strategies[col] || "none"}
                    </span>
                  </td>
                  <td className="px-4 py-2.5">
                    {datetime_features[col] ? (
                      <div className="flex flex-wrap gap-1">
                        {datetime_features[col].map((feat) => (
                          <span key={feat} className="px-2 py-0.5 rounded text-[11px] font-medium bg-zinc-100 text-zinc-500">
                            {feat}
                          </span>
                        ))}
                      </div>
                    ) : (
                      <span className="text-zinc-300">—</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </motion.div>
  );
}
