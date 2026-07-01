import { FileText } from "lucide-react";

interface DatasetSummaryCardProps {
  summary: string;
}

export function DatasetSummaryCard({ summary }: DatasetSummaryCardProps) {
  if (!summary) return null;

  return (
    <div className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-4">
      <div className="flex items-center gap-2 mb-2">
        <div className="w-7 h-7 rounded-lg bg-indigo-50 flex items-center justify-center text-indigo-600">
          <FileText size={14} />
        </div>
        <span className="text-[14px] font-semibold text-zinc-900">Dataset Summary</span>
      </div>
      <p className="text-[13px] leading-relaxed text-zinc-600">
        {summary}
      </p>
    </div>
  );
}
