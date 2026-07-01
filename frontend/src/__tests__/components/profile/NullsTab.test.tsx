import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { NullsTab } from "@/components/profile/NullsTab";
import type { ProfileResult } from "@/types/profile";

const profileWithNulls: ProfileResult = {
  shape: [100, 2],
  dtypes: { a: "int64", b: "float64" },
  nulls: {
    a: { null_count: 5, null_pct: 5 },
    b: { null_count: 20, null_pct: 20 },
  },
  duplicates: { duplicate_count: 0, duplicate_rows: [] },
  outliers: {},
  correlation_matrix: null,
};

const profileWithoutNulls: ProfileResult = {
  shape: [100, 2],
  dtypes: { a: "int64", b: "float64" },
  nulls: {
    a: { null_count: 0, null_pct: 0 },
    b: { null_count: 0, null_pct: 0 },
  },
  duplicates: { duplicate_count: 0, duplicate_rows: [] },
  outliers: {},
  correlation_matrix: null,
};

describe("NullsTab", () => {
  it("renders table with null info", () => {
    render(<NullsTab profile={profileWithNulls} />);

    expect(screen.getByText("a")).toBeInTheDocument();
    expect(screen.getByText("b")).toBeInTheDocument();
    expect(screen.getByText("5")).toBeInTheDocument();
    expect(screen.getByText("20")).toBeInTheDocument();
  });

  it("shows no missing values message when none exist", () => {
    render(<NullsTab profile={profileWithoutNulls} />);

    expect(
      screen.getByText(/no missing values found/i),
    ).toBeInTheDocument();
  });
});
