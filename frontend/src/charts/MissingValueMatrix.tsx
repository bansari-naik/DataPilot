import { useEffect, useState } from "react";
import Plot from "react-plotly.js";
import { Loader2 } from "lucide-react";

const API_BASE = import.meta.env.VITE_API_BASE || "/api";

interface NullMatrixData {
  columns: string[];
  null_matrix: boolean[][];
  total_rows: number;
  sampled_rows: number;
}

interface MissingValueMatrixProps {
  datasetId: string;
}

export function MissingValueMatrix({ datasetId }: MissingValueMatrixProps) {
  const [data, setData] = useState<NullMatrixData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);

    fetch(`${API_BASE}/datasets/${datasetId}/null-matrix?max_rows=100`)
      .then((r) => {
        if (!r.ok) throw new Error(`Failed to load null matrix (${r.status})`);
        return r.json();
      })
      .then((json: NullMatrixData) => {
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
  }, [datasetId]);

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

  if (!data || data.null_matrix.length === 0) {
    return (
      <div className="text-[13px] text-zinc-500 py-4 text-center">
        No data available for null matrix.
      </div>
    );
  }

  // Convert boolean matrix to numeric (1 = null, 0 = present)
  const zValues: number[][] = [];
  for (let colIdx = 0; colIdx < data.columns.length; colIdx++) {
    const col: number[] = [];
    for (let rowIdx = 0; rowIdx < data.null_matrix.length; rowIdx++) {
      col.push(data.null_matrix[rowIdx][colIdx] ? 1 : 0);
    }
    zValues.push(col);
  }

  // Row labels (sampled row indices)
  const rowLabels = Array.from(
    { length: data.sampled_rows },
    (_, i) => `#${i + 1}`,
  );

  const hasNulls = zValues.some((row) => row.some((v) => v === 1));

  return (
    <div className="w-full">
      <Plot
        data={[
          {
            type: "heatmap",
            z: zValues,
            x: rowLabels,
            y: data.columns,
            colorscale: [
              [0, "#6366f1"], // present = indigo
              [1, "#f1f5f9"], // null = near-white
            ],
            zmin: 0,
            zmax: 1,
            showscale: false,
            hoverongaps: false,
            hovertemplate:
              "<b>%{y}</b><br>Row: %{x}<br>%{z ? 'Missing' : 'Present'}<extra></extra>",
          },
        ]}
        layout={{
          title: {
            text: `Missing Value Pattern<br><span style="font-size:11px;font-weight:400;color:#a1a1aa">
              ${data.columns.length} columns × ${data.sampled_rows} sampled rows
              (of ${data.total_rows.toLocaleString()} total)
              ${hasNulls ? "" : " — No missing values found"}</span>`,
          },
          xaxis: {
            title: "Sampled Row Index",
            tickangle: -45,
            tickfont: { size: 9 },
            dtick: Math.max(1, Math.floor(data.sampled_rows / 20)),
          },
          yaxis: {
            title: "",
            autorange: "reversed",
            tickfont: { size: 10 },
          },
          paper_bgcolor: "transparent",
          plot_bgcolor: "transparent",
          margin: { t: 60, r: 20, b: 80, l: 120 },
          autosize: true,
          font: { family: "system-ui, sans-serif" },
        }}
        config={{
          responsive: true,
          displayModeBar: false,
        }}
        style={{ width: "100%", height: "400px" }}
        useResizeHandler
      />
    </div>
  );
}
