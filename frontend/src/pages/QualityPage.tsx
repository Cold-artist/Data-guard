import {
  Info,
  Play,
  RefreshCw,
  ShieldCheck,
  SlidersHorizontal,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ApiClientError } from "../api/client";
import { datasetsApi } from "../api/datasets";
import { qualityApi } from "../api/quality";
import {
  EmptyState,
  ErrorState,
  InlineAlert,
  LoadingState,
} from "../components/States";
import { ValidationRulesSection } from "../components/ValidationRulesSection";
import type { Dataset } from "../types/dataset";
import type { DimensionKey, QualitySummaryResponse } from "../types/quality";
import { formatDateTime } from "../utils/format";

const DIMENSION_ORDER: Array<{ key: DimensionKey; label: string }> = [
  { key: "completeness", label: "Completeness" },
  { key: "uniqueness", label: "Uniqueness" },
  { key: "validity", label: "Validity" },
  { key: "consistency", label: "Consistency" },
  { key: "timeliness", label: "Timeliness" },
];

const DEFAULT_WEIGHTS: Record<DimensionKey, number> = {
  completeness: 1,
  uniqueness: 1,
  validity: 1,
  consistency: 1,
  timeliness: 1,
};

function badgeClasses(classification: string): string {
  switch (classification) {
    case "Excellent":
      return "border-emerald-200 bg-emerald-50 text-emerald-700";
    case "Good":
      return "border-sky-200 bg-sky-50 text-sky-700";
    case "Needs Attention":
      return "border-amber-200 bg-amber-50 text-amber-700";
    default:
      return "border-rose-200 bg-rose-50 text-rose-700";
  }
}

function barColor(score: number): string {
  if (score >= 90) return "bg-emerald-500";
  if (score >= 75) return "bg-sky-500";
  if (score >= 60) return "bg-amber-500";
  return "bg-rose-500";
}

