import { AlertTriangle } from "lucide-react";

interface LlmUnavailableBannerProps {
  modelName: string | null;
}

export function LlmUnavailableBanner({ modelName }: LlmUnavailableBannerProps) {
  return (
    <div
      className="bg-amber-50 rounded-xl border border-amber-200/60 p-4"
      role="alert"
    >
      <div className="flex items-start gap-3">
        <div className="w-7 h-7 rounded-lg bg-amber-100 flex items-center justify-center text-amber-600 flex-shrink-0">
          <AlertTriangle size={14} />
        </div>
        <div className="space-y-1.5">
          <p className="text-[13px] font-semibold text-amber-700">
            AI Explanation Unavailable
          </p>
          <p className="text-[12px] leading-relaxed text-amber-800/70">
            Local LLM (Ollama) is not available or the model{" "}
            <code className="px-1 py-0.5 rounded bg-amber-100/60 text-[11px] font-mono text-amber-800">
              {modelName || "unknown"}
            </code>{" "}
            is not installed.
          </p>
          <div className="text-[11px] space-y-1 pt-1 text-amber-800/70">
            <p className="font-medium">To enable AI-powered explanations:</p>
            <ol className="list-decimal list-inside space-y-0.5">
              <li>
                Install Ollama from{" "}
                <a
                  href="https://ollama.ai"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="underline text-amber-700 hover:text-amber-800"
                >
                  ollama.ai
                </a>
              </li>
              <li>
                Pull the model:{" "}
                <code className="px-1 py-0.5 rounded bg-amber-100/60 text-[11px] font-mono text-amber-800">
                  ollama pull {modelName || "qwen2.5-coder:7b"}
                </code>
              </li>
              <li>Restart the backend application</li>
            </ol>
          </div>
        </div>
      </div>
    </div>
  );
}
