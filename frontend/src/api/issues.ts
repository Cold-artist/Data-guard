import { apiRequest, apiRequestEnvelope } from "./client";
import type { PaginationMeta } from "../types/dataset";
import type { IssueRecord, IssueStatus } from "../types/issue";

export const issuesApi = {
  async list(params?: {
    page?: number;
    per_page?: number;
    dataset_id?: string;
    severity?: string;
    status?: string;
    search?: string;
  }): Promise<{ items: IssueRecord[]; meta: PaginationMeta }> {
    const q = new URLSearchParams();
    if (params?.page) q.set("page", String(params.page));
    if (params?.per_page) q.set("per_page", String(params.per_page));
    if (params?.dataset_id) q.set("dataset_id", params.dataset_id);
    if (params?.severity) q.set("severity", params.severity);
    if (params?.status) q.set("status", params.status);
    if (params?.search?.trim()) q.set("search", params.search.trim());
    const suffix = q.toString() ? `?${q.toString()}` : "";

    const { data, meta } = await apiRequestEnvelope<IssueRecord[], PaginationMeta>(
      `/issues${suffix}`
    );
    return {
      items: data,
      meta: meta ?? { page: 1, per_page: 20, total: data.length, total_pages: 1 },
    };
  },

  detail(id: string) {
    return apiRequest<{ issue: IssueRecord }>(`/issues/${id}`);
  },

  update(id: string, payload: { status?: IssueStatus; notes?: string | null }) {
    return apiRequest<{ issue: IssueRecord }>(`/issues/${id}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },
};
