import { AlertTriangle, Search } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ApiClientError } from "../api/client";
import { datasetsApi } from "../api/datasets";
import { issuesApi } from "../api/issues";
import { EmptyState, ErrorState, LoadingState } from "../components/States";
import type { Dataset, PaginationMeta } from "../types/dataset";
import type { IssueRecord } from "../types/issue";
import { formatDateTime } from "../utils/format";

const SEVERITY_BADGE: Record<string, string> = {
  Critical: "border-rose-200 bg-rose-100 text-rose-800",
  High: "border-orange-200 bg-orange-100 text-orange-800",
  Medium: "border-amber-200 bg-amber-100 text-amber-800",
  Low: "border-slate-200 bg-slate-100 text-slate-700",
};

const STATUS_BADGE: Record<string, string> = {
  Open: "bg-rose-50 text-rose-700",
  Investigating: "bg-amber-50 text-amber-700",
  Resolved: "bg-emerald-50 text-emerald-700",
  Ignored: "bg-slate-100 text-slate-600",
};

export function IssuesPage() {
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [issues, setIssues] = useState<IssueRecord[]>([]);
  const [meta, setMeta] = useState<PaginationMeta | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [datasetFilter, setDatasetFilter] = useState("");
  const [severityFilter, setSeverityFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);

  useEffect(() => {
    datasetsApi
      .list({ page: 1, per_page: 100 })
      .then((res) => setDatasets(res.items))
      .catch(() => {});
  }, []);

  const loadIssues = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await issuesApi.list({
        page,
        per_page: 20,
        dataset_id: datasetFilter || undefined,
        severity: severityFilter || undefined,
        status: statusFilter || undefined,
        search: search || undefined,
      });
      setIssues(res.items);
      setMeta(res.meta);
    } catch (err) {
      setError(
        err instanceof ApiClientError ? err.message : "Failed to load issues."
      );
    } finally {
      setLoading(false);
    }
  }, [page, datasetFilter, severityFilter, statusFilter, search]);

  useEffect(() => {
    loadIssues();
  }, [loadIssues]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Issues</h1>
        <p className="text-sm text-slate-500">
          Investigate detected rule violations, inspect evidence, and update resolution status.
        </p>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap gap-3">
        <div className="relative flex-1 min-w-[200px] max-w-xs">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            type="search"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
            placeholder="Search issues or columns..."
            className="w-full rounded-lg border border-slate-300 bg-white py-1.5 pl-9 pr-3 text-sm"
          />
        </div>
        <select
          value={datasetFilter}
          onChange={(e) => {
            setDatasetFilter(e.target.value);
            setPage(1);
          }}
          aria-label="Filter issues by dataset"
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
          value={severityFilter}
          onChange={(e) => {
            setSeverityFilter(e.target.value);
            setPage(1);
          }}
          aria-label="Filter issues by severity"
          className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm"
        >
          <option value="">All severities</option>
          <option value="Critical">Critical</option>
          <option value="High">High</option>
          <option value="Medium">Medium</option>
          <option value="Low">Low</option>
        </select>
        <select
          value={statusFilter}
          onChange={(e) => {
            setStatusFilter(e.target.value);
            setPage(1);
          }}
          aria-label="Filter issues by status"
          className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm"
        >
          <option value="">All statuses</option>
          <option value="Open">Open</option>
          <option value="Investigating">Investigating</option>
          <option value="Resolved">Resolved</option>
          <option value="Ignored">Ignored</option>
        </select>
      </div>

      {loading ? (
        <LoadingState label="Loading issues..." />
      ) : error ? (
        <ErrorState message={error} onRetry={loadIssues} />
      ) : issues.length === 0 ? (
        <EmptyState
          icon={<AlertTriangle className="h-5 w-5" />}
          title="No quality issues found"
          description="Run validation rules under the Quality page to detect and track issues."
          action={
            <Link
              to="/quality"
              className="inline-flex items-center rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
            >
              Go to Quality Rules
            </Link>
          }
        />
      ) : (
        <section className="overflow-hidden rounded-xl border border-slate-200 bg-white">
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-sm">
              <thead className="bg-slate-50 text-left text-xs font-semibold uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-3">Issue</th>
                  <th className="px-4 py-3">Dataset</th>
                  <th className="px-4 py-3">Column</th>
                  <th className="px-4 py-3">Affected</th>
                  <th className="px-4 py-3">Severity</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Detected</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {issues.map((issue) => (
                  <tr key={issue.id} className="hover:bg-slate-50/70">
                    <td className="px-4 py-3">
                      <Link
                        to={`/issues/${issue.id}`}
                        className="font-semibold text-slate-900 hover:text-indigo-600"
                      >
                        {issue.title}
                      </Link>
                      <p className="mt-0.5 line-clamp-1 text-xs text-slate-500">
                        {issue.description}
                      </p>
                    </td>
                    <td className="px-4 py-3 text-slate-700">
                      {issue.dataset_name ?? "—"}
                    </td>
                    <td className="px-4 py-3 font-mono text-xs text-slate-700">
                      {issue.column_name ?? "—"}
                    </td>
                    <td className="px-4 py-3 tabular-nums text-slate-700">
                      {issue.affected_count.toLocaleString()}
                    </td>
                    <td className="px-4 py-3">
                      <span
                        className={`rounded-full border px-2 py-0.5 text-xs font-semibold ${
                          SEVERITY_BADGE[issue.severity] ?? SEVERITY_BADGE.Low
                        }`}
                      >
                        {issue.severity}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${
                          STATUS_BADGE[issue.status] ?? STATUS_BADGE.Open
                        }`}
                      >
                        {issue.status}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-500 whitespace-nowrap">
                      {formatDateTime(issue.detected_at)}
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
    </div>
  );
}
