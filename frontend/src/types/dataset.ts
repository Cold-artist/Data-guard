export interface DatasetColumnSummary {
  name: string;
  inferred_type: string;
}

export interface DatasetVersion {
  id: string;
  dataset_id: string;
  version_number: number;
  original_filename: string;
  file_format: "csv" | "xlsx" | "json" | string;
  file_size_bytes: number;
  row_count: number;
  col_count: number;
  columns: DatasetColumnSummary[];
  checksum_sha256: string;
  status: string;
  error_message: string | null;
  uploaded_at: string | null;
}

export interface Dataset {
  id: string;
  name: string;
  description: string | null;
  status: string;
  current_version_id: string | null;
  version_count: number;
  latest_version: DatasetVersion | null;
  versions?: DatasetVersion[];
  created_at: string | null;
  updated_at: string | null;
}

export interface PaginationMeta {
  page: number;
  per_page: number;
  total: number;
  total_pages: number;
}

export interface DatasetPreview {
  dataset_id: string;
  version_id: string;
  version_number: number;
  columns: string[];
  rows: Array<Record<string, unknown>>;
  page: number;
  per_page: number;
  total_rows: number;
  total_pages: number;
}

export interface DimensionDelta {
  base: number | null;
  target: number | null;
  delta: number | null;
}

export interface VersionComparison {
  dataset_id: string;
  base_version: DatasetVersion;
  target_version: DatasetVersion;
  deltas: {
    row_count: number;
    col_count: number;
    file_size_bytes: number;
    overall_score: number | null;
  };
  quality: {
    base: { overall_score: number; classification: string } | null;
    target: { overall_score: number; classification: string } | null;
    dimensions: Record<string, DimensionDelta>;
  };
  schema_diff: {
    has_changes: boolean;
    has_breaking_changes: boolean;
    added_columns: Array<{ name: string; inferred_type: string }>;
    removed_columns: Array<{ name: string; inferred_type: string }>;
    type_changes: Array<{ column: string; from_type: string; to_type: string }>;
    nullability_shifts: Array<{ column: string; from_pct: number; to_pct: number; delta_pct: number }>;
    summary: string;
  };
  issues: {
    base_count: number;
    target_count: number;
    new_issues: Array<{ id: string; title: string; severity: string }>;
    resolved_issues: Array<{ id: string; title: string; severity: string }>;
    persisting_count: number;
  };
  anomalies: {
    base: Record<string, number>;
    target: Record<string, number>;
    base_total: number;
    target_total: number;
  };
}
