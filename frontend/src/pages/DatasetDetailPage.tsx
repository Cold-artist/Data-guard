import {
  Activity,
  ArrowLeft,
  BarChart3,
  Download,
  GitCompareArrows,
  Save,
  ShieldCheck,
  Trash2,
  UploadCloud,
} from "lucide-react";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ApiClientError } from "../api/client";
import { datasetsApi } from "../api/datasets";
import { ErrorState, InlineAlert, LoadingState } from "../components/States";
import type {
  Dataset,
  DatasetPreview,
  VersionComparison,
} from "../types/dataset";
import { formatBytes, formatDateTime } from "../utils/format";

function formatDelta(val: number | null | undefined, suffix = ""): string {
  if (val === null || val === undefined) return "—";
  if (val === 0) return `0${suffix}`;
  return `${val > 0 ? "+" : ""}${val}${suffix}`;
}

export function DatasetDetailPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const [dataset, setDataset] = useState<Dataset | null>(null);
  const [selectedVersionId, setSelectedVersionId] = useState<string>("");
  const [preview, setPreview] = useState<DatasetPreview | null>(null);
  const [previewPage, setPreviewPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [editing, setEditing] = useState(false);
  const [editName, setEditName] = useState("");
  const [editDescription, setEditDescription] = useState("");
  const [saveMessage, setSaveMessage] = useState<{
    variant: "success" | "error" | "info";
    message: string;
  } | null>(null);

  const [showUploadVer, setShowUploadVer] = useState(false);
  const [versionFile, setVersionFile] = useState<File | null>(null);
  const [uploadingVer, setUploadingVer] = useState(false);

  const [baseVerId, setBaseVerId] = useState("");
  const [targetVerId, setTargetVerId] = useState("");
  const [comparing, setComparing] = useState(false);
  const [comparison, setComparison] = useState<VersionComparison | null>(null);

  const loadDetail = useCallback(async () => {
    if (!id) return;
    setLoading(true);
    setError(null);
    try {
      const { dataset: ds } = await datasetsApi.detail(id);
      setDataset(ds);
      setEditName(ds.name);
      setEditDescription(ds.description ?? "");
      setSelectedVersionId((prev) => prev || ds.current_version_id || "");
      const versions = ds.versions ?? [];
      if (versions.length >= 2) {
        setTargetVerId((prev) => prev || versions[0].id);
        setBaseVerId((prev) => prev || versions[1].id);
      }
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
      const data = await datasetsApi.preview(
        id,
        previewPage,
        20,
        selectedVersionId || undefined
      );
      setPreview(data);
    } catch {
      setPreview(null);
    } finally {
      setPreviewLoading(false);
    }
  }, [id, previewPage, selectedVersionId]);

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
      setSaveMessage({ variant: "success", message: "Dataset metadata updated." });
    } catch (err) {
      setSaveMessage({
        variant: "error",
        message:
          err instanceof ApiClientError ? err.message : "Failed to update dataset.",
      });
    }
  };

  const handleUploadVersion = async (e: FormEvent) => {
    e.preventDefault();
    if (!dataset || !versionFile) return;
    setUploadingVer(true);
    setSaveMessage(null);
    try {
      const res = await datasetsApi.uploadVersion(dataset.id, versionFile);
      setDataset(res.dataset);
      setSelectedVersionId(res.version.id);
      setPreviewPage(1);
      setVersionFile(null);
      setShowUploadVer(false);
      const versions = res.dataset.versions ?? [];
      if (versions.length >= 2) {
        setTargetVerId(versions[0].id);
        setBaseVerId(versions[1].id);
      }
      setSaveMessage({
        variant: res.schema_diff?.has_changes ? "info" : "success",
        message: res.schema_diff?.has_changes
          ? `Uploaded v${res.version.version_number}. Schema changes detected: ${res.schema_diff.summary}`
          : `Uploaded v${res.version.version_number} with matching schema.`,
      });
    } catch (err) {
      setSaveMessage({
        variant: "error",
        message:
          err instanceof ApiClientError ? err.message : "Failed to upload new version.",
      });
    } finally {
      setUploadingVer(false);
    }
  };

  const handleCompare = async () => {
    if (!dataset || !baseVerId || !targetVerId) return;
    setComparing(true);
    setSaveMessage(null);
    try {
      const { comparison: comp } = await datasetsApi.compareVersions(
        dataset.id,
        baseVerId,
        targetVerId
      );
      setComparison(comp);
    } catch (err) {
      setSaveMessage({
        variant: "error",
        message:
          err instanceof ApiClientError ? err.message : "Failed to compare versions.",
      });
    } finally {
      setComparing(false);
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

  const handleDownload = async (verId?: string, filename?: string) => {
    if (!dataset) return;
    const targetName =
      filename ?? dataset.latest_version?.original_filename ?? `${dataset.name}.csv`;
    try {
      await datasetsApi.download(dataset.id, targetName, verId ?? dataset.latest_version?.id);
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

  const versions = dataset.versions ?? (dataset.latest_version ? [dataset.latest_version] : []);
  const version =
    versions.find((v) => v.id === selectedVersionId) ?? dataset.latest_version;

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
            onClick={() => setShowUploadVer((v) => !v)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            <UploadCloud className="h-4 w-4" />
            New version
          </button>
          <button
            type="button"
            onClick={() => setEditing((v) => !v)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            {editing ? "Cancel edit" : "Edit"}
          </button>
          <button
            type="button"
            onClick={() => handleDownload(version?.id, version?.original_filename)}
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

      {showUploadVer && (
        <form
          onSubmit={handleUploadVersion}
          className="rounded-xl border border-indigo-200 bg-indigo-50/40 p-5 flex flex-wrap items-end gap-4"
        >
          <div className="flex-1 min-w-[240px]">
            <label
              htmlFor="new-version-file"
              className="mb-1 block text-xs font-medium text-slate-700"
            >
              Upload new snapshot (CSV, XLSX, or JSON)
            </label>
            <input
              id="new-version-file"
              type="file"
              accept=".csv,.xlsx,.json"
              required
              onChange={(e) => setVersionFile(e.target.files?.[0] ?? null)}
              className="block w-full rounded-lg border border-slate-300 bg-white text-sm text-slate-600 file:mr-3 file:border-0 file:bg-indigo-100 file:px-3 file:py-1.5 file:text-xs file:font-semibold file:text-indigo-700"
            />
          </div>
          <button
            type="submit"
            disabled={uploadingVer || !versionFile}
            className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
          >
            {uploadingVer ? "Uploading..." : "Upload version"}
          </button>
        </form>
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

      {/* Version History & Side-by-Side Comparison */}
      <section className="rounded-xl border border-slate-200 bg-white p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-base font-semibold text-slate-900">
            Version History ({versions.length})
          </h2>
          {versions.length >= 2 && (
            <div className="flex flex-wrap items-center gap-2 text-xs">
              <select
                value={baseVerId}
                onChange={(e) => setBaseVerId(e.target.value)}
                aria-label="Base version for comparison"
                className="rounded-md border border-slate-300 bg-white px-2 py-1"
              >
                {versions.map((v) => (
                  <option key={v.id} value={v.id}>
                    Base: v{v.version_number}
                  </option>
                ))}
              </select>
              <span>→</span>
              <select
                value={targetVerId}
                onChange={(e) => setTargetVerId(e.target.value)}
                aria-label="Target version for comparison"
                className="rounded-md border border-slate-300 bg-white px-2 py-1"
              >
                {versions.map((v) => (
                  <option key={v.id} value={v.id}>
                    Target: v{v.version_number}
                  </option>
                ))}
              </select>
              <button
                type="button"
                onClick={handleCompare}
                disabled={comparing || !baseVerId || !targetVerId}
                className="inline-flex items-center gap-1 rounded-md bg-slate-900 px-3 py-1 font-semibold text-white hover:bg-slate-800 disabled:opacity-60"
              >
                <GitCompareArrows className="h-3.5 w-3.5" />
                {comparing ? "Comparing..." : "Compare"}
              </button>
            </div>
          )}
        </div>

        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200 text-xs">
            <thead className="bg-slate-50 text-left font-semibold uppercase text-slate-500">
              <tr>
                <th className="px-3 py-2">Version</th>
                <th className="px-3 py-2">File</th>
                <th className="px-3 py-2">Rows</th>
                <th className="px-3 py-2">Cols</th>
                <th className="px-3 py-2">Size</th>
                <th className="px-3 py-2">Uploaded</th>
                <th className="px-3 py-2 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {versions.map((v) => {
                const isViewing = version?.id === v.id;
                return (
                  <tr key={v.id} className={isViewing ? "bg-indigo-50/60" : ""}>
                    <td className="px-3 py-2 font-semibold text-slate-900">
                      v{v.version_number}
                      {v.id === dataset.current_version_id && (
                        <span className="ml-1.5 rounded bg-emerald-100 px-1.5 py-0.5 text-[10px] font-medium text-emerald-700">
                          Current
                        </span>
                      )}
                    </td>
                    <td className="px-3 py-2 text-slate-700">{v.original_filename}</td>
                    <td className="px-3 py-2 tabular-nums">{v.row_count.toLocaleString()}</td>
                    <td className="px-3 py-2 tabular-nums">{v.col_count}</td>
                    <td className="px-3 py-2 tabular-nums">{formatBytes(v.file_size_bytes)}</td>
                    <td className="px-3 py-2 text-slate-500">{formatDateTime(v.uploaded_at)}</td>
                    <td className="px-3 py-2 text-right space-x-2">
                      <button
                        type="button"
                        onClick={() => {
                          setSelectedVersionId(v.id);
                          setPreviewPage(1);
                        }}
                        className="font-medium text-indigo-600 hover:underline"
                      >
                        Preview
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDownload(v.id, v.original_filename)}
                        className="font-medium text-slate-600 hover:underline"
                      >
                        Download
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        {comparison && (
          <div className="rounded-lg border border-slate-200 bg-slate-50 p-4 space-y-3 text-xs">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="font-semibold text-slate-900">
                Comparison: v{comparison.base_version.version_number} → v
                {comparison.target_version.version_number}
              </p>
              <span className="text-slate-600">
                Rows: {formatDelta(comparison.deltas.row_count)} · Cols:{" "}
                {formatDelta(comparison.deltas.col_count)} · Overall Score:{" "}
                {formatDelta(comparison.deltas.overall_score)}
              </span>
            </div>
            <p className="text-slate-700">
              <strong>Schema:</strong> {comparison.schema_diff.summary} ·{" "}
              <strong>Issues:</strong> +{comparison.issues.new_issues.length} new,{" "}
              -{comparison.issues.resolved_issues.length} resolved,{" "}
              {comparison.issues.persisting_count} persisting ·{" "}
              <strong>Anomalies:</strong> {comparison.anomalies.base_total} →{" "}
              {comparison.anomalies.target_total}
            </p>
            <div className="grid gap-2 sm:grid-cols-5">
              {Object.entries(comparison.quality.dimensions).map(([dim, d]) => (
                <div key={dim} className="rounded border border-slate-200 bg-white p-2">
                  <p className="uppercase text-[10px] font-semibold text-slate-500">
                    {dim}
                  </p>
                  <p className="mt-0.5 tabular-nums font-semibold text-slate-900">
                    {d.base ?? "—"} → {d.target ?? "—"}
                  </p>
                  <p className="text-[11px] text-slate-500">
                    Δ {formatDelta(d.delta)}
                  </p>
                </div>
              ))}
            </div>
          </div>
        )}
      </section>

      {/* Schema Summary */}
      {version && (
        <section className="rounded-xl border border-slate-200 bg-white p-5">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-slate-900">
              Inferred Schema (v{version.version_number})
            </h2>
            <span className="text-xs text-slate-500">
              {version.original_filename}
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
          <h2 className="text-base font-semibold text-slate-900">
            Data Preview {version ? `(v${version.version_number})` : ""}
          </h2>
          {preview && (
            <span className="text-xs text-slate-500">
              Page {preview.page} of {preview.total_pages} ({preview.total_rows.toLocaleString()} rows)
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
