import { useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { Sparkles, CheckCircle2, ArrowRight, Shield, Zap, FileText, BarChart3, Layers, Brain } from "lucide-react";
import { FileDropZone } from "@/components/upload/FileDropZone";
import { UploadProgress } from "@/components/upload/UploadProgress";
import { useUpload } from "@/hooks/useUpload";
import { Toaster, toast } from "sonner";

const features = [
  { icon: BarChart3, label: "Auto Profiling", desc: "Shape, types, nulls, outliers, duplicates", color: "text-indigo-600 bg-indigo-50" },
  { icon: Layers, label: "Smart Cleaning", desc: "Automated data cleaning suggestions", color: "text-violet-600 bg-violet-50" },
  { icon: Brain, label: "AI Explanations", desc: "Plain-language explanations of decisions", color: "text-emerald-600 bg-emerald-50" },
  { icon: Zap, label: "Feature Engineering", desc: "Encoding, scaling, datetime extraction", color: "text-amber-600 bg-amber-50" },
  { icon: FileText, label: "Export Ready", desc: "Download cleaned CSV instantly", color: "text-sky-600 bg-sky-50" },
];

const container = {
  hidden: { opacity: 0 },
  show: {
    opacity: 1,
    transition: { staggerChildren: 0.08, delayChildren: 0.15 },
  },
};

const item = {
  hidden: { opacity: 0, y: 12 },
  show: { opacity: 1, y: 0, transition: { duration: 0.4, ease: [0.25, 0.1, 0.25, 1] } },
};

export function UploadPage() {
  const navigate = useNavigate();
  const { upload, isUploading, progress, error } = useUpload();

  const handleFileSelect = async (file: File) => {
    try {
      const result = await upload(file);
      toast.success("Upload successful! Analyzing dataset...");
      navigate(`/datasets/${result.dataset_id}`);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Upload failed";
      toast.error(message);
    }
  };

  return (
    <div className="min-h-[calc(100vh-8rem)] flex items-center justify-center">
      <Toaster position="top-center" />

      <motion.div
        className="w-full max-w-5xl grid grid-cols-1 lg:grid-cols-2 gap-12 items-center"
        variants={container}
        initial="hidden"
        animate="show"
      >
        {/* ─── Left: Hero Copy ─────────────────────────── */}
        <motion.div variants={item} className="space-y-7">
          {/* AI Badge */}
          <motion.div
            className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-indigo-50 border border-indigo-200/60"
            whileHover={{ scale: 1.02 }}
          >
            <Sparkles size={14} className="text-indigo-500" />
            <span className="text-[12px] font-semibold text-indigo-700">AI-Powered Analysis</span>
          </motion.div>

          {/* Heading */}
          <div>
            <h1 className="text-4xl sm:text-5xl font-bold tracking-tight text-zinc-900 leading-[1.1]">
              Analyze Your{" "}
              <span className="bg-gradient-to-r from-indigo-600 via-violet-600 to-indigo-600 bg-clip-text text-transparent">
                Dataset
              </span>{" "}
              with AI
            </h1>
            <p className="mt-4 text-[15px] text-zinc-500 leading-relaxed max-w-lg">
              Drop a CSV file and let DataPilot automatically profile, clean, and explain your data
              using local AI models. No data leaves your machine.
            </p>
          </div>

          {/* Feature Checklist */}
          <motion.ul className="space-y-3" role="list">
            {features.map((f, i) => (
              <motion.li
                key={f.label}
                className="flex items-center gap-3"
                variants={item}
              >
                <span className={`flex items-center justify-center w-7 h-7 rounded-lg ${f.color}`}>
                  <f.icon size={14} />
                </span>
                <div>
                  <span className="text-[13px] font-medium text-zinc-800">{f.label}</span>
                  <span className="text-[12px] text-zinc-400 ml-2 hidden sm:inline">— {f.desc}</span>
                </div>
              </motion.li>
            ))}
          </motion.ul>

          {/* CTA Row */}
          <motion.div className="flex items-center gap-4 pt-1" variants={item}>
            <span className="flex items-center gap-1.5 text-[12px] text-zinc-400">
              <Shield size={12} />
              100% local processing
            </span>
            <span className="w-1 h-1 rounded-full bg-zinc-300" />
            <span className="flex items-center gap-1.5 text-[12px] text-zinc-400">
              <Zap size={12} />
              No signup required
            </span>
          </motion.div>
        </motion.div>

        {/* ─── Right: Upload Panel ─────────────────────── */}
        <motion.div variants={item}>
          <div className="bg-white rounded-2xl border border-zinc-200/80 shadow-[0_2px_12px_rgba(0,0,0,0.04),0_0_0_1px_rgba(0,0,0,0.02)] p-6">
            <FileDropZone onFileSelect={handleFileSelect} disabled={isUploading} />

            {isUploading && (
              <div className="mt-5">
                <UploadProgress progress={progress} />
              </div>
            )}

            {error && !isUploading && (
              <motion.div
                className="mt-4 p-3 rounded-xl text-[13px] bg-rose-50 text-rose-700 border border-rose-200/60"
                role="alert"
                initial={{ opacity: 0, y: 4 }}
                animate={{ opacity: 1, y: 0 }}
              >
                {error}
              </motion.div>
            )}

            {/* Supported Formats */}
            <div className="flex items-center justify-center gap-4 mt-5 pt-4 border-t border-zinc-100">
              <span className="text-[11px] text-zinc-400">Supported formats</span>
              <div className="flex items-center gap-1.5">
                <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-zinc-100 text-zinc-500">.CSV</span>
              </div>
              <span className="text-[11px] text-zinc-400">Max 200 MB</span>
            </div>
          </div>

          {/* Privacy Badge */}
          <motion.div
            className="flex items-center justify-center gap-2 mt-4"
            variants={item}
          >
            <Shield size={12} className="text-zinc-400" />
            <span className="text-[11px] text-zinc-400">Your data never leaves your machine</span>
          </motion.div>
        </motion.div>
      </motion.div>
    </div>
  );
}
