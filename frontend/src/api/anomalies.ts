import { apiRequest, apiRequestEnvelope } from "./client";
import type {
  AnomalyFeedback,
  AnomalyItem,
  AnomalyMethod,
  AnomalyRunResponse,
  AnomalySummary,
  FeedbackLabel,
} from "../types/anomaly";
import type { PaginationMeta } from "../types/dataset";

export interface RunAnomaliesPayload {
  methods: AnomalyMethod[];
  iqr_multiplier: number;
  z_threshold: number;
  contamination: number;
  include_categorical_features: boolean;
  rare_threshold: number;
}

export const anomaliesApi = {
  async list(
    datasetId: string,
    params?: {
      page?: number;
      per_page?: number;
      method?: string;
      severity?: string;
      column_name?: string;
    }
  ): Promise<{
    items: AnomalyItem[];
    summary: AnomalySummary;
    meta: PaginationMeta;
  }> {
    const q = new URLSearchParams();
    if (params?.page) q.set("page", String(params.page));
    if (params?.per_page) q.set("per_page", String(params.per_page));
    if (params?.method) q.set("method", params.method);
    if (params?.severity) q.set("severity", params.severity);
    if (params?.column_name) q.set("column_name", params.column_name);
    const suffix = q.toString() ? `?${q.toString()}` : "";

    const { data, meta } = await apiRequestEnvelope<
      { items: AnomalyItem[]; summary: AnomalySummary },
      PaginationMeta
    >(`/datasets/${datasetId}/anomalies${suffix}`);

    return {
      items: data.items,
      summary: data.summary,
      meta: meta ?? { page: 1, per_page: 25, total: data.items.length, total_pages: 1 },
    };
  },

  run(datasetId: string, payload: RunAnomaliesPayload) {
    return apiRequest<AnomalyRunResponse>(`/datasets/${datasetId}/anomalies`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  submitFeedback(anomalyId: string, label: FeedbackLabel, comment?: string) {
    return apiRequest<{ feedback: AnomalyFeedback }>(
      `/anomalies/${anomalyId}/feedback`,
      {
        method: "POST",
        body: JSON.stringify({ label, comment }),
      }
    );
  },
};
