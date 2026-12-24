import { apiRequest } from "./client";
import type { DashboardSummary } from "../types/dashboard";

export const dashboardApi = {
  summary(params?: { dataset_id?: string; days?: number }) {
    const q = new URLSearchParams();
    if (params?.dataset_id) q.set("dataset_id", params.dataset_id);
    if (params?.days) q.set("days", String(params.days));
    const suffix = q.toString() ? `?${q.toString()}` : "";
    return apiRequest<DashboardSummary>(`/dashboard/summary${suffix}`);
  },
};
