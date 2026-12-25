export interface SchemaColumnChange {
  name: string;
  inferred_type: string;
}

export interface SchemaTypeChange {
  column: string;
  from_type: string;
  to_type: string;
}

export interface SchemaNullabilityShift {
  column: string;
  from_pct: number;
  to_pct: number;
  delta_pct: number;
}

export interface SchemaDiff {
  has_changes: boolean;
  has_breaking_changes: boolean;
  added_columns: SchemaColumnChange[];
  removed_columns: SchemaColumnChange[];
  type_changes: SchemaTypeChange[];
  nullability_shifts: SchemaNullabilityShift[];
  summary: string;
}

export interface DistributionBin {
  label: string;
  reference_pct: number;
  current_pct: number;
}

export interface ColumnDriftResult {
  column: string;
  data_type: string;
  status: "No Drift" | "Moderate Drift" | "Significant Drift" | "Type Mismatch" | "Skipped" | string;
  psi: number | null;
  js_divergence: number | null;
  ks_stat: number | null;
  chi2_stat: number | null;
  p_value: number | null;
  reference_mean?: number | null;
  current_mean?: number | null;
  distribution: DistributionBin[];
  explanation: string;
}

export interface DriftAssessment {
  id: string;
  dataset_id: string;
  reference_dataset_id: string | null;
  reference_dataset_name?: string;
  current_dataset_name?: string;
  reference_version_id: string;
  current_version_id: string;
  overall_status: string;
  evaluated_columns_count: number;
  drifted_columns_count: number;
  schema_diff: SchemaDiff;
  columns: ColumnDriftResult[];
  created_at: string | null;
}
