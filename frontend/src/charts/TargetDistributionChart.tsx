import { useEffect, useState } from "react";
import Plot from "react-plotly.js";
import { Loader2 } from "lucide-react";

const API_BASE = import.meta.env.VITE_API_BASE || "/api";

interface HistogramBin {
  bin_start: number;
  bin_end: number;
  count: number;
}

interface ValueCount {
  value: string;
  count: number;
}

interface DistributionData {
  column: string;
  dtype: string;
  histogram: HistogramBin[] | null;
  value_counts: ValueCount[] | null;
  total_count: number;
}

interface TargetDistributionChartProps {
  datasetId: string;
  columnName: string;
  dtype: string;
}

export function TargetDistributionChart({
  datasetId,
  columnName,
  dtype,
}: TargetDistributionChartProps) {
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

  if (!data) {
    return (
      <div className="text-[13px] text-zinc-500 py-4 text-center">
        No distribution data available.
      </div>
    );
  }

  // Numeric: histogram
  if (data.dtype === "numeric" && data.histogram) {
    const binLabels = data.histogram.map(
      (b) => `${b.bin_start.toFixed(2)}–${b.bin_end.toFixed(2)}`,
    );
    const counts = data.histogram.map((b) => b.count);

    return (
      <Plot
        data={[
          {
            type: "bar",
            x: binLabels,
            y: counts,
            marker: {
              color: "#6366f1",
              line: { color: "#4f46e5", width: 1 },
            },
          },
        ]}
        layout={{
          title: {
            text: `Distribution of ${columnName} (numeric)`,
            font: { size: 14 },
          },
          xaxis: {
            title: columnName,
            tickangle: -45,
            tickfont: { size: 9 },
            nticks: 20,
          },
          yaxis: { title: "Frequency" },
          paper_bgcolor: "transparent",
          plot_bgcolor: "transparent",
          margin: { t: 40, r: 20, b: 80, l: 50 },
          autosize: true,
          font: { family: "system-ui, sans-serif" },
          bargap: 0.05,
        }}
        config={{
          responsive: true,
          displayModeBar: false,
        }}
        style={{ width: "100%", height: "350px" }}
        useResizeHandler
      />
    );
  }

  // Categorical: bar chart of value counts
  if (data.value_counts && data.value_counts.length > 0) {
    const labels = data.value_counts.map((vc) => vc.value);
    const counts = data.value_counts.map((vc) => vc.count);
    const total = counts.reduce((a, b) => a + b, 0);

    return (
      <Plot
        data={[
          {
            type: "bar",
            x: labels,
            y: counts,
            marker: {
              color: "#8b5cf6",
              line: { color: "#7c3aed", width: 1 },
            },
            text: counts.map((c) => `${((c / total) * 100).toFixed(1)}%`),
            textposition: "outside",
            textfont: { size: 10 },
          },
        ]}
        layout={{
          title: {
            text: `Distribution of ${columnName} (categorical)`,
            font: { size: 14 },
          },
          xaxis: {
            title: columnName,
            tickangle: data.value_counts.length > 10 ? -60 : -30,
            tickfont: { size: 10 },
          },
          yaxis: { title: "Count" },
          paper_bgcolor: "transparent",
          plot_bgcolor: "transparent",
          margin: { t: 40, r: 20, b: 100, l: 50 },
          autosize: true,
          font: { family: "system-ui, sans-serif" },
          bargap: 0.3,
        }}
        config={{
          responsive: true,
          displayModeBar: false,
        }}
        style={{ width: "100%", height: "350px" }}
        useResizeHandler
      />
    );
  }

  return (
    <div className="text-[13px] text-zinc-500 py-4 text-center">
      No distribution data for column "{columnName}".
    </div>
  );
}
