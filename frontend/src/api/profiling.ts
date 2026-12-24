import { apiRequest } from "./client";
import type { DatasetProfileResponse } from "../types/profile";

export const profilingApi = {
  get(datasetId: string, versionId?: string) {
    const query = versionId ? `?version_id=${encodeURIComponent(versionId)}` : "";
    return apiRequest<DatasetProfileResponse>(
      `/datasets/${datasetId}/profile${query}`
    );
  },

  run(datasetId: string, versionId?: string) {
    const query = versionId ? `?version_id=${encodeURIComponent(versionId)}` : "";
    return apiRequest<DatasetProfileResponse>(
      `/datasets/${datasetId}/profile${query}`,
      { method: "POST" }
    );
  },
};
