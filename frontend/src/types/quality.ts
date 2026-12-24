export type DimensionKey =
  | "completeness"
  | "uniqueness"
  | "validity"
  | "consistency"
  | "timeliness";

export interface DimensionResult {
  available: boolean;
  score: number | null;
  reason: string;
  details: Record<string, unknown>;
}

export interface QualityAssessment {
  id: string;
  dataset_id: string;
  version_id: string;
  overall_score: number;
  classification: "Excellent" | "Good" | "Needs Attention" | "Poor" | string;
  available_dimensions_count: number;
  dimensions: Record<DimensionKey, DimensionResult>;
  weights: Record<DimensionKey, number>;
  config: {
    max_age_days?: number;
    timeliness_column?: string | null;
    accuracy_note?: string;
    column_weights?: Record<string, number>;
  };
  created_at: string | null;
}

export interface QualityHistoryItem {
  id: string;
  overall_score: number;
  classification: string;
  available_dimensions_count: number;
  created_at: string | null;
}

export interface QualitySummaryResponse {
  computed: boolean;
  dataset_id?: string;
  version_id?: string;
  assessment: QualityAssessment | null;
  history: QualityHistoryItem[];
  column_weights?: Record<string, number>;
}
