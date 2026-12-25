import type { PaginationMeta } from "./dataset";

export type AnomalyMethod = "iqr" | "zscore" | "isoforest" | "categorical";

export type FeedbackLabel = "true_positive" | "false_positive" | "needs_investigation";

export interface AnomalyFeedback {
  id: string;
  anomaly_id: string;
  label: FeedbackLabel;
  comment: string | null;
  updated_at: string | null;
}

export interface FeedbackSummary {
  true_positive: number;
  false_positive: number;
  needs_investigation: number;
  unreviewed: number;
  false_positive_rate: number | null;
}

export interface AnomalyItem {
  id: string;
  dataset_id: string;
  version_id: string;
  method: AnomalyMethod | string;
  params: Record<string, unknown>;
  row_ref: number | null;
  column_name: string;
  detected_value: string | null;
  score: number | null;
  severity: "Critical" | "High" | "Medium" | "Low";
  is_rule_violation: boolean;
  explanation: string;
  evidence: Record<string, unknown>;
  detected_at: string | null;
  feedback?: AnomalyFeedback | null;
}

export interface AnomalySummary {
  total: number;
  by_method: Record<string, number>;
  by_severity: Record<string, number>;
  by_column: Array<{ column: string; count: number }>;
  feedback_summary?: FeedbackSummary;
}

export interface SkippedColumnNotice {
  column: string;
  method: string;
  reason: string;
  truncated?: boolean;
}

export interface MlDiagnostics {
  enabled: boolean;
  sample_size: number;
  contamination: number;
  numeric_features: string[];
  categorical_features: string[];
  dropped_features: Array<{ column: string; reason: string }>;
  preprocessing: string[];
  expected_flagged: number;
  actual_flagged: number;
  skipped_reason?: string;
}

export interface AnomalyListResponse {
  items: AnomalyItem[];
  summary: AnomalySummary;
  meta: PaginationMeta;
}

export interface AnomalyRunResponse {
  dataset_id: string;
  version_id: string;
  methods: string[];
  evaluated_columns: string[];
  skipped: SkippedColumnNotice[];
  detected_count: number;
  ml_diagnostics?: MlDiagnostics | null;
  summary: AnomalySummary;
}
