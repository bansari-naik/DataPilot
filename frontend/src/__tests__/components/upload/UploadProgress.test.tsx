import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { UploadProgress } from "@/components/upload/UploadProgress";

describe("UploadProgress", () => {
  it("renders progress at 0%", () => {
    render(<UploadProgress progress={0} />);
    expect(screen.getByText("0%")).toBeInTheDocument();
  });

  it("renders progress at 50%", () => {
    render(<UploadProgress progress={50} />);
    expect(screen.getByText("50%")).toBeInTheDocument();
  });

  it("renders progress at 100%", () => {
    render(<UploadProgress progress={100} />);
    expect(screen.getByText("100%")).toBeInTheDocument();
  });

  it("displays filename when provided", () => {
    render(<UploadProgress progress={50} fileName="test.csv" />);
    expect(screen.getByText(/test.csv/)).toBeInTheDocument();
  });
});
