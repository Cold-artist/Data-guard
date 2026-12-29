import { Download, FileText } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ApiClientError } from "../api/client";
import { datasetsApi } from "../api/datasets";
import { reportsApi, type ReportSummaryPayload } from "../api/reports";
import { EmptyState, ErrorState, InlineAlert, LoadingState } from "../components/States";
import type { Dataset } from "../types/dataset";
import { formatDateTime } from "../utils/format";

export function ReportsPage() {
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [selectedId, setSelectedId] = useState("");
  const [datasetsLoading, setDatasetsLoading] = useState(true);

  const [report, setReport] = useState<ReportSummaryPayload | null>(null);
  const [loading, setLoading] = useState(false);
  const [downloading, setDownloading] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    datasetsApi
      .list({ page: 1, per_page: 100 })
      .then((res) => {
        if (!active) return;
        setDatasets(res.items);
        if (res.items.length > 0) setSelectedId(res.items[0].id);
      })
      .catch((err) => {
        if (!active) return;
        setError(err instanceof ApiClientError ? err.message : "Failed to load datasets.");
      })
      .finally(() => {
        if (active) setDatasetsLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const loadReport = useCallback(async (id: string) => {
    if (!id) return;
    setLoading(true);
    setError(null);
    try {
      const { report: data } = await reportsApi.preview(id);
      setReport(data);
    } catch (err) {
      setError(err instanceof ApiClientError ? err.message : "Failed to load report preview.");
      setReport(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (selectedId) loadReport(selectedId);
  }, [selectedId, loadReport]);

  const handleDownload = async (format: "pdf" | "csv" | "json") => {
    if (!report) return;
    setDownloading(format);
    setError(null);
    try {
      await reportsApi.download(report.dataset.id, format, report.dataset.name);
    } catch (err) {
      setError(err instanceof ApiClientError ? err.message : `Failed to download ${format.toUpperCase()} report.`);
    } finally {
      setDownloading(null);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Reports</h1>
          <p className="text-sm text-slate-500">
            Generate and export complete data quality reports in PDF, CSV, or JSON format.
          </p>
        </div>

        {datasets.length > 0 && (
          <select
            value={selectedId}
            onChange={(e) => setSelectedId(e.target.value)}
            aria-label="Select dataset for report"
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
          >
            {datasets.map((ds) => (
              <option key={ds.id} value={ds.id}>
                {ds.name}
              </option>
            ))}
          </select>
        )}
      </div>

      {datasetsLoading ? (
        <LoadingState label="Loading datasets..." />
      ) : datasets.length === 0 ? (
        <EmptyState
          icon={<FileText className="h-5 w-5" />}
          title="No datasets available"
          description="Upload and analyze a dataset first to generate downloadable reports."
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
          {error && <ErrorState message={error} onRetry={() => loadReport(selectedId)} />}

          {loading ? (
            <LoadingState label="Assembling report..." />
          ) : report ? (
            <>
              <section className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-200 bg-white p-5">
                <div>
                  <h2 className="text-lg font-semibold text-slate-900">
                    {report.dataset.name} (v{report.dataset.version_number})
                  </h2>
                  <p className="text-xs text-slate-500">
                    {report.dataset.row_count.toLocaleString()} rows · {report.dataset.col_count} columns ·
                    Generated {formatDateTime(report.generated_at)}
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  {(["pdf", "csv", "json"] as const).map((fmt) => (
                    <button
                      key={fmt}
                      type="button"
                      disabled={downloading !== null}
                      onClick={() => handleDownload(fmt)}
                      className={`inline-flex items-center gap-1.5 rounded-lg px-4 py-2 text-sm font-semibold uppercase disabled:opacity-60 ${
                        fmt === "pdf"
                          ? "bg-indigo-600 text-white hover:bg-indigo-700"
                          : "border border-slate-300 bg-white text-slate-700 hover:bg-slate-50"
                      }`}
                    >
                      <Download className="h-4 w-4" />
                      {downloading === fmt ? "Preparing..." : fmt}
                    </button>
                  ))}
                </div>
              </section>

              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                <div className="rounded-xl border border-slate-200 bg-white p-4">
                  <p className="text-xs font-medium uppercase text-slate-500">Quality Score</p>
                  <p className="mt-1 text-2xl font-bold tabular-nums text-slate-900">
                    {report.quality_assessment ? `${report.quality_assessment.overall_score}` : "—"}
                  </p>
                  <p className="text-xs text-slate-500">
                    {report.quality_assessment?.classification ?? "Not scored yet"}
                  </p>
                </div>
                <div className="rounded-xl border border-slate-200 bg-white p-4">
                  <p className="text-xs font-medium uppercase text-slate-500">Issues</p>
                  <p className="mt-1 text-2xl font-bold tabular-nums text-slate-900">
                    {report.issues.length}
                  </p>
                </div>
                <div className="rounded-xl border border-slate-200 bg-white p-4">
                  <p className="text-xs font-medium uppercase text-slate-500">Anomalies</p>
                  <p className="mt-1 text-2xl font-bold tabular-nums text-slate-900">
                    {report.anomalies.length}
                  </p>
                </div>
                <div className="rounded-xl border border-slate-200 bg-white p-4">
                  <p className="text-xs font-medium uppercase text-slate-500">Latest Drift</p>
                  <p className="mt-1 text-sm font-semibold text-slate-900">
                    {report.drift ? report.drift.overall_status : "Not compared"}
                  </p>
                </div>
              </div>

              <section className="rounded-xl border border-slate-200 bg-white p-5 space-y-2.5">
                <h3 className="text-base font-semibold text-slate-900">
                  Recommendations
                </h3>
                {report.recommendations.length === 0 ? (
                  <InlineAlert variant="info" message="No recommendations available." />
                ) : (
                  <ul className="list-disc space-y-1 pl-5 text-sm text-slate-700">
                    {report.recommendations.map((rec, i) => (
                      <li key={i}>{rec}</li>
                    ))}
                  </ul>
                )}
              </section>
            </>
          ) : null}
        </>
      )}
    </div>
  );
}
