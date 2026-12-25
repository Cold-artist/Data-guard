import { Activity, Info, Play } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { anomaliesApi } from "../api/anomalies";
import { ApiClientError } from "../api/client";
import { datasetsApi } from "../api/datasets";
import {
  EmptyState,
  ErrorState,
  InlineAlert,
  LoadingState,
} from "../components/States";
import type {
  AnomalyItem,
  AnomalyMethod,
  AnomalySummary,
  FeedbackLabel,
  MlDiagnostics,
  SkippedColumnNotice,
} from "../types/anomaly";
import type { Dataset, PaginationMeta } from "../types/dataset";

const SEVERITY_BADGE: Record<string, string> = {
  Critical: "border-rose-200 bg-rose-100 text-rose-800",
  High: "border-orange-200 bg-orange-100 text-orange-800",
  Medium: "border-amber-200 bg-amber-100 text-amber-800",
  Low: "border-slate-200 bg-slate-100 text-slate-700",
};

export function AnomaliesPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [selectedId, setSelectedId] = useState<string>(
    searchParams.get("datasetId") ?? ""
  );
  const [datasetsLoading, setDatasetsLoading] = useState(true);

  const [useIqr, setUseIqr] = useState(true);
  const [useZscore, setUseZscore] = useState(true);
  const [useIsoForest, setUseIsoForest] = useState(false);
  const [useCategorical, setUseCategorical] = useState(false);
  const [iqrMultiplier, setIqrMultiplier] = useState(1.5);
  const [zThreshold, setZThreshold] = useState(3.0);
  const [contamination, setContamination] = useState(0.05);
  const [includeCatFeatures, setIncludeCatFeatures] = useState(false);
  const [rareThresholdPct, setRareThresholdPct] = useState(2.0);

  const [items, setItems] = useState<AnomalyItem[]>([]);
  const [summary, setSummary] = useState<AnomalySummary | null>(null);
  const [meta, setMeta] = useState<PaginationMeta | null>(null);
  const [skipped, setSkipped] = useState<SkippedColumnNotice[]>([]);
  const [mlDiagnostics, setMlDiagnostics] = useState<MlDiagnostics | null>(null);
  const [methodFilter, setMethodFilter] = useState("");
  const [severityFilter, setSeverityFilter] = useState("");
  const [page, setPage] = useState(1);

  const [loading, setLoading] = useState(false);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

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

  const loadAnomalies = useCallback(async () => {
    if (!selectedId) return;
    setLoading(true);
    setError(null);
    try {
      const res = await anomaliesApi.list(selectedId, {
        page,
        per_page: 20,
        method: methodFilter || undefined,
        severity: severityFilter || undefined,
      });
      setItems(res.items);
      setSummary(res.summary);
      setMeta(res.meta);
    } catch (err) {
      setError(
        err instanceof ApiClientError
          ? err.message
          : "Failed to load anomaly results."
      );
    } finally {
      setLoading(false);
    }
  }, [selectedId, page, methodFilter, severityFilter]);

  useEffect(() => {
    if (selectedId) {
      loadAnomalies();
    }
  }, [selectedId, loadAnomalies]);

  const handleSelectDataset = (id: string) => {
    setSelectedId(id);
    setPage(1);
    setSkipped([]);
    setMlDiagnostics(null);
    setSearchParams(id ? { datasetId: id } : {});
  };

  const handleRunDetection = async () => {
    if (!selectedId) return;
    const methods: AnomalyMethod[] = [];
    if (useIqr) methods.push("iqr");
    if (useZscore) methods.push("zscore");
    if (useIsoForest) methods.push("isoforest");
    if (useCategorical) methods.push("categorical");
    if (methods.length === 0) {
      setError("Select at least one detection method.");
      return;
    }

    setRunning(true);
    setError(null);
    try {
      const run = await anomaliesApi.run(selectedId, {
        methods,
        iqr_multiplier: iqrMultiplier,
        z_threshold: zThreshold,
        contamination,
        include_categorical_features: includeCatFeatures,
        rare_threshold: rareThresholdPct / 100,
      });
      setSkipped(run.skipped);
      setMlDiagnostics(run.ml_diagnostics ?? null);
      setPage(1);
      await loadAnomalies();
    } catch (err) {
      setError(
        err instanceof ApiClientError
          ? err.message
          : "Anomaly detection failed."
      );
    } finally {
      setRunning(false);
    }
  };

  const handleFeedback = async (anomalyId: string, label: FeedbackLabel) => {
    setError(null);
    try {
      await anomaliesApi.submitFeedback(anomalyId, label);
      await loadAnomalies();
    } catch (err) {
      setError(
        err instanceof ApiClientError ? err.message : "Failed to save feedback."
      );
    }
  };

  const severityChartData = summary
    ? ["Critical", "High", "Medium", "Low"].map((sev) => ({
        severity: sev,
        count: summary.by_severity[sev] ?? 0,
      }))
    : [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            Anomaly Detection
          </h1>
          <p className="text-sm text-slate-500">
            Statistical (IQR, Z-Score), ML (Isolation Forest), and categorical rare-value detection.
          </p>
        </div>

        {datasets.length > 0 && (
          <select
            value={selectedId}
            onChange={(e) => handleSelectDataset(e.target.value)}
            aria-label="Select dataset for anomaly detection"
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
          >
            {datasets.map((ds) => (
              <option key={ds.id} value={ds.id}>
                {ds.name}
              </option>
            ))}
          </select>
        )}
      </div>

      <div className="flex items-start gap-2 rounded-lg border border-sky-200 bg-sky-50 px-4 py-2.5 text-xs text-sky-800">
        <Info className="mt-0.5 h-4 w-4 shrink-0" />
        <span>
          Statistical outliers are unusual numerical values relative to the column distribution — they are{" "}
          <strong>not</strong> automatically confirmed data quality violations. Review each explanation alongside business rules.
        </span>
      </div>

      {datasetsLoading ? (
        <LoadingState label="Loading datasets..." />
      ) : datasets.length === 0 ? (
        <EmptyState
          icon={<Activity className="h-5 w-5" />}
          title="No datasets available"
          description="Upload a dataset with numeric columns first to run IQR and Z-Score anomaly detection."
          action={
            <Link
              to="/datasets"
              className="inline-flex items-center rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
            >
              Go to Datasets
            </Link>
          }
        />
      ) : (
        <>
          {/* Detection Controls */}
          <section className="rounded-xl border border-slate-200 bg-white p-5">
            <div className="flex flex-wrap items-end gap-5">
              <div className="flex flex-wrap items-center gap-4">
                <label className="inline-flex items-center gap-2 text-sm text-slate-700">
                  <input
                    type="checkbox"
                    checked={useIqr}
                    onChange={(e) => setUseIqr(e.target.checked)}
                    className="rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
                  />
                  IQR
                </label>
                <label className="inline-flex items-center gap-2 text-sm text-slate-700">
                  <input
                    type="checkbox"
                    checked={useZscore}
                    onChange={(e) => setUseZscore(e.target.checked)}
                    className="rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
                  />
                  Z-Score
                </label>
                <label className="inline-flex items-center gap-2 text-sm text-slate-700">
                  <input
                    type="checkbox"
                    checked={useIsoForest}
                    onChange={(e) => setUseIsoForest(e.target.checked)}
                    className="rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
                  />
                  Isolation Forest (ML)
                </label>
                <label className="inline-flex items-center gap-2 text-sm text-slate-700">
                  <input
                    type="checkbox"
                    checked={useCategorical}
                    onChange={(e) => setUseCategorical(e.target.checked)}
                    className="rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
                  />
                  Categorical (Rare)
                </label>
              </div>

              <div>
                <label
                  htmlFor="iqr-mult"
                  className="mb-1 block text-xs font-medium text-slate-600"
                >
                  IQR multiplier
                </label>
                <input
                  id="iqr-mult"
                  type="number"
                  min={1}
                  max={5}
                  step={0.1}
                  value={iqrMultiplier}
                  onChange={(e) => setIqrMultiplier(Number(e.target.value) || 1.5)}
                  className="w-28 rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm"
                />
              </div>

              <div>
                <label
                  htmlFor="z-thresh"
                  className="mb-1 block text-xs font-medium text-slate-600"
                >
                  Z-Score threshold (|z| &gt;)
                </label>
                <input
                  id="z-thresh"
                  type="number"
                  min={1.5}
                  max={6}
                  step={0.1}
                  value={zThreshold}
                  onChange={(e) => setZThreshold(Number(e.target.value) || 3.0)}
                  className="w-28 rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm"
                />
              </div>

              {useIsoForest && (
                <>
                  <div>
                    <label
                      htmlFor="iso-contam"
                      className="mb-1 block text-xs font-medium text-slate-600"
                    >
                      Contamination
                    </label>
                    <input
                      id="iso-contam"
                      type="number"
                      min={0.005}
                      max={0.25}
                      step={0.005}
                      value={contamination}
                      onChange={(e) => setContamination(Number(e.target.value) || 0.05)}
                      className="w-28 rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm"
                    />
                  </div>
                  <label className="inline-flex items-center gap-2 pb-1.5 text-xs text-slate-700">
                    <input
                      type="checkbox"
                      checked={includeCatFeatures}
                      onChange={(e) => setIncludeCatFeatures(e.target.checked)}
                      className="rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
                    />
                    Encode categorical features
                  </label>
                </>
              )}

              {useCategorical && (
                <div>
                  <label
                    htmlFor="rare-pct"
                    className="mb-1 block text-xs font-medium text-slate-600"
                  >
                    Rare threshold (%)
                  </label>
                  <input
                    id="rare-pct"
                    type="number"
                    min={0.5}
                    max={10}
                    step={0.5}
                    value={rareThresholdPct}
                    onChange={(e) => setRareThresholdPct(Number(e.target.value) || 2.0)}
                    className="w-24 rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm"
                  />
                </div>
              )}

              <button
                type="button"
                onClick={handleRunDetection}
                disabled={running}
                className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
              >
                <Play className="h-4 w-4" />
                {running ? "Detecting..." : "Run detection"}
              </button>
            </div>
          </section>

          {error && <ErrorState message={error} onRetry={loadAnomalies} />}

          {skipped.length > 0 && (
            <InlineAlert
              variant="info"
              message={`Skipped/notes: ${skipped
                .map((s) => `${s.column} (${s.method}): ${s.reason}`)
                .join(" · ")}`}
            />
          )}

          {mlDiagnostics && !mlDiagnostics.skipped_reason && (
            <section className="rounded-xl border border-indigo-200 bg-indigo-50/50 p-4 text-xs text-slate-700 space-y-1.5">
              <p className="font-semibold text-indigo-900">
                Isolation Forest Diagnostics
              </p>
              <p>
                Sample size: <strong>{mlDiagnostics.sample_size}</strong> · Contamination:{" "}
                <strong>{mlDiagnostics.contamination}</strong> · Expected/Flagged:{" "}
                <strong>{mlDiagnostics.expected_flagged}</strong> /{" "}
                <strong>{mlDiagnostics.actual_flagged}</strong>
              </p>
              <p>
                Features used:{" "}
                <span className="font-mono">
                  {[
                    ...mlDiagnostics.numeric_features,
                    ...mlDiagnostics.categorical_features,
                  ].join(", ") || "none"}
                </span>{" "}
                · Preprocessing: {mlDiagnostics.preprocessing.join(", ")}
              </p>
            </section>
          )}

          {/* Summary KPIs */}
          {summary && (
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <div className="rounded-xl border border-slate-200 bg-white p-4">
                <p className="text-xs font-medium uppercase text-slate-500">Total Outliers</p>
                <p className="mt-1 text-2xl font-bold tabular-nums text-slate-900">
                  {summary.total.toLocaleString()}
                </p>
              </div>
              <div className="rounded-xl border border-slate-200 bg-white p-4">
                <p className="text-xs font-medium uppercase text-slate-500">IQR Detections</p>
                <p className="mt-1 text-2xl font-bold tabular-nums text-slate-900">
                  {(summary.by_method.iqr ?? 0).toLocaleString()}
                </p>
              </div>
              <div className="rounded-xl border border-slate-200 bg-white p-4">
                <p className="text-xs font-medium uppercase text-slate-500">Z-Score Detections</p>
                <p className="mt-1 text-2xl font-bold tabular-nums text-slate-900">
                  {(summary.by_method.zscore ?? 0).toLocaleString()}
                </p>
              </div>
              <div className="rounded-xl border border-slate-200 bg-white p-4">
                <p className="text-xs font-medium uppercase text-slate-500">ML / Categorical</p>
                <p className="mt-1 text-2xl font-bold tabular-nums text-slate-900">
                  {((summary.by_method.isoforest ?? 0) + (summary.by_method.categorical ?? 0)).toLocaleString()}
                </p>
                <p className="text-xs text-slate-500">
                  {summary.by_method.isoforest ?? 0} IF · {summary.by_method.categorical ?? 0} Cat
                </p>
              </div>
            </div>
          )}

          {/* Charts */}
          {summary && summary.total > 0 && (
            <div className="grid gap-6 lg:grid-cols-2">
              <section className="rounded-xl border border-slate-200 bg-white p-5">
                <h2 className="mb-3 text-base font-semibold text-slate-900">
                  Outliers by Column
                </h2>
                <div className="h-52 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={summary.by_column}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="column" tick={{ fontSize: 11 }} />
                      <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Bar dataKey="count" fill="#4f46e5" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </section>

              <section className="rounded-xl border border-slate-200 bg-white p-5">
                <h2 className="mb-3 text-base font-semibold text-slate-900">
                  Severity Distribution
                </h2>
                <div className="h-52 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={severityChartData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="severity" tick={{ fontSize: 11 }} />
                      <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Bar dataKey="count" fill="#f97316" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </section>
            </div>
          )}

          {summary?.feedback_summary && summary.total > 0 && (
            <div className="flex flex-wrap items-center gap-3 rounded-lg border border-slate-200 bg-white px-4 py-2 text-xs text-slate-600">
              <span className="font-semibold text-slate-800">Feedback:</span>
              <span>TP: {summary.feedback_summary.true_positive}</span>
              <span>FP: {summary.feedback_summary.false_positive}</span>
              <span>Investigating: {summary.feedback_summary.needs_investigation}</span>
              <span>Unreviewed: {summary.feedback_summary.unreviewed}</span>
              {summary.feedback_summary.false_positive_rate !== null && (
                <span className="ml-auto font-medium text-slate-800">
                  FP Rate: {summary.feedback_summary.false_positive_rate}%
                </span>
              )}
            </div>
          )}

          {/* Filters */}
          <div className="flex flex-wrap gap-3">
            <select
              value={methodFilter}
              onChange={(e) => {
                setMethodFilter(e.target.value);
                setPage(1);
              }}
              aria-label="Filter by method"
              className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm"
            >
              <option value="">All methods</option>
              <option value="iqr">IQR</option>
              <option value="zscore">Z-Score</option>
              <option value="isoforest">Isolation Forest</option>
              <option value="categorical">Categorical</option>
            </select>
            <select
              value={severityFilter}
              onChange={(e) => {
                setSeverityFilter(e.target.value);
                setPage(1);
              }}
              aria-label="Filter by severity"
              className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm"
            >
              <option value="">All severities</option>
              <option value="Critical">Critical</option>
              <option value="High">High</option>
              <option value="Medium">Medium</option>
              <option value="Low">Low</option>
            </select>
          </div>

          {loading ? (
            <LoadingState label="Loading anomaly results..." />
          ) : items.length === 0 ? (
            <EmptyState
              icon={<Activity className="h-5 w-5" />}
              title="No statistical anomalies detected"
              description="Click 'Run detection' above or adjust your filters / thresholds."
            />
          ) : (
            <section className="overflow-hidden rounded-xl border border-slate-200 bg-white">
              <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-slate-200 text-sm">
                  <thead className="bg-slate-50 text-left text-xs font-semibold uppercase text-slate-500">
                    <tr>
                      <th className="px-4 py-2.5">Row</th>
                      <th className="px-4 py-2.5">Column</th>
                      <th className="px-4 py-2.5">Value</th>
                      <th className="px-4 py-2.5">Method</th>
                      <th className="px-4 py-2.5">Score</th>
                      <th className="px-4 py-2.5">Severity</th>
                      <th className="px-4 py-2.5">Explanation</th>
                      <th className="px-4 py-2.5">Feedback</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {items.map((item) => (
                      <tr key={item.id} className="align-top hover:bg-slate-50/70">
                        <td className="px-4 py-3 tabular-nums text-slate-600">
                          {item.row_ref ?? "—"}
                        </td>
                        <td className="px-4 py-3 font-medium text-slate-900">
                          {item.column_name}
                        </td>
                        <td className="px-4 py-3 font-mono text-xs text-slate-800">
                          {item.detected_value ?? "—"}
                        </td>
                        <td className="px-4 py-3">
                          <span className="rounded bg-slate-100 px-2 py-0.5 text-xs font-medium uppercase text-slate-700">
                            {item.method}
                          </span>
                        </td>
                        <td className="px-4 py-3 tabular-nums text-slate-700">
                          {item.score !== null ? item.score.toFixed(2) : "—"}
                        </td>
                        <td className="px-4 py-3">
                          <span
                            className={`rounded-full border px-2 py-0.5 text-xs font-semibold ${
                              SEVERITY_BADGE[item.severity] ?? SEVERITY_BADGE.Low
                            }`}
                          >
                            {item.severity}
                          </span>
                        </td>
                        <td className="px-4 py-3 text-xs text-slate-600 max-w-md">
                          {item.explanation}
                        </td>
                        <td className="px-4 py-3 whitespace-nowrap">
                          <div className="flex gap-1">
                            {(
                              [
                                { label: "true_positive", short: "TP", active: "bg-emerald-600 text-white" },
                                { label: "false_positive", short: "FP", active: "bg-slate-700 text-white" },
                                { label: "needs_investigation", short: "?", active: "bg-amber-500 text-white" },
                              ] as const
                            ).map((btn) => {
                              const isSelected = item.feedback?.label === btn.label;
                              return (
                                <button
                                  key={btn.label}
                                  type="button"
                                  title={btn.label.replace("_", " ")}
                                  onClick={() => handleFeedback(item.id, btn.label)}
                                  className={`rounded px-2 py-0.5 text-[11px] font-semibold transition-colors ${
                                    isSelected
                                      ? btn.active
                                      : "bg-slate-100 text-slate-600 hover:bg-slate-200"
                                  }`}
                                >
                                  {btn.short}
                                </button>
                              );
                            })}
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {meta && meta.total_pages > 1 && (
                <div className="flex items-center justify-between border-t border-slate-200 px-4 py-3 text-xs text-slate-600">
                  <span>
                    Page {meta.page} of {meta.total_pages} ({meta.total} total)
                  </span>
                  <div className="flex gap-2">
                    <button
                      type="button"
                      disabled={meta.page <= 1}
                      onClick={() => setPage((p) => Math.max(1, p - 1))}
                      className="rounded-md border border-slate-300 px-2.5 py-1 hover:bg-slate-50 disabled:opacity-40"
                    >
                      Previous
                    </button>
                    <button
                      type="button"
                      disabled={meta.page >= meta.total_pages}
                      onClick={() => setPage((p) => p + 1)}
                      className="rounded-md border border-slate-300 px-2.5 py-1 hover:bg-slate-50 disabled:opacity-40"
                    >
                      Next
                    </button>
                  </div>
                </div>
              )}
            </section>
          )}
        </>
      )}
    </div>
  );
}
