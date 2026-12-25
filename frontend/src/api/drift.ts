import { apiRequest } from "./client";
import type { DriftAssessment } from "../types/drift";

export const driftApi = {
  compare(payload: {
    reference_dataset_id: string;
    current_dataset_id: string;
    reference_version_id?: string;
    current_version_id?: string;
    nullability_shift_threshold?: number;
  }) {
    return apiRequest<{ assessment: DriftAssessment }>("/drift/compare", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  history(datasetId?: string) {
    const query = datasetId ? `?dataset_id=${encodeURIComponent(datasetId)}` : "";
    return apiRequest<{ items: DriftAssessment[] }>(`/drift/history${query}`);
  },
};
