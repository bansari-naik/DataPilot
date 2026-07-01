import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { FileDropZone } from "@/components/upload/FileDropZone";

describe("FileDropZone", () => {
  it("renders drop zone with instructions", () => {
    const onFileSelect = vi.fn();
    render(<FileDropZone onFileSelect={onFileSelect} />);

    expect(screen.getByText(/drop your csv file here/i)).toBeInTheDocument();
    expect(screen.getByText(/or click to browse/i)).toBeInTheDocument();
  });

  it("calls onFileSelect when file is selected via hidden input", () => {
    const onFileSelect = vi.fn();
    render(<FileDropZone onFileSelect={onFileSelect} />);

    const file = new File(["a,b,c\n1,2,3"], "data.csv", { type: "text/csv" });
    const hiddenInput = document.querySelector('input[type="file"]') as HTMLInputElement;
    expect(hiddenInput).not.toBeNull();

    fireEvent.change(hiddenInput, { target: { files: [file] } });
    expect(onFileSelect).toHaveBeenCalledWith(file);
  });

  it("shows disabled state when disabled prop is true", () => {
    const onFileSelect = vi.fn();
    render(<FileDropZone onFileSelect={onFileSelect} disabled />);

    const dropZone = screen.getByText(/drop your csv file here/i).closest('div[role="button"]');
    expect(dropZone).toHaveClass("opacity-50");
  });
});
