import { motion } from "framer-motion";
import { Loader2 } from "lucide-react";

interface UploadProgressProps {
  progress: number;
  fileName?: string;
}

export function UploadProgress({ progress, fileName }: UploadProgressProps) {
  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <motion.div
            animate={{ rotate: 360 }}
            transition={{ repeat: Infinity, duration: 0.8, ease: "linear" }}
          >
            <Loader2 size={14} className="text-indigo-500" />
          </motion.div>
          <span className="text-[13px] font-medium text-zinc-700">
            Uploading{fileName ? `: ${fileName}` : ""}
          </span>
        </div>
        <span className="font-mono text-[12px] font-bold text-indigo-600">
          {progress}%
        </span>
      </div>

      <div className="w-full h-1.5 rounded-full bg-zinc-100 overflow-hidden">
        <motion.div
          className="h-full rounded-full bg-gradient-to-r from-indigo-500 to-violet-500"
          initial={{ width: 0 }}
          animate={{ width: `${progress}%` }}
          transition={{ duration: 0.4, ease: [0.25, 0.1, 0.25, 1] }}
        />
      </div>
    </div>
  );
}
