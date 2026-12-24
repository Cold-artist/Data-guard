import { apiRequest } from "./client";
import type { DimensionKey, QualitySummaryResponse } from "../types/quality";

export interface RunQualityPayload {
  weights?: Partial<Record<DimensionKey, number>>;
  max_age_days?: number;
  timeliness_column?: string | null;
  column_weights?: Record<string, number>;
}

export const qualityApi = {
  get(datasetId: string, versionId?: string) {
    const query = versionId ? `?version_id=${encodeURIComponent(versionId)}` : "";
    return apiRequest<QualitySummaryResponse>(
      `/datasets/${datasetId}/quality${query}`
    );
  },

  run(datasetId: string, payload: RunQualityPayload = {}, versionId?: string) {
    const query = versionId ? `?version_id=${encodeURIComponent(versionId)}` : "";
    return apiRequest<QualitySummaryResponse>(
      `/datasets/${datasetId}/quality${query}`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      }
    );
  },
};
