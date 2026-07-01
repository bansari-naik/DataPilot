import { motion } from "framer-motion";

interface ColumnExplanationCardProps {
  column: string;
  issueFound: string;
  actionTaken: string;
  reasoning: string;
}

export function ColumnExplanationCard({
  column,
  issueFound,
  actionTaken,
  reasoning,
}: ColumnExplanationCardProps) {
  return (
    <div className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-4">
      <div className="flex items-center gap-2 mb-3">
        <div className="w-7 h-7 rounded-lg bg-indigo-50 flex items-center justify-center">
          <span className="text-[12px] font-bold text-indigo-600">
            {column.charAt(0).toUpperCase()}
          </span>
        </div>
        <span className="text-[13px] font-semibold text-zinc-900">{column}</span>
      </div>

      <div className="space-y-2">
        <div className="flex items-start gap-2">
          <span className="text-[11px] font-medium uppercase tracking-wider text-zinc-400 flex-shrink-0 mt-0.5">
            Issue
          </span>
          <span className="text-[13px] leading-relaxed text-zinc-700">
            {issueFound}
          </span>
        </div>
        <div className="flex items-start gap-2">
          <span className="text-[11px] font-medium uppercase tracking-wider text-zinc-400 flex-shrink-0 mt-0.5">
            Action
          </span>
          <span className="text-[13px] leading-relaxed text-zinc-700">
            {actionTaken}
          </span>
        </div>
        <div className="flex items-start gap-2">
          <span className="text-[11px] font-medium uppercase tracking-wider text-zinc-400 flex-shrink-0 mt-0.5">
            Why
          </span>
          <span className="text-[12px] leading-relaxed text-zinc-500">
            {reasoning}
          </span>
        </div>
      </div>
    </div>
  );
}
