import { BarChart3, Play, RefreshCw } from "lucide-react";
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
import { ApiClientError } from "../api/client";
import { datasetsApi } from "../api/datasets";
import { profilingApi } from "../api/profiling";
import {
  EmptyState,
  ErrorState,
  InlineAlert,
  LoadingState,
} from "../components/States";
import type { Dataset } from "../types/dataset";
import type { ColumnProfile, DatasetProfileResponse } from "../types/profile";
import { formatBytes, formatDateTime } from "../utils/format";

function StatCell({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
      <p className="text-[11px] font-medium uppercase text-slate-500">{label}</p>
      <p className="mt-0.5 text-sm font-semibold tabular-nums text-slate-900">
        {value}
      </p>
    </div>
  );
}

function ColumnDetailPanel({ column }: { column: ColumnProfile }) {
  const { stats, inferred_type } = column;
  const isNumeric = inferred_type === "integer" || inferred_type === "float";
  const isDatetime = inferred_type === "datetime";

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-5 space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-base font-semibold text-slate-900">{column.name}</h3>
          <p className="text-xs text-slate-500">
            Completeness {column.completeness_pct}% · Uniqueness {column.uniqueness_pct}% · Missing{" "}
            {column.missing_count.toLocaleString()} ({column.missing_pct}%)
          </p>
        </div>
        <span className="rounded-md border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-semibold uppercase text-slate-600">
          {inferred_type}
        </span>
      </div>

      {stats.all_null ? (
        <InlineAlert variant="info" message="All values in this column are missing." />
      ) : isNumeric ? (
        <>
          <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-5">
            <StatCell label="Mean" value={stats.mean ?? "—"} />
            <StatCell label="Median" value={stats.median ?? "—"} />
            <StatCell label="Std Dev" value={stats.std ?? "—"} />
            <StatCell label="Min" value={stats.min ?? "—"} />
            <StatCell label="Max" value={stats.max ?? "—"} />
            <StatCell label="Q25" value={stats.q25 ?? "—"} />
            <StatCell label="Q75" value={stats.q75 ?? "—"} />
            <StatCell label="IQR" value={stats.iqr ?? "—"} />
            <StatCell label="Zeros" value={stats.zeros_count ?? 0} />
            <StatCell label="Negatives" value={stats.negatives_count ?? 0} />
          </div>

          {stats.histogram && stats.histogram.length > 0 && (
            <div>
              <p className="mb-2 text-xs font-semibold uppercase text-slate-500">
                Distribution Histogram
              </p>
              <div className="h-56 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={stats.histogram}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="label" tick={{ fontSize: 11 }} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="count" fill="#4f46e5" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}
        </>
      ) : isDatetime ? (
        <>
          <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-4">
            <StatCell label="Earliest" value={formatDateTime(stats.earliest)} />
            <StatCell label="Latest" value={formatDateTime(stats.latest)} />
            <StatCell label="Span (days)" value={stats.date_range_days ?? 0} />
            <StatCell
              label="Unparseable"
              value={stats.invalid_parse_count ?? 0}
            />
          </div>
          {stats.distribution && stats.distribution.length > 0 && (
            <div>
              <p className="mb-2 text-xs font-semibold uppercase text-slate-500">
                Timeline Distribution
              </p>
              <div className="h-56 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={stats.distribution}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="label" tick={{ fontSize: 11 }} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="count" fill="#0ea5e9" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}
        </>
      ) : (
        <>
          {inferred_type === "string" && (
            <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-4">
              <StatCell label="Avg Length" value={stats.avg_length ?? "—"} />
              <StatCell label="Min Length" value={stats.min_length ?? "—"} />
              <StatCell label="Max Length" value={stats.max_length ?? "—"} />
              <StatCell
                label="Blank Strings"
                value={stats.empty_string_count ?? 0}
              />
            </div>
          )}
          {stats.top_values && stats.top_values.length > 0 && (
            <div>
              <p className="mb-2 text-xs font-semibold uppercase text-slate-500">
                Top Values Frequency
              </p>
              <div className="h-56 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={stats.top_values} layout="vertical" margin={{ left: 20 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis type="number" allowDecimals={false} tick={{ fontSize: 11 }} />
                    <YAxis
                      type="category"
                      dataKey="value"
                      width={110}
                      tick={{ fontSize: 11 }}
                    />
                    <Tooltip />
                    <Bar dataKey="count" fill="#6366f1" radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}
        </>
      )}

      {stats.sample_values && stats.sample_values.length > 0 && (
        <div>
          <p className="mb-1.5 text-xs font-semibold uppercase text-slate-500">
            Sample Unique Values
          </p>
          <div className="flex flex-wrap gap-1.5">
            {stats.sample_values.map((val, idx) => (
              <span
                key={`${column.name}-sample-${idx}`}
                className="rounded-md bg-slate-100 px-2 py-0.5 text-xs text-slate-700"
              >
                {String(val)}
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

export function ProfilingPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [selectedId, setSelectedId] = useState<string>(
    searchParams.get("datasetId") ?? ""
  );
  const [datasetsLoading, setDatasetsLoading] = useState(true);

  const [profile, setProfile] = useState<DatasetProfileResponse | null>(null);
  const [profileLoading, setProfileLoading] = useState(false);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedColumnName, setSelectedColumnName] = useState<string | null>(
    null
  );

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

  const loadProfile = useCallback(async (datasetId: string) => {
    if (!datasetId) return;
    setProfileLoading(true);
    setError(null);
    try {
      const data = await profilingApi.get(datasetId);
      setProfile(data);
      setSelectedColumnName(data.columns[0]?.name ?? null);
    } catch (err) {
      setError(
        err instanceof ApiClientError ? err.message : "Failed to load profile."
      );
      setProfile(null);
    } finally {
      setProfileLoading(false);
    }
  }, []);

  useEffect(() => {
    if (selectedId) {
      loadProfile(selectedId);
    }
  }, [selectedId, loadProfile]);

  const handleSelectDataset = (id: string) => {
    setSelectedId(id);
    setSearchParams(id ? { datasetId: id } : {});
  };

  const handleRunProfile = async () => {
    if (!selectedId) return;
    setRunning(true);
    setError(null);
    try {
      const data = await profilingApi.run(selectedId);
      setProfile(data);
      setSelectedColumnName((prev) =>
        data.columns.some((c) => c.name === prev)
          ? prev
          : data.columns[0]?.name ?? null
      );
    } catch (err) {
      setError(
        err instanceof ApiClientError
          ? err.message
          : "Failed to run profiling."
      );
    } finally {
      setRunning(false);
    }
  };

  const activeColumn =
    profile?.columns.find((c) => c.name === selectedColumnName) ??
    profile?.columns[0] ??
    null;

  const typeChartData = profile?.overview
    ? Object.entries(profile.overview.type_breakdown).map(([type, count]) => ({
        type,
        count,
      }))
    : [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Data Profiling</h1>
          <p className="text-sm text-slate-500">
            Dataset summary, missingness, duplicates, and column-level distributions.
          </p>
        </div>

        {datasets.length > 0 && (
          <div className="flex flex-wrap items-center gap-2">
            <select
              value={selectedId}
              onChange={(e) => handleSelectDataset(e.target.value)}
              aria-label="Select dataset to profile"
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
              onClick={handleRunProfile}
              disabled={running || !selectedId}
              className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
            >
              {profile?.computed ? (
                <RefreshCw className={`h-4 w-4 ${running ? "animate-spin" : ""}`} />
              ) : (
                <Play className="h-4 w-4" />
              )}
              {running
                ? "Profiling..."
                : profile?.computed
                  ? "Recompute"
                  : "Run profiling"}
            </button>
          </div>
        )}
      </div>

      {error && <ErrorState message={error} onRetry={() => loadProfile(selectedId)} />}

      {datasetsLoading ? (
        <LoadingState label="Loading datasets..." />
      ) : datasets.length === 0 ? (
        <EmptyState
          icon={<BarChart3 className="h-5 w-5" />}
          title="No datasets available"
          description="Upload a CSV, XLSX, or JSON dataset first to compute profiling statistics."
          action={
            <Link
              to="/datasets"
              className="inline-flex items-center rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
            >
              Go to Datasets
            </Link>
          }
        />
      ) : profileLoading ? (
        <LoadingState label="Loading profile..." />
      ) : profile && !profile.computed ? (
        <EmptyState
          icon={<BarChart3 className="h-5 w-5" />}
          title="Profile not computed yet"
          description="Run automated profiling to calculate overview metrics, missing values, duplicates, and column distributions."
          action={
            <button
              type="button"
              onClick={handleRunProfile}
              disabled={running}
              className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
            >
              <Play className="h-4 w-4" />
              {running ? "Profiling..." : "Run profiling"}
            </button>
          }
        />
      ) : profile?.overview ? (
        <>
          {/* Overview KPI Cards */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
            <div className="rounded-xl border border-slate-200 bg-white p-4">
              <p className="text-xs font-medium uppercase text-slate-500">Records</p>
              <p className="mt-1 text-2xl font-bold tabular-nums text-slate-900">
                {profile.overview.row_count.toLocaleString()}
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-4">
              <p className="text-xs font-medium uppercase text-slate-500">Columns</p>
              <p className="mt-1 text-2xl font-bold tabular-nums text-slate-900">
                {profile.overview.col_count.toLocaleString()}
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-4">
              <p className="text-xs font-medium uppercase text-slate-500">Memory</p>
              <p className="mt-1 text-2xl font-bold tabular-nums text-slate-900">
                {formatBytes(profile.overview.memory_bytes)}
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-4">
              <p className="text-xs font-medium uppercase text-slate-500">Duplicates</p>
              <p className="mt-1 text-2xl font-bold tabular-nums text-slate-900">
                {profile.overview.duplicate_row_count.toLocaleString()}
              </p>
              <p className="text-xs text-slate-500">
                {profile.overview.duplicate_row_pct}% of rows
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-4">
              <p className="text-xs font-medium uppercase text-slate-500">Missing Cells</p>
              <p className="mt-1 text-2xl font-bold tabular-nums text-slate-900">
                {profile.overview.missing_cell_count.toLocaleString()}
              </p>
              <p className="text-xs text-slate-500">
                {profile.overview.missing_cell_pct}% of {profile.overview.total_cells.toLocaleString()}
              </p>
            </div>
          </div>

          {/* Type Breakdown + Timestamp */}
          {typeChartData.length > 0 && (
            <section className="rounded-xl border border-slate-200 bg-white p-5">
              <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
                <h2 className="text-base font-semibold text-slate-900">
                  Column Type Breakdown
                </h2>
                <span className="text-xs text-slate-500">
                  Last computed {formatDateTime(profile.overview.computed_at)}
                </span>
              </div>
              <div className="h-44 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={typeChartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="type" tick={{ fontSize: 12 }} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                    <Tooltip />
                    <Bar dataKey="count" fill="#4f46e5" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </section>
          )}

          {/* Columns Summary Table */}
          <section className="overflow-hidden rounded-xl border border-slate-200 bg-white">
            <div className="border-b border-slate-200 px-5 py-3.5">
              <h2 className="text-base font-semibold text-slate-900">
                Column Statistics
              </h2>
              <p className="text-xs text-slate-500">
                Select any column row to inspect its distribution and detailed metrics.
              </p>
            </div>
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-sm">
                <thead className="bg-slate-50 text-left text-xs font-semibold uppercase text-slate-500">
                  <tr>
                    <th className="px-4 py-2.5">Column</th>
                    <th className="px-4 py-2.5">Type</th>
                    <th className="px-4 py-2.5">Completeness</th>
                    <th className="px-4 py-2.5">Missing</th>
                    <th className="px-4 py-2.5">Unique</th>
                    <th className="px-4 py-2.5">Uniqueness</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {profile.columns.map((col) => {
                    const isSelected = activeColumn?.name === col.name;
                    return (
                      <tr
                        key={col.id}
                        onClick={() => setSelectedColumnName(col.name)}
                        className={`cursor-pointer transition-colors ${
                          isSelected ? "bg-indigo-50/70" : "hover:bg-slate-50"
                        }`}
                      >
                        <td className="px-4 py-2.5 font-medium text-slate-900">
                          {col.name}
                        </td>
                        <td className="px-4 py-2.5">
                          <span className="rounded bg-slate-100 px-2 py-0.5 text-xs font-medium uppercase text-slate-600">
                            {col.inferred_type}
                          </span>
                        </td>
                        <td className="px-4 py-2.5 tabular-nums text-slate-700">
                          {col.completeness_pct}%
                        </td>
                        <td className="px-4 py-2.5 tabular-nums text-slate-700">
                          {col.missing_count.toLocaleString()} ({col.missing_pct}%)
                        </td>
                        <td className="px-4 py-2.5 tabular-nums text-slate-700">
                          {col.unique_count.toLocaleString()}
                        </td>
                        <td className="px-4 py-2.5 tabular-nums text-slate-700">
                          {col.uniqueness_pct}%
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </section>

          {activeColumn && <ColumnDetailPanel column={activeColumn} />}
        </>
      ) : null}
    </div>
  );
}
