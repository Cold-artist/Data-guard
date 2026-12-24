export interface HistogramBin {
  label: string;
  start: number;
  end: number;
  count: number;
}

export interface FrequencyItem {
  value: string;
  count: number;
  pct: number;
}

export interface DateBin {
  label: string;
  count: number;
}

export interface ColumnStats {
  all_null?: boolean;
  constant?: boolean;
  is_constant?: boolean;
  is_high_cardinality?: boolean;
  sample_values?: unknown[];
  // Numeric
  mean?: number | null;
  median?: number | null;
  std?: number | null;
  min?: number | null;
  max?: number | null;
  q25?: number | null;
  q75?: number | null;
  iqr?: number | null;
  zeros_count?: number;
  negatives_count?: number;
  skewness?: number | null;
  histogram?: HistogramBin[];
  // Categorical / string
  top_values?: FrequencyItem[];
  other_count?: number;
  avg_length?: number;
  min_length?: number;
  max_length?: number;
  empty_string_count?: number;
  // Datetime
  earliest?: string | null;
  latest?: string | null;
  date_range_days?: number;
  invalid_parse_count?: number;
  distribution?: DateBin[];
}

export interface ColumnProfile {
  id: string;
  version_id: string;
  name: string;
  position: number;
  inferred_type: string;
  non_null_count: number;
  missing_count: number;
  missing_pct: number;
  unique_count: number;
  cardinality_ratio: number;
  completeness_pct: number;
  uniqueness_pct: number;
  stats: ColumnStats;
  importance_weight: number;
}

export interface DatasetProfileOverview {
  id: string;
  dataset_id: string;
  version_id: string;
  row_count: number;
  col_count: number;
  memory_bytes: number;
  duplicate_row_count: number;
  duplicate_row_pct: number;
  total_cells: number;
  missing_cell_count: number;
  missing_cell_pct: number;
  type_breakdown: Record<string, number>;
  computed_at: string | null;
}

export interface DatasetProfileResponse {
  computed: boolean;
  dataset_id?: string;
  version_id?: string;
  overview: DatasetProfileOverview | null;
  columns: ColumnProfile[];
}
