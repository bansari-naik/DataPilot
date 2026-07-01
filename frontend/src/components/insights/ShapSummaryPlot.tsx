import Plot from "react-plotly.js";

interface ShapSummaryPlotProps {
  shapValues: number[][];
  featureNames: string[];
  expectedValue: number;
}

export function ShapSummaryPlot({
  shapValues,
  featureNames,
  expectedValue,
}: ShapSummaryPlotProps) {
  if (!shapValues.length || !featureNames.length) {
    return (
      <div className="text-[13px] text-zinc-400 italic">
        No SHAP values available to plot.
      </div>
    );
  }

  const numFeatures = featureNames.length;

  // Build traces: one scatter trace per feature (jittered along y axis)
  const traces: Array<Record<string, unknown>> = [];
  const colors = [
    "#6366f1",
    "#f43f5e",
    "#10b981",
    "#f59e0b",
    "#8b5cf6",
    "#ec4899",
    "#06b6d4",
    "#eab308",
  ];

  for (let fi = 0; fi < numFeatures; fi++) {
    const values = shapValues.map((row) => row[fi]);
    const yPositions = values.map(() => fi + 1 + (Math.random() - 0.5) * 0.4);

    traces.push({
      type: "scatter",
      mode: "markers",
      y: yPositions,
      x: values,
      name: featureNames[fi],
      marker: {
        size: 6,
        color: colors[fi % colors.length],
        opacity: 0.6,
        line: {
          width: 0.5,
          color: "rgba(0,0,0,0.2)",
        },
      },
      showlegend: numFeatures <= 12,
    });
  }

  return (
    <div className="w-full">
      <h3 className="text-[14px] font-semibold text-zinc-900 mb-1">SHAP Summary Plot</h3>
      <p className="text-[12px] text-zinc-500 mb-3">
        Each dot represents a single row's SHAP value for that feature.
        Expected value (baseline): {expectedValue.toFixed(4)}
      </p>
      <Plot
        data={traces}
        layout={{
          title: undefined,
          xaxis: { title: "SHAP Value (impact on model output)" },
          yaxis: {
            title: undefined,
            tickvals: featureNames.map((_, i) => i + 1),
            ticktext: featureNames,
            automargin: true,
          },
          paper_bgcolor: "transparent",
          plot_bgcolor: "transparent",
          margin: { t: 10, r: 20, b: 50, l: 140 },
          autosize: true,
          font: { family: "system-ui, sans-serif" },
          showlegend: numFeatures <= 12,
          legend: {
            orientation: "h",
            y: -0.2,
            font: { size: 10 },
          },
        }}
        config={{
          responsive: true,
          displayModeBar: false,
        }}
        style={{
          width: "100%",
          height: `${Math.max(250, numFeatures * 40)}px`,
        }}
        useResizeHandler
      />
    </div>
  );
}
