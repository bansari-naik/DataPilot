import { useState, useRef, type DragEvent, type ChangeEvent } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Upload, FileSpreadsheet, CloudUpload } from "lucide-react";
import { cn } from "@/lib/utils";

interface FileDropZoneProps {
  onFileSelect: (file: File) => void;
  disabled?: boolean;
}

export function FileDropZone({ onFileSelect, disabled }: FileDropZoneProps) {
  const [isDragging, setIsDragging] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  const handleDragOver = (e: DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (!disabled) setIsDragging(true);
  };

  const handleDragLeave = (e: DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
  };

  const handleDrop = (e: DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
    if (disabled) return;

    const file = e.dataTransfer.files?.[0];
    if (file && file.name.endsWith(".csv")) {
      onFileSelect(file);
    }
  };

  const handleClick = () => {
    if (!disabled) inputRef.current?.click();
  };

  const handleFileChange = (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) onFileSelect(file);
  };

  return (
    <motion.div
      className={cn(
        "relative rounded-xl cursor-pointer transition-colors duration-200",
        disabled && "opacity-50 cursor-not-allowed",
      )}
      onDragOver={handleDragOver}
      onDragLeave={handleDragLeave}
      onDrop={handleDrop}
      onClick={handleClick}
      role="button"
      tabIndex={0}
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") handleClick();
      }}
      whileHover={!disabled ? { scale: 1.005 } : undefined}
      whileTap={!disabled ? { scale: 0.995 } : undefined}
    >
      <input
        ref={inputRef}
        type="file"
        accept=".csv"
        className="hidden"
        onChange={handleFileChange}
        disabled={disabled}
      />

      {/* Animated dashed border */}
      <div
        className={cn(
          "absolute inset-0 rounded-xl border-2 border-dashed transition-all duration-300",
          isDragging
            ? "border-indigo-400 bg-indigo-50/50"
            : "border-zinc-200 hover:border-zinc-300 bg-zinc-50/50",
        )}
      />

      {/* Glow effect on drag */}
      <AnimatePresence>
        {isDragging && (
          <motion.div
            className="absolute inset-0 rounded-xl bg-gradient-to-b from-indigo-100/40 to-transparent pointer-events-none"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.2 }}
          />
        )}
      </AnimatePresence>

      {/* Content */}
      <div className="relative z-10 flex flex-col items-center gap-4 py-10 px-6">
        <motion.div
          className={cn(
            "w-14 h-14 rounded-2xl flex items-center justify-center transition-colors duration-200",
            isDragging
              ? "bg-indigo-500 text-white shadow-[0_4px_16px_rgba(99,102,241,0.3)]"
              : "bg-white text-zinc-400 border border-zinc-200",
          )}
          animate={isDragging ? { y: -4, scale: 1.05 } : { y: 0, scale: 1 }}
          transition={{ type: "spring", stiffness: 300, damping: 20 }}
        >
          {isDragging ? (
            <CloudUpload size={24} />
          ) : (
            <Upload size={20} />
          )}
        </motion.div>

        <div className="text-center">
          <p className="text-[14px] font-semibold text-zinc-800">
            {isDragging ? "Drop your file here" : "Drop your CSV file here"}
          </p>
          <p className="text-[12px] text-zinc-400 mt-1">
            or click to browse your files
          </p>
        </div>

        <div className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-[11px] font-medium bg-white border border-zinc-200 text-zinc-500">
          <FileSpreadsheet size={12} />
          .csv only · Max 200 MB
        </div>
      </div>
    </motion.div>
  );
}
