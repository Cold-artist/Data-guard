import {
  Database,
  Download,
  Eye,
  Plus,
  Search,
  Trash2,
  UploadCloud,
  X,
} from "lucide-react";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { ApiClientError } from "../api/client";
import { datasetsApi } from "../api/datasets";
import {
  EmptyState,
  ErrorState,
  InlineAlert,
  LoadingState,
} from "../components/States";
import type { Dataset, PaginationMeta } from "../types/dataset";
import { formatBytes, formatDateTime } from "../utils/format";

const ALLOWED_EXT = [".csv", ".xlsx", ".json"];

export function DatasetsPage() {
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [meta, setMeta] = useState<PaginationMeta | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  const [search, setSearch] = useState("");
  const [formatFilter, setFormatFilter] = useState("");
  const [page, setPage] = useState(1);

  const [uploadOpen, setUploadOpen] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [datasetName, setDatasetName] = useState("");
  const [description, setDescription] = useState("");
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);

  const loadDatasets = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await datasetsApi.list({
        page,
        per_page: 10,
        search,
        format: formatFilter,
      });
      setDatasets(res.items);
      setMeta(res.meta);
    } catch (err) {
      setError(
        err instanceof ApiClientError
          ? err.message
          : "Failed to load datasets."
      );
    } finally {
      setLoading(false);
    }
  }, [page, search, formatFilter]);

  useEffect(() => {
    loadDatasets();
  }, [loadDatasets]);

  const handleFileChange = (file: File | null) => {
    setUploadError(null);
    if (!file) {
      setSelectedFile(null);
      return;
    }
    const lower = file.name.toLowerCase();
    if (!ALLOWED_EXT.some((ext) => lower.endsWith(ext))) {
      setUploadError("Unsupported file format. Please select a CSV, XLSX, or JSON file.");
      setSelectedFile(null);
      return;
    }
    setSelectedFile(file);
    if (!datasetName.trim()) {
      const stem = file.name.replace(/\.[^.]+$/, "").replace(/[_-]+/g, " ");
      setDatasetName(stem);
    }
  };

  const resetUploadModal = () => {
    setSelectedFile(null);
    setDatasetName("");
    setDescription("");
    setUploadError(null);
    setUploadOpen(false);
  };

  const handleUploadSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!selectedFile) {
      setUploadError("Please select a dataset file to upload.");
      return;
    }
    setUploadError(null);
    setUploading(true);
    try {
      await datasetsApi.upload(selectedFile, datasetName, description);
      resetUploadModal();
      setPage(1);
      await loadDatasets();
    } catch (err) {
      setUploadError(
        err instanceof ApiClientError
          ? err.message
          : "Failed to upload dataset."
      );
    } finally {
      setUploading(false);
    }
  };

  const handleDelete = async (ds: Dataset) => {
    setActionError(null);
    if (!window.confirm(`Delete dataset "${ds.name}"?`)) return;
    try {
      await datasetsApi.remove(ds.id);
      await loadDatasets();
    } catch (err) {
      setActionError(
        err instanceof ApiClientError
          ? err.message
          : "Failed to delete dataset."
      );
    }
  };

  const handleDownload = async (ds: Dataset) => {
    setActionError(null);
    const filename = ds.latest_version?.original_filename ?? `${ds.name}.csv`;
    try {
      await datasetsApi.download(ds.id, filename, ds.latest_version?.id);
    } catch (err) {
      setActionError(
        err instanceof ApiClientError
          ? err.message
          : "Failed to download dataset."
      );
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Datasets</h1>
          <p className="text-sm text-slate-500">
            Upload and manage CSV, XLSX, and JSON datasets. Raw files are stored outside the database.
          </p>
        </div>
        <button
          type="button"
          onClick={() => setUploadOpen(true)}
          className="inline-flex w-fit items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
        >
          <Plus className="h-4 w-4" />
          Upload dataset
        </button>
      </div>

      {/* Filters */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
        <div className="relative flex-1 max-w-sm">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            type="search"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
            placeholder="Search datasets by name..."
            className="w-full rounded-lg border border-slate-300 bg-white py-2 pl-9 pr-3 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
          />
        </div>
        <select
          value={formatFilter}
          onChange={(e) => {
            setFormatFilter(e.target.value);
            setPage(1);
          }}
          aria-label="Filter by format"
          className="w-full sm:w-40 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
        >
          <option value="">All formats</option>
          <option value="csv">CSV</option>
          <option value="xlsx">XLSX</option>
          <option value="json">JSON</option>
        </select>
      </div>

      {actionError && <InlineAlert variant="error" message={actionError} />}

      {loading ? (
        <LoadingState label="Loading datasets..." />
      ) : error ? (
        <ErrorState message={error} onRetry={loadDatasets} />
      ) : datasets.length === 0 ? (
        <EmptyState
          icon={<Database className="h-5 w-5" />}
          title={search || formatFilter ? "No matching datasets" : "No datasets uploaded yet"}
          description={
            search || formatFilter
              ? "Try adjusting your search query or format filter."
              : "Upload your first CSV, XLSX, or JSON file to inspect its schema and preview rows."
          }
          action={
            !search && !formatFilter ? (
              <button
                type="button"
                onClick={() => setUploadOpen(true)}
                className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
              >
                <UploadCloud className="h-4 w-4" />
                Upload dataset
              </button>
            ) : undefined
          }
        />
      ) : (
        <div className="overflow-hidden rounded-xl border border-slate-200 bg-white">
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-sm">
              <thead className="bg-slate-50 text-left text-xs font-semibold uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-4 py-3">Dataset</th>
                  <th className="px-4 py-3">Format</th>
                  <th className="px-4 py-3">Rows</th>
                  <th className="px-4 py-3">Columns</th>
                  <th className="px-4 py-3">Size</th>
                  <th className="px-4 py-3">Updated</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {datasets.map((ds) => {
                  const v = ds.latest_version;
                  return (
                    <tr key={ds.id} className="hover:bg-slate-50/70">
                      <td className="px-4 py-3">
                        <Link
                          to={`/datasets/${ds.id}`}
                          className="font-semibold text-slate-900 hover:text-indigo-600"
                        >
                          {ds.name}
                        </Link>
                        {ds.description && (
                          <p className="mt-0.5 line-clamp-1 text-xs text-slate-500">
                            {ds.description}
                          </p>
                        )}
                      </td>
                      <td className="px-4 py-3">
                        <span className="inline-flex rounded-md bg-slate-100 px-2 py-0.5 text-xs font-medium uppercase text-slate-700">
                          {v?.file_format ?? "—"}
                        </span>
                      </td>
                      <td className="px-4 py-3 tabular-nums text-slate-700">
                        {v ? v.row_count.toLocaleString() : "—"}
                      </td>
                      <td className="px-4 py-3 tabular-nums text-slate-700">
                        {v ? v.col_count.toLocaleString() : "—"}
                      </td>
                      <td className="px-4 py-3 tabular-nums text-slate-700">
                        {v ? formatBytes(v.file_size_bytes) : "—"}
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-500 whitespace-nowrap">
                        {formatDateTime(ds.updated_at)}
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex items-center justify-end gap-1">
                          <Link
                            to={`/datasets/${ds.id}`}
                            title="View & preview"
                            className="rounded-md p-1.5 text-slate-500 hover:bg-slate-100 hover:text-indigo-600"
                          >
                            <Eye className="h-4 w-4" />
                          </Link>
                          <button
                            type="button"
                            onClick={() => handleDownload(ds)}
                            title="Download original file"
                            className="rounded-md p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-900"
                          >
                            <Download className="h-4 w-4" />
                          </button>
                          <button
                            type="button"
                            onClick={() => handleDelete(ds)}
                            title="Delete dataset"
                            className="rounded-md p-1.5 text-slate-500 hover:bg-rose-50 hover:text-rose-600"
                          >
                            <Trash2 className="h-4 w-4" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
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
        </div>
      )}

      {/* Upload Modal */}
      {uploadOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4">
          <div className="w-full max-w-lg rounded-2xl border border-slate-200 bg-white p-6 shadow-xl">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-lg font-semibold text-slate-900">
                Upload dataset
              </h2>
              <button
                type="button"
                onClick={resetUploadModal}
                aria-label="Close upload modal"
                className="rounded-md p-1 text-slate-500 hover:bg-slate-100"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <form onSubmit={handleUploadSubmit} className="space-y-4">
              {uploadError && <InlineAlert variant="error" message={uploadError} />}

              <div>
                <label
                  htmlFor="dataset-file"
                  className="mb-1 block text-sm font-medium text-slate-700"
                >
                  File (CSV, XLSX, or JSON)
                </label>
                <input
                  id="dataset-file"
                  type="file"
                  accept=".csv,.xlsx,.json"
                  onChange={(e) => handleFileChange(e.target.files?.[0] ?? null)}
                  className="block w-full rounded-lg border border-slate-300 bg-white text-sm text-slate-600 file:mr-3 file:border-0 file:bg-indigo-50 file:px-3 file:py-2 file:text-sm file:font-medium file:text-indigo-700 hover:file:bg-indigo-100"
                />
                {selectedFile && (
                  <p className="mt-1 text-xs text-slate-500">
                    Selected: {selectedFile.name} ({formatBytes(selectedFile.size)})
                  </p>
                )}
              </div>

              <div>
                <label
                  htmlFor="dataset-name"
                  className="mb-1 block text-sm font-medium text-slate-700"
                >
                  Dataset name
                </label>
                <input
                  id="dataset-name"
                  type="text"
                  maxLength={200}
                  value={datasetName}
                  onChange={(e) => setDatasetName(e.target.value)}
                  placeholder="e.g. Monthly Sales Q4"
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
                />
              </div>

              <div>
                <label
                  htmlFor="dataset-description"
                  className="mb-1 block text-sm font-medium text-slate-700"
                >
                  Description (optional)
                </label>
                <textarea
                  id="dataset-description"
                  rows={2}
                  maxLength={2000}
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="Brief context about this dataset source..."
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
                />
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={resetUploadModal}
                  className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={uploading || !selectedFile}
                  className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
                >
                  {uploading ? "Uploading..." : "Upload"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
