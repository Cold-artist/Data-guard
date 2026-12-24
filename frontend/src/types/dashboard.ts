export interface DashboardKpis {
  total_datasets: number;
  total_records: number;
  average_quality_score: number | null;
  open_issues_count: number;
  critical_high_issues_count: number;
  total_anomalies: number;
}

export interface QualityTrendPoint {
  id: string;
  dataset_id: string;
  dataset_name: string;
  overall_score: number;
  classification: string;
  created_at: string | null;
}

export interface ActivityItem {
  type: "dataset_uploaded" | "quality_assessed" | "issue_detected" | string;
  id: string;
  dataset_id: string;
  title: string;
  detail: string;
  timestamp: string | null;
  link: string;
}

export interface DashboardSummary {
  kpis: DashboardKpis;
  quality_trends: QualityTrendPoint[];
  issues_by_severity: Record<string, number>;
  issues_by_status: Record<string, number>;
  anomalies_by_method: Record<string, number>;
  recent_activity: ActivityItem[];
}
