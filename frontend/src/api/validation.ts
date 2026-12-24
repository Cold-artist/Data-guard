import { apiRequest } from "./client";
import type {
  IssueSeverity,
  QualityIssueItem,
  RuleType,
  ValidationRule,
  ValidationRunResponse,
} from "../types/validation";

export interface CreateRulePayload {
  name?: string;
  column_name: string;
  rule_type: RuleType;
  config?: Record<string, unknown>;
  severity: IssueSeverity;
  is_active?: boolean;
}

export const validationApi = {
  listRules(datasetId: string) {
    return apiRequest<{ rules: ValidationRule[] }>(
      `/datasets/${datasetId}/rules`
    );
  },

  createRule(datasetId: string, payload: CreateRulePayload) {
    return apiRequest<{ rule: ValidationRule }>(`/datasets/${datasetId}/rules`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  updateRule(
    datasetId: string,
    ruleId: string,
    payload: Partial<Pick<CreateRulePayload, "name" | "config" | "severity" | "is_active">>
  ) {
    return apiRequest<{ rule: ValidationRule }>(
      `/datasets/${datasetId}/rules/${ruleId}`,
      {
        method: "PATCH",
        body: JSON.stringify(payload),
      }
    );
  },

  deleteRule(datasetId: string, ruleId: string) {
    return apiRequest<{ message: string }>(
      `/datasets/${datasetId}/rules/${ruleId}`,
      { method: "DELETE" }
    );
  },

  runValidation(datasetId: string) {
    return apiRequest<ValidationRunResponse>(`/datasets/${datasetId}/validate`, {
      method: "POST",
    });
  },

  getResults(datasetId: string) {
    return apiRequest<{
      dataset_id: string;
      version_id: string;
      issues: QualityIssueItem[];
    }>(`/datasets/${datasetId}/validation-results`);
  },
};
