import { motion } from "framer-motion";
import { BarChart3 } from "lucide-react";

interface MetricsCardProps {
  task: "regression" | "classification";
  metrics: Record<string, number>;
}

export function MetricsCard({ task, metrics }: MetricsCardProps) {
  const metricEntries = Object.entries(metrics).map(([key, value]) => ({
    label: key.toUpperCase(),
    value: typeof value === "number" ? value.toFixed(4) : String(value),
  }));

  return (
    <div className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-4 h-full">
      <div className="flex items-center gap-2 mb-4">
        <div className="w-7 h-7 rounded-lg bg-indigo-50 flex items-center justify-center text-indigo-600">
          <BarChart3 size={14} />
        </div>
        <span className="text-[14px] font-semibold text-zinc-900">Training Metrics</span>
      </div>

      <div className="flex items-center gap-2 mb-4">
        <span className="text-[11px] font-medium uppercase tracking-wider text-zinc-400">Task</span>
        <span className={`px-2 py-0.5 rounded text-[11px] font-medium ${task === "regression" ? "bg-indigo-50 text-indigo-600" : "bg-emerald-50 text-emerald-600"}`}>
          {task}
        </span>
      </div>

      <div className="space-y-3">
        {metricEntries.map(({ label, value }) => (
          <div key={label} className="flex items-baseline justify-between">
            <span className="text-[11px] font-medium uppercase tracking-wider text-zinc-400">
              {label}
            </span>
            <span className="font-mono text-[14px] font-bold text-zinc-900">
              {value}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
