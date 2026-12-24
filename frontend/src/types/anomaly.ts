import type { PaginationMeta } from "./dataset";

export interface AnomalyItem {
  id: string;
  dataset_id: string;
  version_id: string;
  method: "iqr" | "zscore" | string;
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
}

export interface AnomalySummary {
  total: number;
  by_method: Record<string, number>;
  by_severity: Record<string, number>;
  by_column: Array<{ column: string; count: number }>;
}

export interface SkippedColumnNotice {
  column: string;
  method: string;
  reason: string;
  truncated?: boolean;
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
  summary: AnomalySummary;
}
