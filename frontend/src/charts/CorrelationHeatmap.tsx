import Plot from "react-plotly.js";

interface CorrelationHeatmapProps {
  matrix: Record<string, Record<string, number>>;
}

export function CorrelationHeatmap({ matrix }: CorrelationHeatmapProps) {
  const columnNames = Object.keys(matrix);
  const values = columnNames.map((row) =>
    columnNames.map((col) => matrix[row]?.[col] ?? 0),
  );

  const colorscale = [
    [0, "#440154"],
    [0.25, "#3b528b"],
    [0.5, "#21918c"],
    [0.75, "#5ec962"],
    [1, "#fde725"],
  ] as [number, string][];

  return (
    <Plot
      data={[
        {
          type: "heatmap",
          z: values,
          x: columnNames,
          y: columnNames,
          colorscale,
          zmin: -1,
          zmax: 1,
          text: values.map((row) =>
            row.map((v) => v.toFixed(3)),
          ),
          texttemplate: "%{text}",
          textfont: { size: 10, color: "white" },
          hoverongaps: false,
        },
      ]}
      layout={{
        title: "Correlation Matrix",
        xaxis: {
          title: "",
          tickangle: -45,
          side: "bottom",
        },
        yaxis: {
          title: "",
          autorange: "reversed",
        },
        paper_bgcolor: "transparent",
        plot_bgcolor: "transparent",
        margin: { t: 40, r: 20, b: 100, l: 100 },
        autosize: true,
        font: { family: "system-ui, sans-serif" },
        width: undefined,
        height: undefined,
      }}
      config={{
        responsive: true,
        displayModeBar: false,
      }}
      style={{ width: "100%", height: "500px" }}
      useResizeHandler
    />
  );
}
