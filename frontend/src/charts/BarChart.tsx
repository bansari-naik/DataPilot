import Plot from "react-plotly.js";

interface BarChartProps {
  data: { column: string; null_pct: number }[];
  xKey: string;
  yKey: string;
  title: string;
  yLabel: string;
}

export function BarChart({ data, xKey, yKey, title, yLabel }: BarChartProps) {
  return (
    <Plot
      data={[
        {
          type: "bar",
          x: data.map((d) => d[xKey as keyof typeof d]),
          y: data.map((d) => d[yKey as keyof typeof d]),
          marker: {
            color: "#f43f5e",
            line: {
              color: "#e11d48",
              width: 1,
            },
          },
        },
      ]}
      layout={{
        title,
        xaxis: { title: xKey },
        yaxis: { title: yLabel, ticksuffix: "%" },
        paper_bgcolor: "transparent",
        plot_bgcolor: "transparent",
        margin: { t: 40, r: 20, b: 80, l: 50 },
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
