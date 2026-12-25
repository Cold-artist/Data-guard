import type { IssueSeverity, ValidationRule } from "./validation";

export type IssueStatus = "Open" | "Investigating" | "Resolved" | "Ignored";

export interface IssueRecord {
  id: string;
  dataset_id: string;
  dataset_name?: string;
  version_id: string;
  rule_id: string | null;
  column_name: string | null;
  category: string;
  title: string;
  description: string;
  severity: IssueSeverity;
  status: IssueStatus;
  affected_count: number;
  sample_values: unknown[];
  evidence: Record<string, unknown>;
  notes: string | null;
  detected_at: string | null;
  updated_at: string | null;
  suggested_steps?: string[];
  rule?: ValidationRule | null;
  investigation?: {
    root_cause_category: string;
    magnitude: string;
    related_failed_rules: Array<{
      id: string;
      title: string;
      severity: string;
      category: string;
    }>;
    drift_signal: {
      status: string;
      psi: number | null;
      explanation: string;
      assessed_at: string | null;
    } | null;
  };
}
