import { GitCompareArrows, Play } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ApiClientError } from "../api/client";
import { datasetsApi } from "../api/datasets";
import { driftApi } from "../api/drift";
import {
  EmptyState,
  ErrorState,
  InlineAlert,
  LoadingState,
} from "../components/States";
import type { Dataset } from "../types/dataset";
import type { DriftAssessment } from "../types/drift";
import { formatDateTime } from "../utils/format";

function statusBadge(status: string): string {
  switch (status) {
    case "No Drift":
      return "border-emerald-200 bg-emerald-50 text-emerald-700";
    case "Moderate Drift":
      return "border-amber-200 bg-amber-50 text-amber-700";
    case "Significant Drift":
    case "Type Mismatch":
      return "border-rose-200 bg-rose-50 text-rose-700";
    default:
      return "border-slate-200 bg-slate-100 text-slate-600";
  }
}

export function DriftPage() {
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [refId, setRefId] = useState("");
  const [currId, setCurrId] = useState("");
  const [loading, setLoading] = useState(true);
  const [comparing, setComparing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [assessment, setAssessment] = useState<DriftAssessment | null>(null);
  const [history, setHistory] = useState<DriftAssessment[]>([]);
  const [selectedColName, setSelectedColName] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    Promise.all([
      datasetsApi.list({ page: 1, per_page: 100 }),
      driftApi.history(),
    ])
      .then(([dsRes, histRes]) => {
        if (!active) return;
        setDatasets(dsRes.items);
        if (dsRes.items.length >= 1) setRefId(dsRes.items[0].id);
        if (dsRes.items.length >= 2) setCurrId(dsRes.items[1].id);
        else if (dsRes.items.length === 1) setCurrId(dsRes.items[0].id);

        setHistory(histRes.items);
        if (histRes.items.length > 0) {
          setAssessment(histRes.items[0]);
          setSelectedColName(histRes.items[0].columns[0]?.column ?? null);
        }
      })
      .catch((err) => {
        if (!active) return;
        setError(
          err instanceof ApiClientError ? err.message : "Failed to load drift data."
        );
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const handleCompare = async () => {
    if (!refId || !currId) return;
    setComparing(true);
    setError(null);
    try {
      const { assessment: res } = await driftApi.compare({
        reference_dataset_id: refId,
        current_dataset_id: currId,
      });
      setAssessment(res);
      setSelectedColName(res.columns[0]?.column ?? null);
      const histRes = await driftApi.history();
      setHistory(histRes.items);
    } catch (err) {
      setError(
        err instanceof ApiClientError ? err.message : "Drift comparison failed."
      );
    } finally {
      setComparing(false);
    }
  };

  const selectedCol =
    assessment?.columns.find((c) => c.column === selectedColName) ??
    assessment?.columns[0] ??
    null;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">
          Drift &amp; Schema Monitoring
        </h1>
        <p className="text-sm text-slate-500">
          Compare a reference and current dataset for schema changes and distribution drift (PSI, KS, Chi-Square, JS Divergence).
        </p>
      </div>

      {loading ? (
        <LoadingState label="Loading datasets..." />
      ) : datasets.length === 0 ? (
        <EmptyState
          icon={<GitCompareArrows className="h-5 w-5" />}
          title="No datasets available"
          description="Upload at least two datasets (or two snapshots) to compare schemas and feature distributions."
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
          <section className="rounded-xl border border-slate-200 bg-white p-5">
            <div className="flex flex-wrap items-end gap-4">
              <div className="min-w-[200px] flex-1">
                <label
                  htmlFor="drift-ref"
                  className="mb-1 block text-xs font-medium text-slate-600"
                >
                  Reference dataset (baseline)
                </label>
                <select
                  id="drift-ref"
                  value={refId}
                  onChange={(e) => setRefId(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                >
                  {datasets.map((ds) => (
                    <option key={ds.id} value={ds.id}>
                      {ds.name}
                    </option>
                  ))}
                </select>
              </div>

              <div className="min-w-[200px] flex-1">
                <label
                  htmlFor="drift-curr"
                  className="mb-1 block text-xs font-medium text-slate-600"
                >
                  Current dataset (target)
                </label>
                <select
                  id="drift-curr"
                  value={currId}
                  onChange={(e) => setCurrId(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
                >
                  {datasets.map((ds) => (
                    <option key={ds.id} value={ds.id}>
                      {ds.name}
                    </option>
                  ))}
                </select>
              </div>

              <button
                type="button"
                onClick={handleCompare}
                disabled={comparing || !refId || !currId}
                className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
              >
                <Play className="h-4 w-4" />
                {comparing ? "Comparing..." : "Compare drift"}
              </button>
            </div>
          </section>

          {error && <ErrorState message={error} onRetry={handleCompare} />}

          {!assessment ? (
            <EmptyState
              icon={<GitCompareArrows className="h-5 w-5" />}
              title="No drift comparison run yet"
              description="Select a reference and current dataset above and click Compare drift."
            />
          ) : (
            <>
              {/* Overall Status + KPIs */}
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                <div className="rounded-xl border border-slate-200 bg-white p-4">
                  <p className="text-xs font-medium uppercase text-slate-500">Overall Status</p>
                  <span
                    className={`mt-2 inline-flex rounded-full border px-3 py-0.5 text-xs font-semibold ${statusBadge(
                      assessment.overall_status
                    )}`}
                  >
                    {assessment.overall_status}
                  </span>
                </div>
                <div className="rounded-xl border border-slate-200 bg-white p-4">
                  <p className="text-xs font-medium uppercase text-slate-500">Columns Evaluated</p>
                  <p className="mt-1 text-2xl font-bold tabular-nums text-slate-900">
                    {assessment.evaluated_columns_count}
                  </p>
                </div>
                <div className="rounded-xl border border-slate-200 bg-white p-4">
                  <p className="text-xs font-medium uppercase text-slate-500">Drifted Columns</p>
                  <p className="mt-1 text-2xl font-bold tabular-nums text-slate-900">
                    {assessment.drifted_columns_count}
                  </p>
                </div>
                <div className="rounded-xl border border-slate-200 bg-white p-4">
                  <p className="text-xs font-medium uppercase text-slate-500">Schema Changes</p>
                  <p className="mt-1 text-sm font-semibold text-slate-900">
                    {assessment.schema_diff.has_changes
                      ? assessment.schema_diff.has_breaking_changes
                        ? "Breaking Changes"
                        : "Non-Breaking Changes"
                      : "None"}
                  </p>
                  <p className="text-xs text-slate-500">{assessment.schema_diff.summary}</p>
                </div>
              </div>

              {/* Schema Changes Details */}
              <section className="rounded-xl border border-slate-200 bg-white p-5 space-y-3">
                <h2 className="text-base font-semibold text-slate-900">
                  Schema Comparison
                </h2>
                {!assessment.schema_diff.has_changes ? (
                  <InlineAlert
                    variant="success"
                    message="Schemas match with no added/removed columns, type changes, or significant nullability shifts."
                  />
                ) : (
                  <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4 text-xs">
                    <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                      <p className="font-semibold uppercase text-slate-500">Added Columns</p>
                      <p className="mt-1 text-slate-800">
                        {assessment.schema_diff.added_columns.length > 0
                          ? assessment.schema_diff.added_columns
                              .map((c) => `${c.name} (${c.inferred_type})`)
                              .join(", ")
                          : "None"}
                      </p>
                    </div>
                    <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                      <p className="font-semibold uppercase text-slate-500">Removed Columns</p>
                      <p className="mt-1 text-slate-800">
                        {assessment.schema_diff.removed_columns.length > 0
                          ? assessment.schema_diff.removed_columns
                              .map((c) => `${c.name} (${c.inferred_type})`)
                              .join(", ")
                          : "None"}
                      </p>
                    </div>
                    <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                      <p className="font-semibold uppercase text-slate-500">Type Changes</p>
                      <p className="mt-1 text-slate-800">
                        {assessment.schema_diff.type_changes.length > 0
                          ? assessment.schema_diff.type_changes
                              .map((t) => `${t.column}: ${t.from_type} → ${t.to_type}`)
                              .join(", ")
                          : "None"}
                      </p>
                    </div>
                    <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                      <p className="font-semibold uppercase text-slate-500">Nullability Shifts</p>
                      <p className="mt-1 text-slate-800">
                        {assessment.schema_diff.nullability_shifts.length > 0
                          ? assessment.schema_diff.nullability_shifts
                              .map((n) => `${n.column}: ${n.from_pct}% → ${n.to_pct}%`)
                              .join(", ")
                          : "None"}
                      </p>
                    </div>
                  </div>
                )}
              </section>

              {/* Feature Drift Table */}
              <section className="overflow-hidden rounded-xl border border-slate-200 bg-white">
                <div className="border-b border-slate-200 px-5 py-3">
                  <h2 className="text-base font-semibold text-slate-900">
                    Distribution Drift by Column
                  </h2>
                  <p className="text-xs text-slate-500">
                    Click any column row to compare reference vs current distributions.
                  </p>
                </div>
                <div className="overflow-x-auto">
                  <table className="min-w-full divide-y divide-slate-200 text-sm">
                    <thead className="bg-slate-50 text-left text-xs font-semibold uppercase text-slate-500">
                      <tr>
                        <th className="px-4 py-2.5">Column</th>
                        <th className="px-4 py-2.5">Type</th>
                        <th className="px-4 py-2.5">Status</th>
                        <th className="px-4 py-2.5">PSI</th>
                        <th className="px-4 py-2.5">JS Div</th>
                        <th className="px-4 py-2.5">KS / Chi²</th>
                        <th className="px-4 py-2.5">p-value</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {assessment.columns.map((col) => (
                        <tr
                          key={col.column}
                          onClick={() => setSelectedColName(col.column)}
                          className={`cursor-pointer ${
                            selectedCol?.column === col.column
                              ? "bg-indigo-50/70"
                              : "hover:bg-slate-50"
                          }`}
                        >
                          <td className="px-4 py-2.5 font-medium text-slate-900">
                            {col.column}
                          </td>
                          <td className="px-4 py-2.5 text-xs text-slate-600">
                            {col.data_type}
                          </td>
                          <td className="px-4 py-2.5">
                            <span
                              className={`rounded-full border px-2 py-0.5 text-xs font-semibold ${statusBadge(
                                col.status
                              )}`}
                            >
                              {col.status}
                            </span>
                          </td>
                          <td className="px-4 py-2.5 tabular-nums text-slate-700">
                            {col.psi !== null ? col.psi.toFixed(4) : "—"}
                          </td>
                          <td className="px-4 py-2.5 tabular-nums text-slate-700">
                            {col.js_divergence !== null
                              ? col.js_divergence.toFixed(4)
                              : "—"}
                          </td>
                          <td className="px-4 py-2.5 tabular-nums text-slate-700">
                            {col.ks_stat !== null
                              ? `KS ${col.ks_stat.toFixed(3)}`
                              : col.chi2_stat !== null
                                ? `χ² ${col.chi2_stat.toFixed(2)}`
                                : "—"}
                          </td>
                          <td className="px-4 py-2.5 tabular-nums text-slate-700">
                            {col.p_value !== null ? col.p_value.toFixed(4) : "—"}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>

              {/* Selected Column Distribution Chart */}
              {selectedCol && (
                <section className="rounded-xl border border-slate-200 bg-white p-5 space-y-3">
                  <div>
                    <h3 className="text-base font-semibold text-slate-900">
                      {selectedCol.column} — Distribution Comparison
                    </h3>
                    <p className="text-xs text-slate-600">
                      {selectedCol.explanation}
                    </p>
                  </div>
                  {selectedCol.distribution.length > 0 ? (
                    <div className="h-60 w-full">
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={selectedCol.distribution}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                          <XAxis dataKey="label" tick={{ fontSize: 11 }} />
                          <YAxis unit="%" tick={{ fontSize: 11 }} />
                          <Tooltip />
                          <Legend />
                          <Bar dataKey="reference_pct" name="Reference %" fill="#94a3b8" radius={[3, 3, 0, 0]} />
                          <Bar dataKey="current_pct" name="Current %" fill="#4f46e5" radius={[3, 3, 0, 0]} />
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  ) : (
                    <InlineAlert variant="info" message="No comparable distribution chart for this column." />
                  )}
                </section>
              )}

              {/* History */}
              {history.length > 1 && (
                <section className="rounded-xl border border-slate-200 bg-white p-5">
                  <h3 className="mb-2 text-sm font-semibold text-slate-900">
                    Recent Comparisons
                  </h3>
                  <div className="divide-y divide-slate-100 text-xs">
                    {history.slice(0, 6).map((h) => (
                      <button
                        key={h.id}
                        type="button"
                        onClick={() => {
                          setAssessment(h);
                          setSelectedColName(h.columns[0]?.column ?? null);
                        }}
                        className="flex w-full items-center justify-between py-2 text-left hover:bg-slate-50 rounded px-2 -mx-2"
                      >
                        <span className="font-medium text-slate-800">
                          {h.reference_dataset_name} → {h.current_dataset_name}
                        </span>
                        <span className="text-slate-500">
                          {h.overall_status} · {formatDateTime(h.created_at)}
                        </span>
                      </button>
                    ))}
                  </div>
                </section>
              )}
            </>
          )}
        </>
      )}
    </div>
  );
}
