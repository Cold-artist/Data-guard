import { apiDownloadBlob, apiRequest, apiRequestEnvelope } from "./client";
import type {
  Dataset,
  DatasetPreview,
  DatasetVersion,
  PaginationMeta,
  VersionComparison,
} from "../types/dataset";

export const datasetsApi = {
  async list(params?: {
    page?: number;
    per_page?: number;
    search?: string;
    format?: string;
  }): Promise<{ items: Dataset[]; meta: PaginationMeta }> {
    const query = new URLSearchParams();
    if (params?.page) query.set("page", String(params.page));
    if (params?.per_page) query.set("per_page", String(params.per_page));
    if (params?.search?.trim()) query.set("search", params.search.trim());
    if (params?.format) query.set("format", params.format);
    const suffix = query.toString() ? `?${query.toString()}` : "";

    const { data, meta } = await apiRequestEnvelope<Dataset[], PaginationMeta>(
      `/datasets${suffix}`
    );
    return {
      items: data,
      meta: meta ?? { page: 1, per_page: 20, total: data.length, total_pages: 1 },
    };
  },

  upload(file: File, name?: string, description?: string) {
    const formData = new FormData();
    formData.append("file", file);
    if (name?.trim()) formData.append("name", name.trim());
    if (description?.trim()) formData.append("description", description.trim());

    return apiRequest<{ dataset: Dataset }>("/datasets", {
      method: "POST",
      body: formData,
    });
  },

  detail(id: string) {
    return apiRequest<{ dataset: Dataset }>(`/datasets/${id}`);
  },

  update(id: string, payload: { name?: string; description?: string | null }) {
    return apiRequest<{ dataset: Dataset }>(`/datasets/${id}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  remove(id: string) {
    return apiRequest<{ message: string }>(`/datasets/${id}`, {
      method: "DELETE",
    });
  },

  preview(id: string, page = 1, perPage = 25, versionId?: string) {
    const query = new URLSearchParams({
      page: String(page),
      per_page: String(perPage),
    });
    if (versionId) query.set("version_id", versionId);
    return apiRequest<DatasetPreview>(`/datasets/${id}/preview?${query}`);
  },

  uploadVersion(datasetId: string, file: File) {
    const formData = new FormData();
    formData.append("file", file);
    return apiRequest<{
      dataset: Dataset;
      version: DatasetVersion;
      schema_diff: VersionComparison["schema_diff"] | null;
    }>(`/datasets/${datasetId}/versions`, {
      method: "POST",
      body: formData,
    });
  },

  compareVersions(datasetId: string, baseVersionId: string, targetVersionId: string) {
    const q = new URLSearchParams({
      base_version_id: baseVersionId,
      target_version_id: targetVersionId,
    });
    return apiRequest<{ comparison: VersionComparison }>(
      `/datasets/${datasetId}/compare?${q.toString()}`
    );
  },

  async download(id: string, fallbackFilename: string, versionId?: string) {
    const query = versionId ? `?version_id=${encodeURIComponent(versionId)}` : "";
    const blob = await apiDownloadBlob(`/datasets/${id}/download${query}`);
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = fallbackFilename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  },
};
