import {
  Activity,
  AlertTriangle,
  Database,
  ShieldCheck,
  UploadCloud,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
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
import { dashboardApi } from "../api/dashboard";
import { datasetsApi } from "../api/datasets";
import {
  EmptyState,
  ErrorState,
  InlineAlert,
  LoadingState,
} from "../components/States";
import { useAuth } from "../contexts/AuthContext";
import type { DashboardSummary } from "../types/dashboard";
import type { Dataset } from "../types/dataset";
import { formatDateTime } from "../utils/format";

export function OverviewPage() {
  const { user } = useAuth();
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [datasetFilter, setDatasetFilter] = useState("");
  const [daysFilter, setDaysFilter] = useState<string>("");

  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    datasetsApi
      .list({ page: 1, per_page: 100 })
      .then((res) => {
        if (active) setDatasets(res.items);
      })
      .catch(() => {
        // handled by dashboard call
      });
    return () => {
      active = false;
    };
  }, []);

  const loadSummary = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await dashboardApi.summary({
        dataset_id: datasetFilter || undefined,
        days: daysFilter ? Number(daysFilter) : undefined,
      });
      setSummary(data);
    } catch (err) {
      setError(
        err instanceof ApiClientError
          ? err.message
          : "Failed to load dashboard metrics."
      );
    } finally {
      setLoading(false);
    }
  }, [datasetFilter, daysFilter]);

  useEffect(() => {
    loadSummary();
  }, [loadSummary]);

  const severityData = summary
    ? ["Critical", "High", "Medium", "Low"].map((sev) => ({
        severity: sev,
        count: summary.issues_by_severity[sev] ?? 0,
      }))
    : [];

  const anomalyMethodData = summary
    ? Object.entries(summary.anomalies_by_method).map(([method, count]) => ({
        method: method.toUpperCase(),
        count,
      }))
    : [];

  const trendData = summary
    ? summary.quality_trends.map((pt, i) => ({
        label: `#${i + 1}`,
        score: pt.overall_score,
        dataset: pt.dataset_name,
      }))
    : [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Overview</h1>
          <p className="text-sm text-slate-500">
            Welcome, {user?.full_name}. Live quality, issue, and anomaly metrics across your datasets.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <select
            value={datasetFilter}
            onChange={(e) => setDatasetFilter(e.target.value)}
            aria-label="Filter dashboard by dataset"
            className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm"
          >
            <option value="">All datasets</option>
            {datasets.map((ds) => (
              <option key={ds.id} value={ds.id}>
                {ds.name}
              </option>
            ))}
          </select>
          <select
            value={daysFilter}
            onChange={(e) => setDaysFilter(e.target.value)}
            aria-label="Filter dashboard by date range"
            className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm"
          >
            <option value="">All time</option>
            <option value="7">Last 7 days</option>
            <option value="30">Last 30 days</option>
            <option value="90">Last 90 days</option>
          </select>
        </div>
      </div>

      {loading ? (
        <LoadingState label="Loading dashboard..." />
      ) : error ? (
        <ErrorState message={error} onRetry={loadSummary} />
      ) : !summary || summary.kpis.total_datasets === 0 ? (
        <EmptyState
          icon={<Database className="h-5 w-5" />}
          title="No datasets uploaded yet"
          description="Upload a CSV, XLSX, or JSON dataset to start tracking profiling, quality scores, rule violations, and statistical anomalies."
          action={
            <Link
              to="/datasets"
              className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
            >
              <UploadCloud className="h-4 w-4" />
              Upload first dataset
            </Link>
          }
        />
      ) : (
        <>
          {/* KPI Cards */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-xl border border-slate-200 bg-white p-5">
              <div className="flex items-center justify-between text-slate-500">
                <p className="text-xs font-semibold uppercase">Datasets</p>
                <Database className="h-4 w-4" />
              </div>
              <p className="mt-2 text-2xl font-bold tabular-nums text-slate-900">
                {summary.kpis.total_datasets.toLocaleString()}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                {summary.kpis.total_records.toLocaleString()} total records
              </p>
            </div>

            <div className="rounded-xl border border-slate-200 bg-white p-5">
              <div className="flex items-center justify-between text-slate-500">
                <p className="text-xs font-semibold uppercase">Avg Quality</p>
                <ShieldCheck className="h-4 w-4" />
              </div>
              <p className="mt-2 text-2xl font-bold tabular-nums text-slate-900">
                {summary.kpis.average_quality_score !== null
                  ? `${summary.kpis.average_quality_score.toFixed(1)}`
                  : "—"}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                {summary.kpis.average_quality_score !== null
                  ? "Latest score across assessed datasets"
                  : "Run a quality assessment to populate"}
              </p>
            </div>

            <div className="rounded-xl border border-slate-200 bg-white p-5">
              <div className="flex items-center justify-between text-slate-500">
                <p className="text-xs font-semibold uppercase">Open Issues</p>
                <AlertTriangle className="h-4 w-4" />
              </div>
              <p className="mt-2 text-2xl font-bold tabular-nums text-slate-900">
                {summary.kpis.open_issues_count.toLocaleString()}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                {summary.kpis.critical_high_issues_count} Critical / High
              </p>
            </div>

            <div className="rounded-xl border border-slate-200 bg-white p-5">
              <div className="flex items-center justify-between text-slate-500">
                <p className="text-xs font-semibold uppercase">Outliers</p>
                <Activity className="h-4 w-4" />
              </div>
              <p className="mt-2 text-2xl font-bold tabular-nums text-slate-900">
                {summary.kpis.total_anomalies.toLocaleString()}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                Statistical detections (non-rule)
              </p>
            </div>
          </div>

          {/* Charts */}
          <div className="grid gap-6 lg:grid-cols-3">
            <section className="rounded-xl border border-slate-200 bg-white p-5 lg:col-span-2">
              <h2 className="mb-3 text-base font-semibold text-slate-900">
                Quality Score Trend
              </h2>
              {trendData.length === 0 ? (
                <InlineAlert
                  variant="info"
                  message="No quality assessments recorded yet."
                />
              ) : (
                <div className="h-56 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={trendData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="label" tick={{ fontSize: 11 }} />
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

            <section className="rounded-xl border border-slate-200 bg-white p-5">
              <h2 className="mb-3 text-base font-semibold text-slate-900">
                Issues by Severity
              </h2>
              <div className="h-56 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={severityData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="severity" tick={{ fontSize: 11 }} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="count" fill="#ef4444" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </section>
          </div>

          <div className="grid gap-6 lg:grid-cols-3">
            <section className="rounded-xl border border-slate-200 bg-white p-5">
              <h2 className="mb-3 text-base font-semibold text-slate-900">
                Anomalies by Method
              </h2>
              {anomalyMethodData.length === 0 ? (
                <InlineAlert
                  variant="info"
                  message="No statistical anomalies detected yet."
                />
              ) : (
                <div className="h-48 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={anomalyMethodData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="method" tick={{ fontSize: 11 }} />
                      <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Bar dataKey="count" fill="#0ea5e9" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </section>

            <section className="rounded-xl border border-slate-200 bg-white p-5 lg:col-span-2">
              <div className="mb-3 flex items-center justify-between">
                <h2 className="text-base font-semibold text-slate-900">
                  Recent Activity
                </h2>
                <Link
                  to="/issues"
                  className="text-xs font-medium text-indigo-600 hover:text-indigo-500"
                >
                  View all issues
                </Link>
              </div>
              {summary.recent_activity.length === 0 ? (
                <p className="text-sm text-slate-500">No recent activity yet.</p>
              ) : (
                <div className="divide-y divide-slate-100">
                  {summary.recent_activity.map((act) => (
                    <Link
                      key={`${act.type}-${act.id}`}
                      to={act.link}
                      className="flex items-center justify-between gap-3 py-2.5 text-sm hover:bg-slate-50/70 rounded-md px-2 -mx-2"
                    >
                      <div className="min-w-0">
                        <p className="truncate font-medium text-slate-900">
                          {act.title}
                        </p>
                        <p className="text-xs text-slate-500">{act.detail}</p>
                      </div>
                      <span className="shrink-0 text-xs text-slate-400">
                        {formatDateTime(act.timestamp)}
                      </span>
                    </Link>
                  ))}
                </div>
              )}
            </section>
          </div>
        </>
      )}
    </div>
  );
}
