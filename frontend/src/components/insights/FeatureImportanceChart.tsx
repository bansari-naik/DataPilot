import Plot from "react-plotly.js";

interface FeatureImportanceChartProps {
  importance: Record<string, number>;
}

export function FeatureImportanceChart({
  importance,
}: FeatureImportanceChartProps) {
  const entries = Object.entries(importance).sort((a, b) => b[1] - a[1]);
  const featureNames = entries.map(([name]) => name);
  const values = entries.map(([, val]) => val);

  // Color scale: higher importance = darker indigo
  const maxVal = Math.max(...values, 0.001);
  const colors = values.map(
    (v) => `rgba(99, 102, 241, ${0.3 + (v / maxVal) * 0.7})`,
  );

  return (
    <div className="w-full">
      <h3 className="text-[14px] font-semibold text-zinc-900 mb-3">Feature Importance (SHAP)</h3>
      <Plot
        data={[
          {
            type: "bar",
            orientation: "h",
            x: values,
            y: featureNames,
            marker: {
              color: colors,
              line: {
                color: "rgba(99, 102, 241, 0.8)",
                width: 1,
              },
            },
          },
        ]}
        layout={{
          title: undefined,
          xaxis: { title: "Mean |SHAP Value|" },
          yaxis: {
            title: undefined,
            automargin: true,
            categoryorder: "array",
            categoryarray: featureNames.slice().reverse(),
          },
          paper_bgcolor: "transparent",
          plot_bgcolor: "transparent",
          margin: { t: 10, r: 20, b: 50, l: 120 },
          autosize: true,
          font: { family: "system-ui, sans-serif" },
        }}
        config={{
          responsive: true,
          displayModeBar: false,
        }}
        style={{ width: "100%", height: `${Math.max(200, entries.length * 32)}px` }}
        useResizeHandler
      />
    </div>
  );
}
