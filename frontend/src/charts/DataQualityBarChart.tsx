import Plot from "react-plotly.js";
import type { ProfileResult, LeakageWarning } from "@/types/profile";

interface DataQualityBarChartProps {
  profile: ProfileResult;
  leakageWarnings?: LeakageWarning[] | null;
}

export function DataQualityBarChart({
  profile,
  leakageWarnings,
}: DataQualityBarChartProps) {
  const totalRows = profile.shape[0];
  const columnNames = Object.keys(profile.dtypes);

  if (columnNames.length === 0) {
    return (
      <div className="text-[13px] text-zinc-500 py-4 text-center">
        No columns to display.
      </div>
    );
  }

  // Build per-column leakage flag set
  const leakageColumns = new Set<string>();
  if (leakageWarnings) {
    for (const w of leakageWarnings) {
      if (w.column) leakageColumns.add(w.column);
      if (w.col_1) leakageColumns.add(w.col_1);
      if (w.col_2) leakageColumns.add(w.col_2);
    }
  }

  // Per-column metrics
  const nullPcts: number[] = [];
  const outlierPcts: number[] = [];
  const leakageFlags: number[] = [];
  const labels: string[] = [];

  for (const col of columnNames) {
    labels.push(col);

    // Null %
    const nullInfo = profile.nulls[col];
    nullPcts.push(nullInfo ? nullInfo.null_pct : 0);

    // Outlier %
    const outlierInfo = profile.outliers[col];
    outlierPcts.push(
      outlierInfo && totalRows > 0
        ? (outlierInfo.outlier_count / totalRows) * 100
        : 0,
    );

    // Leakage flag (0 or 1, scaled to % view)
    leakageFlags.push(leakageColumns.has(col) ? 100 : 0);
  }

  // Color functions based on severity
  const nullColors = nullPcts.map((p) =>
    p > 50 ? "#f43f5e" : p > 20 ? "#f59e0b" : "#10b981",
  );
  const outlierColors = outlierPcts.map((p) =>
    p > 10 ? "#f43f5e" : p > 5 ? "#f59e0b" : "#10b981",
  );
  const leakageColors = leakageFlags.map((f) =>
    f > 0 ? "#ef4444" : "#e4e4e7",
  );

  return (
    <div className="w-full">
      <Plot
        data={[
          {
            type: "bar",
            name: "Null %",
            x: labels,
            y: nullPcts,
            marker: { color: nullColors },
            hovertemplate:
              "<b>%{x}</b><br>Nulls: %{y:.1f}%<extra></extra>",
          },
          {
            type: "bar",
            name: "Outlier %",
            x: labels,
            y: outlierPcts,
            marker: { color: outlierColors },
            hovertemplate:
              "<b>%{x}</b><br>Outliers: %{y:.1f}%<extra></extra>",
          },
          {
            type: "bar",
            name: "Leakage Risk",
            x: labels,
            y: leakageFlags,
            marker: { color: leakageColors },
            hovertemplate:
              "<b>%{x}</b><br>%{y}% risk<extra></extra>",
            showlegend: true,
          },
        ]}
        layout={{
          title: {
            text: "Data Quality Issues per Column",
            font: { size: 14 },
          },
          xaxis: {
            title: "",
            tickangle: -60,
            tickfont: { size: 10 },
          },
          yaxis: {
            title: "Percentage / Risk",
            ticksuffix: "%",
            range: [0, 105],
          },
          barmode: "group",
          bargap: 0.15,
          bargroupgap: 0.1,
          paper_bgcolor: "transparent",
          plot_bgcolor: "transparent",
          margin: { t: 50, r: 20, b: 120, l: 50 },
          autosize: true,
          font: { family: "system-ui, sans-serif" },
          legend: {
            orientation: "h",
            y: -0.2,
            x: 0.5,
            xanchor: "center",
            font: { size: 11 },
          },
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
