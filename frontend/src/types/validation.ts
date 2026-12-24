export type RuleType =
  | "not_null"
  | "unique"
  | "min"
  | "max"
  | "range"
  | "regex"
  | "allowed_values"
  | "data_type"
  | "date_format";

export type IssueSeverity = "Critical" | "High" | "Medium" | "Low";

export interface ValidationRule {
  id: string;
  dataset_id: string;
  name: string | null;
  column_name: string;
  rule_type: RuleType;
  config: Record<string, unknown>;
  severity: IssueSeverity;
  is_active: boolean;
  created_at: string | null;
  updated_at: string | null;
}

export interface ValidationRunResultItem {
  rule: ValidationRule;
  passed: boolean;
  rule_type: RuleType;
  column_name: string;
  checked_count: number;
  affected_count: number;
  failure_pct: number;
  sample_values: unknown[];
  sample_row_refs: number[];
  message: string;
  issue_id: string | null;
}

export interface ValidationRunResponse {
  dataset_id: string;
  version_id: string;
  total_rules: number;
  passed_count: number;
  failed_count: number;
  results: ValidationRunResultItem[];
}

export interface QualityIssueItem {
  id: string;
  dataset_id: string;
  version_id: string;
  rule_id: string | null;
  column_name: string | null;
  category: string;
  title: string;
  description: string;
  severity: IssueSeverity;
  status: string;
  affected_count: number;
  sample_values: unknown[];
  evidence: Record<string, unknown>;
  notes: string | null;
  detected_at: string | null;
  updated_at: string | null;
}
