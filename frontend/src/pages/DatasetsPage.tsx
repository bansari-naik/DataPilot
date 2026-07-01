import { useState, useEffect, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { Plus, FileSpreadsheet, Trash2, ChevronRight, Upload, AlertCircle, Loader2 } from "lucide-react";
import { listDatasets, deleteDataset } from "@/api/endpoints";
import type { DatasetResponse } from "@/types/dataset";
import { Toaster, toast } from "sonner";

const container = {
  hidden: { opacity: 0 },
  show: { opacity: 1, transition: { staggerChildren: 0.05 } },
};

const item = {
  hidden: { opacity: 0, y: 8 },
  show: { opacity: 1, y: 0, transition: { duration: 0.3, ease: [0.25, 0.1, 0.25, 1] } },
};

export function DatasetsPage() {
  const navigate = useNavigate();
  const [datasets, setDatasets] = useState<DatasetResponse[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchDatasets = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const response = await listDatasets();
      setDatasets(response.datasets);
    } catch (err) {
      const message =
        err instanceof Error ? err.message : "Failed to fetch datasets";
      setError(message);
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchDatasets();
  }, [fetchDatasets]);

  const handleDelete = async (id: string, filename: string) => {
    if (!window.confirm(`Delete dataset "${filename}"? This cannot be undone.`)) return;
    try {
      await deleteDataset(id);
      toast.success(`Deleted ${filename}`);
      fetchDatasets();
    } catch (err) {
      const message = err instanceof Error ? err.message : "Delete failed";
      toast.error(message);
    }
  };

  const formatBytes = (bytes: number) => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  const formatDate = (dateStr: string) => {
    return new Date(dateStr).toLocaleDateString("en-US", {
      month: "short",
      day: "numeric",
      year: "numeric",
    });
  };

  const formatTime = (dateStr: string) => {
    return new Date(dateStr).toLocaleTimeString("en-US", {
      hour: "numeric",
      minute: "2-digit",
    });
  };

  // ─── Error State ──────────────────────────────────
  if (error) {
    return (
      <motion.div
        className="bg-white rounded-2xl border border-zinc-200/80 shadow-[0_1px_3px_rgba(0,0,0,0.04)] p-12 text-center"
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        role="alert"
      >
        <div className="mx-auto mb-4 flex items-center justify-center w-12 h-12 rounded-full bg-rose-50">
          <AlertCircle size={20} className="text-rose-500" />
        </div>
        <p className="text-[15px] font-semibold text-zinc-900 mb-1">
          Error loading datasets
        </p>
        <p className="text-[13px] text-zinc-500 mb-4">{error}</p>
        <button className="inline-flex items-center gap-2 px-4 py-2 rounded-lg text-[13px] font-medium bg-zinc-100 text-zinc-700 hover:bg-zinc-200 transition-colors" onClick={fetchDatasets}>
          <Loader2 size={14} />
          Retry
        </button>
      </motion.div>
    );
  }

  return (
    <div>
      <Toaster position="top-center" />

      {/* ─── Header ─────────────────────────────────── */}
      <motion.div
        className="flex items-center justify-between mb-6"
        initial={{ opacity: 0, y: -8 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.3 }}
      >
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-zinc-900">
            Datasets
          </h1>
          <p className="text-[13px] text-zinc-500 mt-0.5">
            {datasets.length} dataset{datasets.length !== 1 ? "s" : ""} uploaded
          </p>
        </div>
        <button
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg text-[13px] font-medium bg-indigo-600 text-white hover:bg-indigo-700 transition-colors shadow-[0_1px_2px_rgba(79,70,229,0.3)]"
          onClick={() => navigate("/")}
        >
          <Plus size={15} />
          Upload New
        </button>
      </motion.div>

      {/* ─── Loading ────────────────────────────────── */}
      {isLoading ? (
        <div className="bg-white rounded-2xl border border-zinc-200/80 shadow-[0_1px_3px_rgba(0,0,0,0.04)] p-12 text-center" role="status" aria-live="polite">
          <Loader2 size={24} className="mx-auto mb-3 text-indigo-500 animate-spin" />
          <p className="text-[13px] text-zinc-500">Loading datasets...</p>
        </div>
      ) : datasets.length === 0 ? (
        /* ─── Empty State ──────────────────────────────── */
        <motion.div
          className="bg-white rounded-2xl border border-zinc-200/80 shadow-[0_1px_3px_rgba(0,0,0,0.04)] p-12"
          initial={{ opacity: 0, scale: 0.98 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.3 }}
        >
          <div className="flex flex-col items-center text-center">
            <div className="w-16 h-16 rounded-2xl bg-zinc-100 flex items-center justify-center mb-4">
              <Upload size={24} className="text-zinc-400" />
            </div>
            <h3 className="text-[15px] font-semibold text-zinc-900 mb-1">No datasets yet</h3>
            <p className="text-[13px] text-zinc-500 max-w-xs mb-5">
              Upload a CSV file to get started with automated data profiling and analysis.
            </p>
            <button
              className="inline-flex items-center gap-2 px-4 py-2 rounded-lg text-[13px] font-medium bg-indigo-600 text-white hover:bg-indigo-700 transition-colors"
              onClick={() => navigate("/")}
            >
              <Plus size={15} />
              Upload Your First Dataset
            </button>
          </div>
        </motion.div>
      ) : (
        /* ─── Dataset List ─────────────────────────────── */
        <motion.div
          className="space-y-2"
          variants={container}
          initial="hidden"
          animate="show"
        >
          {datasets.map((ds) => (
            <motion.div
              key={ds.id}
              variants={item}
              className="group bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_3px_rgba(0,0,0,0.03)] p-4 flex items-center gap-4 cursor-pointer hover:border-zinc-300 hover:shadow-[0_2px_8px_rgba(0,0,0,0.06)] hover:-translate-y-[1px] transition-all duration-200"
              onClick={() => navigate(`/datasets/${ds.id}`)}
              onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") {
                  e.preventDefault();
                  navigate(`/datasets/${ds.id}`);
                }
              }}
              role="link"
              tabIndex={0}
              aria-label={`Open dataset ${ds.original_filename}`}
            >
              {/* File Icon */}
              <div className="flex-shrink-0 w-10 h-10 rounded-xl bg-indigo-50 flex items-center justify-center">
                <FileSpreadsheet size={18} className="text-indigo-500" />
              </div>

              {/* Info */}
              <div className="flex-1 min-w-0">
                <p className="text-[13px] font-semibold text-zinc-900 truncate">
                  {ds.original_filename}
                </p>
                <p className="text-[11px] text-zinc-400 mt-0.5">
                  {formatDate(ds.uploaded_at)} at {formatTime(ds.uploaded_at)}
                </p>
              </div>

              {/* Stats */}
              <div className="hidden sm:flex items-center gap-4 flex-shrink-0">
                <div className="text-right">
                  <p className="text-[12px] font-medium text-zinc-700">
                    {ds.row_count?.toLocaleString() ?? "—"}
                  </p>
                  <p className="text-[10px] text-zinc-400">rows</p>
                </div>
                <div className="text-right">
                  <p className="text-[12px] font-medium text-zinc-700">
                    {ds.column_count ?? "—"}
                  </p>
                  <p className="text-[10px] text-zinc-400">cols</p>
                </div>
                <span className="px-2 py-0.5 rounded text-[10px] font-medium bg-zinc-100 text-zinc-500">
                  {formatBytes(ds.file_size_bytes)}
                </span>
              </div>

              {/* Delete */}
              <button
                className="flex-shrink-0 p-1.5 rounded-lg opacity-0 group-hover:opacity-100 focus-visible:opacity-100 text-zinc-400 hover:text-rose-500 hover:bg-rose-50 transition-all"
                onClick={(e) => {
                  e.stopPropagation();
                  handleDelete(ds.id, ds.original_filename);
                }}
                title="Delete dataset"
                aria-label={`Delete dataset ${ds.original_filename}`}
              >
                <Trash2 size={14} />
              </button>

              {/* Arrow */}
              <ChevronRight
                size={16}
                className="flex-shrink-0 text-zinc-300 opacity-0 group-hover:opacity-100 transition-opacity"
              />
            </motion.div>
          ))}
        </motion.div>
      )}
    </div>
  );
}
