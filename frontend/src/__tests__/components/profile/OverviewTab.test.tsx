import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { OverviewTab } from "@/components/profile/OverviewTab";
import type { ProfileResult } from "@/types/profile";

const mockProfile: ProfileResult = {
  shape: [100, 5],
  dtypes: {
    col1: "int64",
    col2: "float64",
    col3: "object",
    col4: "bool",
    col5: "datetime64[ns]",
  },
  nulls: {},
  duplicates: { duplicate_count: 0, duplicate_rows: [] },
  outliers: {},
  correlation_matrix: null,
};

describe("OverviewTab", () => {
  it("renders shape information", () => {
    render(<OverviewTab profile={mockProfile} />);

    expect(screen.getByText("100")).toBeInTheDocument();
    expect(screen.getByText("5")).toBeInTheDocument();
    expect(screen.getByText("500")).toBeInTheDocument(); // 100 * 5
  });

  it("renders all dtype entries", () => {
    render(<OverviewTab profile={mockProfile} />);

    expect(screen.getByText("col1")).toBeInTheDocument();
    expect(screen.getByText("col2")).toBeInTheDocument();
    expect(screen.getByText("col3")).toBeInTheDocument();
    expect(screen.getByText("int64")).toBeInTheDocument();
    expect(screen.getByText("float64")).toBeInTheDocument();
    expect(screen.getByText("object")).toBeInTheDocument();
  });
});
