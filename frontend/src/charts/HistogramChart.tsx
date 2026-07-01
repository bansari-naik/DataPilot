import Plot from "react-plotly.js";

interface HistogramChartProps {
  columnName: string;
  values: number[];
}

export function HistogramChart({ columnName, values }: HistogramChartProps) {
  return (
    <Plot
      data={[
        {
          type: "histogram",
          x: values,
          nbinsx: 20,
          marker: {
            color: "#6366f1",
            line: {
              color: "#4f46e5",
              width: 1,
            },
          },
        },
      ]}
      layout={{
        title: `Distribution of ${columnName}`,
        xaxis: { title: columnName },
        yaxis: { title: "Frequency" },
        paper_bgcolor: "transparent",
        plot_bgcolor: "transparent",
        margin: { t: 40, r: 20, b: 40, l: 50 },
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
  );
}
