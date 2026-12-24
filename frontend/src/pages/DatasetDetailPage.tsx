import { Activity, ArrowLeft, BarChart3, Download, Save, ShieldCheck, Trash2 } from "lucide-react";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ApiClientError } from "../api/client";
import { datasetsApi } from "../api/datasets";
import { ErrorState, InlineAlert, LoadingState } from "../components/States";
import type { Dataset, DatasetPreview } from "../types/dataset";
import { formatBytes, formatDateTime } from "../utils/format";

export function DatasetDetailPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const [dataset, setDataset] = useState<Dataset | null>(null);
  const [preview, setPreview] = useState<DatasetPreview | null>(null);
  const [previewPage, setPreviewPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [editing, setEditing] = useState(false);
  const [editName, setEditName] = useState("");
  const [editDescription, setEditDescription] = useState("");
  const [saveMessage, setSaveMessage] = useState<{
    variant: "success" | "error";
    message: string;
  } | null>(null);

  const loadDetail = useCallback(async () => {
    if (!id) return;
    setLoading(true);
    setError(null);
    try {
      const { dataset: ds } = await datasetsApi.detail(id);
      setDataset(ds);
      setEditName(ds.name);
      setEditDescription(ds.description ?? "");
    } catch (err) {
      setError(
        err instanceof ApiClientError
          ? err.message
          : "Failed to load dataset details."
      );
    } finally {
      setLoading(false);
    }
  }, [id]);

  const loadPreview = useCallback(async () => {
    if (!id) return;
    setPreviewLoading(true);
    try {
      const data = await datasetsApi.preview(id, previewPage, 20);
      setPreview(data);
    } catch {
      setPreview(null);
    } finally {
      setPreviewLoading(false);
    }
  }, [id, previewPage]);

  useEffect(() => {
    loadDetail();
  }, [loadDetail]);

  useEffect(() => {
    if (dataset) {
      loadPreview();
    }
  }, [dataset, loadPreview]);

  const handleSaveMetadata = async (e: FormEvent) => {
    e.preventDefault();
    if (!dataset) return;
    setSaveMessage(null);
    try {
      const { dataset: updated } = await datasetsApi.update(dataset.id, {
        name: editName.trim(),
        description: editDescription.trim() || null,
      });
      setDataset(updated);
      setEditing(false);
      setSaveMessage({
        variant: "success",
        message: "Dataset metadata updated.",
      });
    } catch (err) {
      setSaveMessage({
        variant: "error",
        message:
          err instanceof ApiClientError ? err.message : "Failed to update dataset.",
      });
    }
  };

  const handleDelete = async () => {
    if (!dataset) return;
    if (!window.confirm(`Delete dataset "${dataset.name}"?`)) return;
    try {
      await datasetsApi.remove(dataset.id);
      navigate("/datasets", { replace: true });
    } catch (err) {
      setSaveMessage({
        variant: "error",
        message:
          err instanceof ApiClientError ? err.message : "Failed to delete dataset.",
      });
    }
  };

  const handleDownload = async () => {
    if (!dataset) return;
    const filename =
      dataset.latest_version?.original_filename ?? `${dataset.name}.csv`;
    try {
      await datasetsApi.download(
        dataset.id,
        filename,
        dataset.latest_version?.id
      );
    } catch (err) {
      setSaveMessage({
        variant: "error",
        message:
          err instanceof ApiClientError ? err.message : "Failed to download file.",
      });
    }
  };

  if (loading) return <LoadingState label="Loading dataset..." />;
  if (error || !dataset) {
    return (
      <div className="space-y-4">
        <Link
          to="/datasets"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-slate-900"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Datasets
        </Link>
        <ErrorState message={error ?? "Dataset not found."} onRetry={loadDetail} />
      </div>
    );
  }

  const version = dataset.latest_version;

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div className="space-y-1">
          <Link
            to="/datasets"
            className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-500 hover:text-slate-900"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Datasets
          </Link>
          <h1 className="text-2xl font-bold text-slate-900">{dataset.name}</h1>
          {dataset.description && (
            <p className="text-sm text-slate-500">{dataset.description}</p>
          )}
        </div>

        <div className="flex flex-wrap gap-2">
          <Link
            to={`/profiling?datasetId=${dataset.id}`}
            className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
          >
            <BarChart3 className="h-4 w-4" />
            Profile
          </Link>
          <Link
            to={`/quality?datasetId=${dataset.id}`}
            className="inline-flex items-center gap-1.5 rounded-lg border border-indigo-200 bg-indigo-50 px-3 py-2 text-sm font-semibold text-indigo-700 hover:bg-indigo-100"
          >
            <ShieldCheck className="h-4 w-4" />
            Quality
          </Link>
          <Link
            to={`/anomalies?datasetId=${dataset.id}`}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            <Activity className="h-4 w-4" />
            Anomalies
          </Link>
          <button
            type="button"
            onClick={() => setEditing((v) => !v)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            {editing ? "Cancel edit" : "Edit metadata"}
          </button>
          <button
            type="button"
            onClick={handleDownload}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            <Download className="h-4 w-4" />
            Download
          </button>
          <button
            type="button"
            onClick={handleDelete}
            className="inline-flex items-center gap-1.5 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-sm font-medium text-rose-700 hover:bg-rose-100"
          >
            <Trash2 className="h-4 w-4" />
            Delete
          </button>
        </div>
      </div>

      {saveMessage && (
        <InlineAlert variant={saveMessage.variant} message={saveMessage.message} />
      )}

      {editing && (
        <form
          onSubmit={handleSaveMetadata}
          className="rounded-xl border border-slate-200 bg-white p-5 space-y-4"
        >
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label
                htmlFor="edit-ds-name"
                className="mb-1 block text-sm font-medium text-slate-700"
              >
                Name
              </label>
              <input
                id="edit-ds-name"
                type="text"
                required
                minLength={2}
                value={editName}
                onChange={(e) => setEditName(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label
                htmlFor="edit-ds-desc"
                className="mb-1 block text-sm font-medium text-slate-700"
              >
                Description
              </label>
              <input
                id="edit-ds-desc"
                type="text"
                value={editDescription}
                onChange={(e) => setEditDescription(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
          </div>
          <button
            type="submit"
            className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
          >
            <Save className="h-4 w-4" />
            Save changes
          </button>
        </form>
      )}

      {/* Summary Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <p className="text-xs font-medium uppercase text-slate-500">Rows</p>
          <p className="mt-1 text-2xl font-bold tabular-nums text-slate-900">
            {version ? version.row_count.toLocaleString() : "—"}
          </p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <p className="text-xs font-medium uppercase text-slate-500">Columns</p>
          <p className="mt-1 text-2xl font-bold tabular-nums text-slate-900">
            {version ? version.col_count.toLocaleString() : "—"}
          </p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <p className="text-xs font-medium uppercase text-slate-500">File Size</p>
          <p className="mt-1 text-2xl font-bold tabular-nums text-slate-900">
            {version ? formatBytes(version.file_size_bytes) : "—"}
          </p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <p className="text-xs font-medium uppercase text-slate-500">Format &amp; Version</p>
          <p className="mt-1 text-2xl font-bold uppercase text-slate-900">
            {version ? `${version.file_format} · v${version.version_number}` : "—"}
          </p>
        </div>
      </div>

      {/* Schema Summary */}
      {version && (
        <section className="rounded-xl border border-slate-200 bg-white p-5">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-slate-900">
              Inferred Schema
            </h2>
            <span className="text-xs text-slate-500">
              Uploaded {formatDateTime(version.uploaded_at)} · {version.original_filename}
            </span>
          </div>
          <div className="mt-3 flex flex-wrap gap-2">
            {version.columns.map((col) => (
              <span
                key={col.name}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs"
              >
                <span className="font-medium text-slate-900">{col.name}</span>
                <span className="rounded bg-white px-1.5 py-0.5 text-[10px] font-medium uppercase text-slate-500 border border-slate-200">
                  {col.inferred_type}
                </span>
              </span>
            ))}
          </div>
        </section>
      )}

      {/* Paginated Preview */}
      <section className="overflow-hidden rounded-xl border border-slate-200 bg-white">
        <div className="flex items-center justify-between border-b border-slate-200 px-5 py-3.5">
          <h2 className="text-base font-semibold text-slate-900">Data Preview</h2>
          {preview && (
            <span className="text-xs text-slate-500">
              Showing page {preview.page} of {preview.total_pages} ({preview.total_rows.toLocaleString()} rows)
            </span>
          )}
        </div>

        {previewLoading ? (
          <LoadingState label="Loading preview..." />
        ) : !preview ? (
          <div className="p-6 text-sm text-slate-500">Preview unavailable.</div>
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-xs">
                <thead className="bg-slate-50 text-left font-semibold text-slate-600">
                  <tr>
                    <th className="px-3 py-2.5 text-slate-400">#</th>
                    {preview.columns.map((col) => (
                      <th key={col} className="px-3 py-2.5 whitespace-nowrap">
                        {col}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {preview.rows.map((row) => (
                    <tr key={String(row._row_number)} className="hover:bg-slate-50/70">
                      <td className="px-3 py-2 text-slate-400 tabular-nums">
                        {String(row._row_number)}
                      </td>
                      {preview.columns.map((col) => {
                        const val = row[col];
                        return (
                          <td
                            key={col}
                            className="max-w-xs truncate px-3 py-2 text-slate-700"
                            title={val === null || val === undefined ? "null" : String(val)}
                          >
                            {val === null || val === undefined ? (
                              <span className="italic text-slate-300">null</span>
                            ) : (
                              String(val)
                            )}
                          </td>
                        );
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {preview.total_pages > 1 && (
              <div className="flex items-center justify-end gap-2 border-t border-slate-200 px-4 py-3 text-xs">
                <button
                  type="button"
                  disabled={preview.page <= 1}
                  onClick={() => setPreviewPage((p) => Math.max(1, p - 1))}
                  className="rounded-md border border-slate-300 px-2.5 py-1 hover:bg-slate-50 disabled:opacity-40"
                >
                  Previous
                </button>
                <button
                  type="button"
                  disabled={preview.page >= preview.total_pages}
                  onClick={() => setPreviewPage((p) => p + 1)}
                  className="rounded-md border border-slate-300 px-2.5 py-1 hover:bg-slate-50 disabled:opacity-40"
                >
                  Next
                </button>
              </div>
            )}
          </>
        )}
      </section>
    </div>
  );
}