export function QualityPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [selectedId, setSelectedId] = useState<string>(
    searchParams.get("datasetId") ?? ""
  );
  const [datasetsLoading, setDatasetsLoading] = useState(true);

  const [summary, setSummary] = useState<QualitySummaryResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [activeTab, setActiveTab] = useState<"score" | "rules">("score");
  const [showConfig, setShowConfig] = useState(false);
  const [weights, setWeights] = useState<Record<DimensionKey, number>>(DEFAULT_WEIGHTS);
  const [maxAgeDays, setMaxAgeDays] = useState(90);

  useEffect(() => {
    let active = true;
    datasetsApi
      .list({ page: 1, per_page: 100 })
      .then((res) => {
        if (!active) return;
        setDatasets(res.items);
        if (!selectedId && res.items.length > 0) {
          setSelectedId(res.items[0].id);
        }
      })
      .catch((err) => {
        if (!active) return;
        setError(
          err instanceof ApiClientError ? err.message : "Failed to load datasets."
        );
      })
      .finally(() => {
        if (active) setDatasetsLoading(false);
      });
    return () => {
      active = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const loadQuality = useCallback(async (datasetId: string) => {
    if (!datasetId) return;
    setLoading(true);
    setError(null);
    try {
      const data = await qualityApi.get(datasetId);
      setSummary(data);
      if (data.assessment?.weights) {
        setWeights({ ...DEFAULT_WEIGHTS, ...data.assessment.weights });
      }
      if (data.assessment?.config?.max_age_days) {
        setMaxAgeDays(data.assessment.config.max_age_days);
      }
    } catch (err) {
      setError(
        err instanceof ApiClientError
          ? err.message
          : "Failed to load quality assessment."
      );
      setSummary(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (selectedId) {
      loadQuality(selectedId);
    }
  }, [selectedId, loadQuality]);

  const handleSelectDataset = (id: string) => {
    setSelectedId(id);
    setSearchParams(id ? { datasetId: id } : {});
  };

  const handleRun = async () => {
    if (!selectedId) return;
    setRunning(true);
    setError(null);
    try {
      const data = await qualityApi.run(selectedId, {
        weights,
        max_age_days: maxAgeDays,
      });
      setSummary(data);
    } catch (err) {
      setError(
        err instanceof ApiClientError
          ? err.message
          : "Failed to run quality assessment."
      );
    } finally {
      setRunning(false);
    }
  };

  const assessment = summary?.assessment ?? null;
  const activeDatasetColumns =
    datasets.find((d) => d.id === selectedId)?.latest_version?.columns.map((c) => c.name) ??
    [];
  const chartData = assessment
    ? DIMENSION_ORDER.filter((d) => assessment.dimensions[d.key]?.available).map(
        (d) => ({
          dimension: d.label,
          score: assessment.dimensions[d.key].score ?? 0,
        })
      )
    : [];

  const historyData = summary?.history
    ? [...summary.history].reverse().map((h, i) => ({
        run: `#${i + 1}`,
        score: h.overall_score,
        date: formatDateTime(h.created_at),
      }))
    : [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Data Quality</h1>
          <p className="text-sm text-slate-500">
            Five-dimension quality scoring. Unavailable dimensions are excluded, never scored 100.
          </p>
        </div>

        {datasets.length > 0 && (
          <div className="flex flex-wrap items-center gap-2">
            <select
              value={selectedId}
              onChange={(e) => handleSelectDataset(e.target.value)}
              aria-label="Select dataset for quality scoring"
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
            >
              {datasets.map((ds) => (
                <option key={ds.id} value={ds.id}>
                  {ds.name}
                </option>
              ))}
            </select>
            <button
              type="button"
              onClick={() => setShowConfig((v) => !v)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              <SlidersHorizontal className="h-4 w-4" />
              Weights
            </button>
            <button
              type="button"
              onClick={handleRun}
              disabled={running || !selectedId}
              className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
            >
              {assessment ? (
                <RefreshCw className={`h-4 w-4 ${running ? "animate-spin" : ""}`} />
              ) : (
                <Play className="h-4 w-4" />
              )}
              {running ? "Scoring..." : assessment ? "Re-run score" : "Run assessment"}
            </button>
          </div>
        )}
      </div>

      {/* Configurable Weights Panel */}
      {showConfig && datasets.length > 0 && (
        <section className="rounded-xl border border-slate-200 bg-white p-5 space-y-4">
          <div>
            <h2 className="text-sm font-semibold text-slate-900">
              Scoring Weights &amp; Timeliness Window
            </h2>
            <p className="text-xs text-slate-500">
              Adjust relative weights for each dimension, then click Run/Re-run score.
            </p>
          </div>
          <div className="grid gap-3 sm:grid-cols-3 lg:grid-cols-6">
            {DIMENSION_ORDER.map(({ key, label }) => (
              <div key={key}>
                <label
                  htmlFor={`weight-${key}`}
                  className="mb-1 block text-xs font-medium text-slate-600"
                >
                  {label}
                </label>
                <input
                  id={`weight-${key}`}
                  type="number"
                  min={0}
                  max={100}
                  step={0.5}
                  value={weights[key]}
                  onChange={(e) =>
                    setWeights((prev) => ({
                      ...prev,
                      [key]: Math.max(0, Number(e.target.value) || 0),
                    }))
                  }
                  className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm"
                />
              </div>
            ))}
            <div>
              <label
                htmlFor="max-age-days"
                className="mb-1 block text-xs font-medium text-slate-600"
              >
                Max age (days)
              </label>
              <input
                id="max-age-days"
                type="number"
                min={1}
                max={3650}
                value={maxAgeDays}
                onChange={(e) =>
                  setMaxAgeDays(Math.max(1, Number(e.target.value) || 90))
                }
                className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm"
              />
            </div>
          </div>
        </section>
      )}

      {error && <ErrorState message={error} onRetry={() => loadQuality(selectedId)} />}

      {datasets.length > 0 && (
        <div className="flex gap-1 border-b border-slate-200">
          <button
            type="button"
            onClick={() => setActiveTab("score")}
            className={`border-b-2 px-4 py-2 text-sm font-medium transition-colors ${
              activeTab === "score"
                ? "border-indigo-600 text-indigo-700"
                : "border-transparent text-slate-500 hover:text-slate-800"
            }`}
          >
            Quality Score
          </button>
          <button
            type="button"
            onClick={() => setActiveTab("rules")}
            className={`border-b-2 px-4 py-2 text-sm font-medium transition-colors ${
              activeTab === "rules"
                ? "border-indigo-600 text-indigo-700"
                : "border-transparent text-slate-500 hover:text-slate-800"
            }`}
          >
            Validation Rules
          </button>
        </div>
      )}

      {activeTab === "rules" && selectedId ? (
        <ValidationRulesSection
          datasetId={selectedId}
          columns={activeDatasetColumns}
        />
      ) : datasetsLoading ? (
        <LoadingState label="Loading datasets..." />
      ) : datasets.length === 0 ? (
        <EmptyState
          icon={<ShieldCheck className="h-5 w-5" />}
          title="No datasets available"
          description="Upload a CSV, XLSX, or JSON dataset first to evaluate its data quality."
          action={
            <Link
              to="/datasets"
              className="inline-flex items-center rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
            >
              Go to Datasets
            </Link>
          }
        />
      ) : loading ? (
        <LoadingState label="Loading quality assessment..." />
      ) : !assessment ? (
        <EmptyState
          icon={<ShieldCheck className="h-5 w-5" />}
          title="No quality assessment yet"
          description="Run a quality assessment to evaluate Completeness, Uniqueness, Validity, Consistency, and Timeliness."
          action={
            <button
              type="button"
              onClick={handleRun}
              disabled={running}
              className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
            >
              <Play className="h-4 w-4" />
              {running ? "Scoring..." : "Run assessment"}
            </button>
          }
        />
      ) : (
        <>
          {/* Overall Score Header */}
          <section className="rounded-xl border border-slate-200 bg-white p-6">
            <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                  Overall Quality Score
                </p>
                <div className="mt-1 flex items-baseline gap-3">
                  <span className="text-4xl font-bold tabular-nums text-slate-900">
                    {assessment.overall_score.toFixed(1)}
                  </span>
                  <span className="text-sm text-slate-400">/ 100</span>
                  <span
                    className={`rounded-full border px-3 py-0.5 text-xs font-semibold ${badgeClasses(
                      assessment.classification
                    )}`}
                  >
                    {assessment.classification}
                  </span>
                </div>
                <p className="mt-2 text-xs text-slate-500">
                  Weighted average of {assessment.available_dimensions_count} of 5 available dimensions ·
                  Assessed {formatDateTime(assessment.created_at)}
                </p>
              </div>
              <div className="max-w-sm rounded-lg border border-sky-200 bg-sky-50 px-3.5 py-2.5 text-xs text-sky-800 flex gap-2">
                <Info className="h-4 w-4 shrink-0 mt-0.5" />
                <span>
                  {assessment.config.accuracy_note ??
                    "Accuracy is not scored because no trusted external reference dataset is provided."}
                </span>
              </div>
            </div>
          </section>

          {/* 5 Dimension Cards */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
            {DIMENSION_ORDER.map(({ key, label }) => {
              const dim = assessment.dimensions[key];
              const isAvailable = dim?.available && dim.score !== null;
              return (
                <div
                  key={key}
                  className={`rounded-xl border p-4 ${
                    isAvailable
                      ? "border-slate-200 bg-white"
                      : "border-dashed border-slate-300 bg-slate-50"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <p className="text-xs font-semibold uppercase text-slate-500">
                      {label}
                    </p>
                    <span className="text-[11px] text-slate-400">
                      w={assessment.weights[key] ?? 1}
                    </span>
                  </div>
                  {isAvailable ? (
                    <>
                      <p className="mt-2 text-2xl font-bold tabular-nums text-slate-900">
                        {dim.score!.toFixed(1)}%
                      </p>
                      <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-slate-100">
                        <div
                          className={`h-full rounded-full ${barColor(dim.score!)}`}
                          style={{ width: `${Math.min(100, Math.max(0, dim.score!))}%` }}
                        />
                      </div>
                    </>
                  ) : (
                    <p className="mt-2 inline-flex rounded-md bg-slate-200 px-2 py-0.5 text-xs font-semibold text-slate-600">
                      Unavailable
                    </p>
                  )}
                  <p className="mt-2 text-xs text-slate-500">{dim?.reason}</p>
                </div>
              );
            })}
          </div>

          {/* Charts */}
          <div className="grid gap-6 lg:grid-cols-2">
            <section className="rounded-xl border border-slate-200 bg-white p-5">
              <h2 className="mb-3 text-base font-semibold text-slate-900">
                Dimension Breakdown
              </h2>
              <div className="h-56 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="dimension" tick={{ fontSize: 11 }} />
                    <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="score" fill="#4f46e5" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </section>

            <section className="rounded-xl border border-slate-200 bg-white p-5">
              <h2 className="mb-3 text-base font-semibold text-slate-900">
                Assessment History
              </h2>
              {historyData.length < 2 ? (
                <InlineAlert
                  variant="info"
                  message="Run another assessment (e.g., with updated weights) to track score trends over time."
                />
              ) : (
                <div className="h-56 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={historyData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="run" tick={{ fontSize: 11 }} />
                      <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Line
                        type="monotone"
                        dataKey="score"
                        stroke="#4f46e5"
                        strokeWidth={2}
                        dot={{ r: 4 }}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              )}
            </section>
          </div>
        </>
      )}
    </div>
  );
}
