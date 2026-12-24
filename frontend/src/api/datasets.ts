import { apiRequest, tokenStorage, ApiClientError } from "./client";
import type {
  Dataset,
  DatasetPreview,
  PaginationMeta,
} from "../types/dataset";

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "/api").replace(
  /\/+$/,
  ""
);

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

    const headers = new Headers();
    const token = tokenStorage.getAccess();
    if (token) headers.set("Authorization", `Bearer ${token}`);

    const res = await fetch(`${API_BASE_URL}/datasets${suffix}`, { headers });
    const json = await res.json().catch(() => null);
    if (!res.ok) {
      throw new ApiClientError(
        res.status,
        json?.error ?? {
          code: "request_failed",
          message: `Failed to load datasets (${res.status}).`,
        }
      );
    }
    return { items: json.data as Dataset[], meta: json.meta as PaginationMeta };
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

  async download(id: string, fallbackFilename: string, versionId?: string) {
    const query = versionId ? `?version_id=${encodeURIComponent(versionId)}` : "";
    const headers = new Headers();
    const token = tokenStorage.getAccess();
    if (token) headers.set("Authorization", `Bearer ${token}`);

    const res = await fetch(`${API_BASE_URL}/datasets/${id}/download${query}`, {
      headers,
    });
    if (!res.ok) {
      const json = await res.json().catch(() => null);
      throw new ApiClientError(
        res.status,
        json?.error ?? {
          code: "download_failed",
          message: `Download failed (${res.status}).`,
        }
      );
    }

    const blob = await res.blob();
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
