import { apiDownloadBlob, apiRequest } from "./client";

export interface ReportSummaryPayload {
  generated_at: string;
  dataset: {
    id: string;
    name: string;
    description: string | null;
    version_number: number;
    original_filename: string;
    file_format: string;
    row_count: number;
    col_count: number;
    file_size_bytes: number;
  };
  profile: {
    duplicate_row_count: number;
    duplicate_row_pct: number;
    missing_cell_count: number;
    missing_cell_pct: number;
  } | null;
  quality_assessment: {
    overall_score: number;
    classification: string;
    available_dimensions_count: number;
    dimensions: Record<string, { available: boolean; score: number | null; reason: string }>;
  } | null;
  issues: Array<{ id: string; title: string; severity: string; status: string }>;
  anomalies: Array<{ id: string; column_name: string; method: string; severity: string; explanation: string }>;
  drift: {
    overall_status: string;
    drifted_columns_count: number;
    schema_diff: { summary: string };
  } | null;
  recommendations: string[];
}

export const reportsApi = {
  preview(datasetId: string) {
    return apiRequest<{ report: ReportSummaryPayload }>(
      `/reports/${datasetId}?format=json`
    );
  },

  async download(datasetId: string, format: "pdf" | "csv" | "json", datasetName: string) {
    const safeName = datasetName.replace(/[^a-zA-Z0-9_-]/g, "_");
    const q = format === "json" ? "format=json&download=true" : `format=${format}`;
    const blob = await apiDownloadBlob(`/reports/${datasetId}?${q}`);
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `dataguard_${safeName}.${format}`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  },
};
