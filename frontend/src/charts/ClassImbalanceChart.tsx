import { useEffect, useState } from "react";
import Plot from "react-plotly.js";
import { Loader2 } from "lucide-react";

const API_BASE = import.meta.env.VITE_API_BASE || "/api";

interface ValueCount {
  value: string;
  count: number;
}

interface DistributionData {
  column: string;
  dtype: string;
  value_counts: ValueCount[] | null;
  total_count: number;
}

interface ClassImbalanceChartProps {
  datasetId: string;
  columnName: string;
}

// Colors for the pie slices — cycling through a curated palette
const PIE_COLORS = [
  "#6366f1", "#f43f5e", "#8b5cf6", "#10b981", "#f59e0b",
  "#06b6d4", "#ec4899", "#84cc16", "#14b8a6", "#a855f7",
  "#eab308", "#3b82f6", "#ef4444", "#22c55e", "#64748b",
];

export function ClassImbalanceChart({
  datasetId,
  columnName,
}: ClassImbalanceChartProps) {
  const [data, setData] = useState<DistributionData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);

    fetch(
      `${API_BASE}/datasets/${datasetId}/column/${encodeURIComponent(columnName)}/distribution`,
    )
      .then((r) => {
        if (!r.ok) throw new Error(`Failed to load distribution (${r.status})`);
        return r.json();
      })
      .then((json: DistributionData) => {
        if (!cancelled) {
          setData(json);
          setLoading(false);
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err.message);
          setLoading(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [datasetId, columnName]);

  if (loading) {
    return (
      <div className="flex items-center justify-center py-8">
        <Loader2 size={20} className="text-indigo-500 animate-spin" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="text-[13px] text-rose-600 py-4 text-center">
        {error}
      </div>
    );
  }

  if (!data || data.dtype === "numeric") {
    return (
      <div className="text-[13px] text-zinc-500 py-4 text-center">
        Class imbalance chart is only available for categorical columns.
      </div>
    );
  }

  if (!data.value_counts || data.value_counts.length === 0) {
    return (
      <div className="text-[13px] text-zinc-500 py-4 text-center">
        No class distribution data available.
      </div>
    );
  }

  const labels = data.value_counts.map((vc) => vc.value);
  const counts = data.value_counts.map((vc) => vc.count);
  const total = counts.reduce((a, b) => a + b, 0);
  const maxCount = Math.max(...counts);

  // Highlight minority classes (below 20% of max)
  const colors = counts.map((c) =>
    c < maxCount * 0.2 ? "#f43f5e" : "#6366f1",
  );

  // Pie chart colors
  const pieColors = labels.map(
    (_, i) => PIE_COLORS[i % PIE_COLORS.length],
  );

  const percentages = counts.map((c) => ((c / total) * 100).toFixed(1));

  return (
    <div className="w-full space-y-4">
      {/* Summary: imbalance ratio */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <div className="bg-white rounded-lg border border-zinc-200 p-3">
          <span className="text-[11px] font-medium uppercase tracking-wider text-zinc-400">
            Classes
          </span>
          <p className="text-[18px] font-bold text-zinc-900 mt-0.5">
            {data.value_counts.length}
          </p>
        </div>
        <div className="bg-white rounded-lg border border-zinc-200 p-3">
          <span className="text-[11px] font-medium uppercase tracking-wider text-zinc-400">
            Majority
          </span>
          <p className="text-[18px] font-bold text-zinc-900 mt-0.5 truncate" title={labels[0]}>
            {labels[0]}
          </p>
          <p className="text-[11px] text-zinc-500">{percentages[0]}%</p>
        </div>
        <div className="bg-white rounded-lg border border-zinc-200 p-3">
          <span className="text-[11px] font-medium uppercase tracking-wider text-zinc-400">
            Minority
          </span>
          <p className="text-[18px] font-bold text-zinc-900 mt-0.5 truncate" title={labels[labels.length - 1]}>
            {labels[labels.length - 1]}
          </p>
          <p className="text-[11px] text-zinc-500">{percentages[percentages.length - 1]}%</p>
        </div>
        <div className="bg-white rounded-lg border border-zinc-200 p-3">
          <span className="text-[11px] font-medium uppercase tracking-wider text-zinc-400">
            Imbalance Ratio
          </span>
          <p className="text-[18px] font-bold text-zinc-900 mt-0.5">
            1:{maxCount > 0 ? (maxCount / counts[counts.length - 1]).toFixed(1) : "?"}
          </p>
        </div>
      </div>

      {/* Pie chart + Bar chart side by side */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* Pie Chart */}
        <div className="bg-white rounded-lg border border-zinc-200 p-3">
          <Plot
            data={[
              {
                type: "pie",
                labels,
                values: counts,
                marker: { colors: pieColors },
                textinfo: "label+percent",
                textposition: "outside",
                textfont: { size: 11 },
                hovertemplate:
                  "<b>%{label}</b><br>Count: %{value}<br>%{percent}<extra></extra>",
                showlegend: false,
                automargin: true,
              },
            ]}
            layout={{
              title: { text: "Class Distribution (Pie)", font: { size: 13 } },
              paper_bgcolor: "transparent",
              margin: { t: 40, r: 20, b: 20, l: 20 },
              autosize: true,
              font: { family: "system-ui, sans-serif" },
            }}
            config={{
              responsive: true,
              displayModeBar: false,
            }}
            style={{ width: "100%", height: "300px" }}
            useResizeHandler
          />
        </div>

        {/* Bar Chart */}
        <div className="bg-white rounded-lg border border-zinc-200 p-3">
          <Plot
            data={[
              {
                type: "bar",
                x: labels,
                y: counts,
                marker: { color: colors },
                text: counts.map((c) => `${((c / total) * 100).toFixed(1)}%`),
                textposition: "outside",
                textfont: { size: 10 },
                hovertemplate:
                  "<b>%{x}</b><br>Count: %{y}<br>%{text}<extra></extra>",
              },
            ]}
            layout={{
              title: { text: "Class Distribution (Bar)", font: { size: 13 } },
              xaxis: {
                title: "",
                tickangle: labels.length > 8 ? -60 : -30,
                tickfont: { size: 10 },
              },
              yaxis: { title: "Count" },
              paper_bgcolor: "transparent",
              plot_bgcolor: "transparent",
              margin: { t: 40, r: 20, b: 80, l: 50 },
              autosize: true,
              font: { family: "system-ui, sans-serif" },
              bargap: 0.3,
            }}
            config={{
              responsive: true,
              displayModeBar: false,
            }}
            style={{ width: "100%", height: "300px" }}
            useResizeHandler
          />
          <p className="text-[11px] text-zinc-400 mt-1 text-center">
            Minority classes ({"<"}20% of majority) highlighted in <span className="text-rose-500 font-medium">red</span>
          </p>
        </div>
      </div>
    </div>
  );
}
