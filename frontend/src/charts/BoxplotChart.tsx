import { useEffect, useState } from "react";
import Plot from "react-plotly.js";
import { Loader2 } from "lucide-react";

const API_BASE = import.meta.env.VITE_API_BASE || "/api";

interface ColumnStats {
  column: string;
  min: number | null;
  q1: number | null;
  median: number | null;
  q3: number | null;
  max: number | null;
  mean: number | null;
  std: number | null;
  null_count: number;
  total_count: number;
}

interface BoxplotChartProps {
  datasetId: string;
  numericColumns: string[];
}

export function BoxplotChart({
  datasetId,
  numericColumns,
}: BoxplotChartProps) {
  const [statsList, setStatsList] = useState<ColumnStats[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    async function fetchAllStats() {
      setLoading(true);
      setError(null);

      const results: ColumnStats[] = [];
      for (const col of numericColumns) {
        try {
          const res = await fetch(
            `${API_BASE}/datasets/${datasetId}/column/${encodeURIComponent(col)}/stats`,
          );
          if (res.ok) {
            const json: ColumnStats = await res.json();
            results.push(json);
          }
        } catch {
          // Skip columns that fail
        }
      }

      if (!cancelled) {
        setStatsList(results);
        setLoading(false);
      }
    }

    if (numericColumns.length > 0) {
      fetchAllStats();
    } else {
      setLoading(false);
    }

    return () => {
      cancelled = true;
    };
  }, [datasetId, numericColumns]);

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

  if (statsList.length === 0) {
    return (
      <div className="text-[13px] text-zinc-500 py-4 text-center">
        No numeric columns available for box plot visualization.
      </div>
    );
  }

  // Build box traces
  const boxTraces = statsList.map((stats) => ({
    type: "box" as const,
    name: stats.column,
    q1: [stats.q1 ?? 0],
    median: [stats.median ?? 0],
    q3: [stats.q3 ?? 0],
    lowerfence: [stats.min ?? 0],
    upperfence: [stats.max ?? 0],
    mean: [stats.mean ?? 0],
    sd: [stats.std ?? 0],
    boxmean: "sd" as const,
    marker: {
      color: "#6366f1",
      outliercolor: "#f43f5e",
      line: { color: "#6366f1", width: 1 },
    },
    fillcolor: "#eef2ff",
    line: { color: "#6366f1", width: 1.5 },
    whiskerwidth: 0.6,
    hoverinfo: "y+name" as const,
    hovertemplate:
      "<b>%{name}</b><br>" +
      "Min: %{lowerfence:.3f}<br>" +
      "Q1: %{q1:.3f}<br>" +
      "Median: %{median:.3f}<br>" +
      "Q3: %{q3:.3f}<br>" +
      "Max: %{upperfence:.3f}<br>" +
      "Mean: %{mean:.3f}<br>" +
      "Std: %{sd:.3f}<br>" +
      "Nulls: " +
      (statsList.find((s) => s.column === stats.column)?.null_count ?? 0) +
      "<extra></extra>",
  }));

  return (
    <div className="w-full overflow-x-auto">
      <div style={{ minWidth: Math.max(statsList.length * 120, 400) }}>
        <Plot
          data={boxTraces}
          layout={{
            title: {
              text: `Per-Column Box Plots (${statsList.length} numeric columns)`,
              font: { size: 14 },
            },
            xaxis: {
              title: "",
              tickangle: -45,
              tickfont: { size: 11 },
            },
            yaxis: {
              title: "Value",
              zeroline: true,
              zerolinecolor: "#e4e4e7",
              zerolinewidth: 1,
            },
            paper_bgcolor: "transparent",
            plot_bgcolor: "transparent",
            margin: { t: 50, r: 20, b: 100, l: 60 },
            autosize: true,
            font: { family: "system-ui, sans-serif" },
            boxgap: 0.3,
            boxgroupgap: 0.3,
            showlegend: false,
          }}
          config={{
            responsive: true,
            displayModeBar: false,
          }}
          style={{ width: "100%", height: "450px" }}
          useResizeHandler
        />
      </div>
      <p className="text-[11px] text-zinc-400 text-center mt-1">
        Showing {statsList.length} numeric column{statsList.length !== 1 ? "s" : ""}. Boxes show min, Q1, median, Q3, max.
      </p>
    </div>
  );
}
