import { describe, it, expect } from "vitest";
import { render } from "@testing-library/react";
import { CorrelationHeatmap } from "@/charts/CorrelationHeatmap";

describe("CorrelationHeatmap", () => {
  it("renders without crashing with mock matrix", () => {
    const matrix = {
      a: { a: 1, b: 0.5 },
      b: { a: 0.5, b: 1 },
    };

    const { container } = render(<CorrelationHeatmap matrix={matrix} />);
    // Plotly renders a div with the .js-plotly-plot class
    expect(container.querySelector(".js-plotly-plot")).toBeTruthy();
  });

  it("renders with single column matrix", () => {
    const matrix = {
      x: { x: 1 },
    };

    const { container } = render(<CorrelationHeatmap matrix={matrix} />);
    expect(container.querySelector(".js-plotly-plot")).toBeTruthy();
  });

  it("handles empty matrix gracefully", () => {
    const matrix = {};

    const { container } = render(<CorrelationHeatmap matrix={matrix} />);
    // Should still render the plot container
    expect(container.querySelector(".js-plotly-plot")).toBeTruthy();
  });
});
