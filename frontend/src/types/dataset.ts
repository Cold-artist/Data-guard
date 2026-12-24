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
