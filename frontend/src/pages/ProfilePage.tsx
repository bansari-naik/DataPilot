import { useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import {
  ArrowLeft, RefreshCw, Download, FileText, Activity,
  Layers, AlertTriangle, Copy, Box, AlertCircle, Loader2,
} from "lucide-react";
import { useDataset } from "@/hooks/useDataset";
import { HealthScoreCard } from "@/components/profile/HealthScoreCard";
import { LeakageWarnings } from "@/components/profile/LeakageWarnings";
import { OverviewTab } from "@/components/profile/OverviewTab";
import { NullsTab } from "@/components/profile/NullsTab";
import { DuplicatesTab } from "@/components/profile/DuplicatesTab";
import { OutliersTab } from "@/components/profile/OutliersTab";
import { CorrelationTab } from "@/components/profile/CorrelationTab";
import { PreprocessingTab } from "@/components/preprocessing/PreprocessingTab";
import { TargetSelector } from "@/components/insights/TargetSelector";
import { FeatureImportanceChart } from "@/components/insights/FeatureImportanceChart";
import { ShapSummaryPlot } from "@/components/insights/ShapSummaryPlot";
import { MetricsCard } from "@/components/insights/MetricsCard";
import { ExplanationPanel } from "@/components/explanation/ExplanationPanel";
import { StepProgress } from "@/components/pipeline/StepProgress";
import { TargetDistributionChart } from "@/charts/TargetDistributionChart";
import { ClassImbalanceChart } from "@/charts/ClassImbalanceChart";

const TAB_ITEMS = [
  { key: "overview", label: "Overview" },
  { key: "nulls", label: "Missing Values" },
  { key: "duplicates", label: "Duplicates" },
  { key: "outliers", label: "Outliers" },
  { key: "correlations", label: "Correlations" },
  { key: "preprocessing", label: "Preprocessing" },
  { key: "insights", label: "Insights" },
  { key: "explanation", label: "Explanation" },
] as const;

type TabKey = (typeof TAB_ITEMS)[number]["key"];

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function formatNumber(n: number): string {
  return n.toLocaleString();
}

const stats = [
  { key: "rows", label: "Rows", color: "indigo", icon: Layers },
  { key: "cols", label: "Columns", color: "violet", icon: Box },
  { key: "missing", label: "Missing", color: "amber", icon: AlertTriangle },
  { key: "duplicates", label: "Duplicates", color: "rose", icon: Copy },
  { key: "outliers", label: "Outliers", color: "amber", icon: AlertCircle },
  { key: "memory", label: "Memory", color: "sky", icon: Activity },
] as const;

export function ProfilePage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [activeTab, setActiveTab] = useState<TabKey>("overview");

  const {
    dataset,
    profile,
    cleaningPlan,
    preprocessingPlan,
    featureImportance,
    explanation,
    runId,
    isLoading,
    error,
    refetch,
    triggerWithTarget,
    currentStep,
    pipelineSteps,
  } = useDataset(id);

  const hasPreprocessing =
    cleaningPlan !== null && preprocessingPlan !== null && runId !== null;

  const availableTabs = TAB_ITEMS.filter((t) => {
    if (t.key === "preprocessing") return hasPreprocessing;
    return true;
  });

  // ─── Loading State ────────────────────────────────
  if (isLoading && !profile) {
    return (
      <div className="flex flex-col items-center justify-center py-32" role="status" aria-live="polite">
        <motion.div
          animate={{ rotate: 360 }}
          transition={{ repeat: Infinity, duration: 1, ease: "linear" }}
        >
          <Loader2 size={36} className="text-indigo-500" />
        </motion.div>
        <p className="text-[15px] font-semibold text-zinc-900 mt-5">
          Analyzing dataset...
        </p>
        <p className="text-[13px] text-zinc-500 mt-1">
          Running profiling pipeline — this may take a moment for large files.
        </p>
      </div>
    );
  }

  // ─── Error State ──────────────────────────────────
  if (error && !profile) {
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
        <p className="text-[15px] font-semibold text-zinc-900 mb-1">Error loading dataset</p>
        <p className="text-[13px] text-zinc-500 mb-4">{error}</p>
        <button
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg text-[13px] font-medium bg-zinc-100 text-zinc-700 hover:bg-zinc-200 transition-colors"
          onClick={refetch}
        >
          <RefreshCw size={14} />
          Retry
        </button>
      </motion.div>
    );
  }

  // ─── Pipeline Running State ──────────────────────
  if (runId && !profile && !error) {
    return (
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ duration: 0.3 }}>
        <div className="flex items-center gap-3 mb-6">
          <button
            className="p-1.5 rounded-lg text-zinc-400 hover:text-zinc-600 hover:bg-zinc-100 transition-colors"
            onClick={() => navigate("/datasets")}
            aria-label="Back to datasets"
          >
            <ArrowLeft size={18} />
          </button>
          <h1 className="text-xl font-bold tracking-tight text-zinc-900 truncate">
            {dataset?.original_filename || "Loading..."}
          </h1>
        </div>
        <div className="max-w-md mx-auto mt-8">
          <StepProgress steps={pipelineSteps} currentStep={currentStep} />
        </div>
      </motion.div>
    );
  }

  // ─── Not Found State ──────────────────────────────
  if (!dataset || !profile) {
    return (
      <motion.div
        className="bg-white rounded-2xl border border-zinc-200/80 shadow-[0_1px_3px_rgba(0,0,0,0.04)] p-12 text-center"
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
      >
        <div className="mx-auto mb-4 flex items-center justify-center w-12 h-12 rounded-full bg-zinc-100">
          <FileText size={20} className="text-zinc-400" />
        </div>
        <p className="text-[15px] font-semibold text-zinc-900">Dataset not found</p>
        <p className="text-[13px] text-zinc-500 mt-1">
          The dataset may have been deleted or the link is invalid.
        </p>
      </motion.div>
    );
  }

  // ─── Compute summary stats ────────────────────────
  const [rows, cols] = profile.shape;
  const totalCells = rows * cols;
  const nullCols = Object.values(profile.nulls).filter((n) => n.null_count > 0);
  const totalNulls = nullCols.reduce((sum, n) => sum + n.null_count, 0);
  const outlierCols = Object.values(profile.outliers).filter((o) => o.outlier_count > 0);
  const totalOutliers = outlierCols.reduce((sum, o) => sum + o.outlier_count, 0);
  const numericCols = Object.values(profile.dtypes).filter((d) => d === "numeric").length;
  const textCols = Object.values(profile.dtypes).filter((d) => d === "text").length;

  const hasMissing = totalNulls > 0;
  const hasDuplicates = profile.duplicates.duplicate_count > 0;
  const hasOutliers = totalOutliers > 0;

  const metricValues: Record<string, { value: string; sub?: string; hasIssue: boolean }> = {
    rows: { value: formatNumber(rows), hasIssue: false },
    cols: { value: String(cols), sub: `${numericCols} numeric · ${textCols} text`, hasIssue: false },
    missing: {
      value: formatNumber(totalNulls),
      sub: `${((totalNulls / totalCells) * 100).toFixed(1)}% of cells`,
      hasIssue: hasMissing,
    },
    duplicates: {
      value: formatNumber(profile.duplicates.duplicate_count),
      sub: hasDuplicates
        ? `${((profile.duplicates.duplicate_count / rows) * 100).toFixed(1)}% of rows`
        : "No duplicates",
      hasIssue: hasDuplicates,
    },
    outliers: {
      value: formatNumber(totalOutliers),
      sub: `${outlierCols.length} column${outlierCols.length !== 1 ? "s" : ""} affected`,
      hasIssue: hasOutliers,
    },
    memory: {
      value: formatBytes(dataset.file_size_bytes),
      sub: `${formatNumber(totalCells)} cells`,
      hasIssue: false,
    },
  };

  return (
    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ duration: 0.3 }}>
      {/* ─── Dataset Header ─────────────────────────── */}
      <div className="flex flex-col lg:flex-row lg:items-start lg:justify-between gap-4 mb-6">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-3 mb-2">
            <button
              className="p-1.5 rounded-lg text-zinc-400 hover:text-zinc-600 hover:bg-zinc-100 transition-colors"
              onClick={() => navigate("/datasets")}
              aria-label="Back to datasets"
            >
              <ArrowLeft size={18} />
            </button>
            <h1
              className="text-xl font-bold tracking-tight text-zinc-900 truncate"
              title={dataset.original_filename}
            >
              {dataset.original_filename}
            </h1>
          </div>
          <div className="flex items-center gap-2.5 ml-10 flex-wrap">
            <span className="text-[12px] text-zinc-500">
              Uploaded {new Date(dataset.uploaded_at).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" })}
            </span>
            <span className="px-2 py-0.5 rounded text-[11px] font-medium bg-indigo-50 text-indigo-600">{formatNumber(rows)} rows</span>
            <span className="px-2 py-0.5 rounded text-[11px] font-medium bg-violet-50 text-violet-600">{cols} columns</span>
            <span className="px-2 py-0.5 rounded text-[11px] font-medium bg-zinc-100 text-zinc-500">{formatBytes(dataset.file_size_bytes)}</span>
            <span className="px-2 py-0.5 rounded text-[11px] font-medium bg-zinc-100 text-zinc-500">CSV</span>
          </div>
        </div>

        {/* Action buttons */}
        <div className="flex items-center gap-2 ml-10 lg:ml-0 flex-shrink-0">
          <button className="inline-flex items-center gap-2 px-3 py-1.5 rounded-lg text-[13px] font-medium bg-white border border-zinc-200 text-zinc-700 hover:bg-zinc-50 transition-colors" onClick={refetch}>
            <RefreshCw size={14} />
            Reanalyze
          </button>
          {runId && (
            <a
              href={`/api/export/cleaned-csv/${runId}`}
              download
              className="inline-flex items-center gap-2 px-3 py-1.5 rounded-lg text-[13px] font-medium bg-white border border-zinc-200 text-zinc-700 hover:bg-zinc-50 transition-colors"
              title="Download cleaned CSV"
            >
              <Download size={14} />
              CSV
            </a>
          )}
          {runId && (
            <div className="flex items-center gap-1">
              <a
                href={`/api/export/report/${runId}?format=md`}
                download
                className="inline-flex items-center gap-1 px-3 py-1.5 rounded-l-lg text-[13px] font-medium bg-white border border-zinc-200 text-zinc-700 hover:bg-zinc-50 transition-colors"
                title="Download report as Markdown"
              >
                <FileText size={14} />
                MD
              </a>
              <a
                href={`/api/export/report/${runId}?format=html`}
                download
                className="inline-flex items-center gap-1 px-3 py-1.5 rounded-r-lg text-[13px] font-medium bg-white border border-l-0 border-zinc-200 text-zinc-700 hover:bg-zinc-50 transition-colors"
                title="Download report as HTML"
              >
                HTML
              </a>
            </div>
          )}
        </div>
      </div>

      {/* ─── Health Score Card ──────────────────────── */}
      {profile.health_score && (
        <div className="mb-6">
          <HealthScoreCard healthScore={profile.health_score} />
        </div>
      )}

      {/* ─── Leakage Warnings ────────────────────────── */}
      {profile.leakage_warnings && profile.leakage_warnings.length > 0 && (
        <div className="mb-6">
          <LeakageWarnings warnings={profile.leakage_warnings} />
        </div>
      )}

      {/* ─── Summary Stats Bar ──────────────────────── */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 mb-6">
        {stats.map((stat, i) => {
          const m = metricValues[stat.key];
          const Icon = stat.icon;
          const iconBg = m.hasIssue
            ? "bg-amber-50 text-amber-600"
            : stat.color === "indigo"
              ? "bg-indigo-50 text-indigo-600"
              : stat.color === "violet"
                ? "bg-violet-50 text-violet-600"
                : stat.color === "rose"
                  ? "bg-rose-50 text-rose-600"
                  : stat.color === "sky"
                    ? "bg-sky-50 text-sky-600"
                    : "bg-emerald-50 text-emerald-600";

          return (
            <motion.div
              key={stat.key}
              className="relative bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-4 hover:shadow-[0_2px_8px_rgba(0,0,0,0.06)] hover:-translate-y-[1px] transition-all duration-200 overflow-hidden"
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: i * 0.05, duration: 0.3 }}
            >
              {/* Top accent line */}
              <div
                className="absolute top-0 left-0 right-0 h-[2px] opacity-0 hover:opacity-100 transition-opacity"
                style={{
                  background: m.hasIssue
                    ? "var(--color-amber-500)"
                    : stat.color === "indigo"
                      ? "var(--color-indigo-500)"
                      : stat.color === "violet"
                        ? "var(--color-violet-500)"
                        : stat.color === "rose"
                          ? "var(--color-rose-500)"
                          : stat.color === "sky"
                            ? "var(--color-sky-500)"
                            : "var(--color-emerald-500)",
                }}
              />
              <div className="flex items-center gap-2 mb-2.5">
                <div className={`w-7 h-7 rounded-lg flex items-center justify-center ${iconBg}`}>
                  <Icon size={14} />
                </div>
                <span className="text-[11px] font-medium uppercase tracking-wider text-zinc-400">{stat.label}</span>
              </div>
              <p className="text-[22px] font-bold tracking-tight text-zinc-900 leading-none">
                {m.value}
              </p>
              {m.sub && (
                <p className="text-[11px] text-zinc-400 mt-1">{m.sub}</p>
              )}
            </motion.div>
          );
        })}
      </div>

      {/* ─── Tab Navigation ─────────────────────────── */}
      <div className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-1 mb-6 overflow-hidden">
        <div className="flex gap-0.5 p-0.5 rounded-lg bg-zinc-100/60 overflow-x-auto" role="tablist" aria-label="Dataset analysis sections">
          {availableTabs.map((tab) => (
            <button
              key={tab.key}
              className="relative flex items-center gap-1.5 px-3.5 py-2 text-[13px] font-medium whitespace-nowrap rounded-md transition-colors duration-200"
              style={{
                color: activeTab === tab.key ? "rgb(24, 24, 27)" : "rgb(113, 113, 122)",
              }}
              role="tab"
              aria-selected={activeTab === tab.key}
              aria-controls={`panel-${tab.key}`}
              id={`tab-${tab.key}`}
              onClick={() => setActiveTab(tab.key)}
            >
              {activeTab === tab.key && (
                <motion.span
                  layoutId="tab-pill"
                  className="absolute inset-0 rounded-md bg-white shadow-[0_1px_3px_rgba(0,0,0,0.08),0_1px_2px_rgba(0,0,0,0.04)]"
                  transition={{ type: "spring", stiffness: 380, damping: 30 }}
                />
              )}
              <span className="relative z-10">{tab.label}</span>
            </button>
          ))}
        </div>
      </div>

      {/* ─── Tab Content ────────────────────────────── */}
      <AnimatePresence mode="wait">
        <motion.div
          key={activeTab}
          initial={{ opacity: 0, y: 6 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -6 }}
          transition={{ duration: 0.2 }}
          role="tabpanel"
          id={`panel-${activeTab}`}
          aria-labelledby={`tab-${activeTab}`}
        >
          {activeTab === "overview" && <OverviewTab profile={profile} datasetId={id} />}
          {activeTab === "nulls" && <NullsTab profile={profile} datasetId={id} />}
          {activeTab === "duplicates" && <DuplicatesTab profile={profile} />}
          {activeTab === "outliers" && <OutliersTab profile={profile} datasetId={id} />}
          {activeTab === "correlations" && <CorrelationTab profile={profile} />}
          {activeTab === "preprocessing" && hasPreprocessing && (
            <PreprocessingTab
              cleaningPlan={cleaningPlan}
              preprocessingPlan={preprocessingPlan}
              runId={runId}
            />
          )}
          {activeTab === "insights" && (
            <div className="space-y-4">
              <div className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-4">
                <TargetSelector
                  profile={profile}
                  onRunInsights={triggerWithTarget}
                  isLoading={isLoading}
                  hasResult={featureImportance !== null}
                />
              </div>

              {featureImportance && (
                <>
                  <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
                    <div className="lg:col-span-1">
                      <MetricsCard
                        task={featureImportance.task}
                        metrics={featureImportance.metrics}
                      />
                    </div>
                    <div className="lg:col-span-2 bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-4">
                      <FeatureImportanceChart
                        importance={featureImportance.feature_importance}
                      />
                    </div>
                  </div>

                  <div className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-4">
                    <ShapSummaryPlot
                      shapValues={featureImportance.shap_values}
                      featureNames={featureImportance.feature_names}
                      expectedValue={featureImportance.shap_expected_value}
                    />
                  </div>

                  {/* Target Distribution + Class Imbalance */}
                  {id && (
                    <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                      <div className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-4">
                        <TargetDistributionChart
                          datasetId={id}
                          columnName={featureImportance.target_column}
                          dtype={profile?.dtypes[featureImportance.target_column] || "numeric"}
                        />
                      </div>
                      <div className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-4">
                        {profile?.dtypes[featureImportance.target_column] === "numeric" ? (
                          <div className="text-[13px] text-zinc-500 py-8 text-center">
                            Class imbalance chart is only available for categorical targets.
                          </div>
                        ) : (
                          <ClassImbalanceChart
                            datasetId={id}
                            columnName={featureImportance.target_column}
                          />
                        )}
                      </div>
                    </div>
                  )}
                </>
              )}

              {!featureImportance && !isLoading && (
                <motion.div
                  className="bg-white rounded-xl border border-zinc-200/80 shadow-[0_1px_2px_rgba(0,0,0,0.03)] p-8 text-center"
                  initial={{ opacity: 0, scale: 0.98 }}
                  animate={{ opacity: 1, scale: 1 }}
                >
                  <div className="mx-auto mb-3 flex items-center justify-center w-10 h-10 rounded-full bg-zinc-100">
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="rgb(161,161,170)" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                      <line x1="18" y1="20" x2="18" y2="10" /><line x1="12" y1="20" x2="12" y2="4" /><line x1="6" y1="20" x2="6" y2="14" />
                    </svg>
                  </div>
                  <p className="text-[13px] font-semibold text-zinc-900 mb-1">No insights yet</p>
                  <p className="text-[12px] text-zinc-500">
                    Select a target column above and click "Run Insights" to train a baseline model.
                  </p>
                </motion.div>
              )}
            </div>
          )}
          {activeTab === "explanation" && (
            <ExplanationPanel
              explanation={explanation}
              isLoading={isLoading && !explanation}
            />
          )}
        </motion.div>
      </AnimatePresence>
    </motion.div>
  );
}
