import { CheckCircle2, Play, Plus, Trash2, XCircle } from "lucide-react";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { ApiClientError } from "../api/client";
import { validationApi } from "../api/validation";
import { EmptyState, InlineAlert, LoadingState } from "./States";
import type {
  IssueSeverity,
  QualityIssueItem,
  RuleType,
  ValidationRule,
  ValidationRunResponse,
} from "../types/validation";

const RULE_TYPE_LABELS: Record<RuleType, string> = {
  not_null: "Not Null",
  unique: "Unique",
  min: "Minimum Value",
  max: "Maximum Value",
  range: "Numeric Range",
  regex: "Regex Pattern",
  allowed_values: "Allowed Values",
  data_type: "Data Type",
  date_format: "Date Format",
};

const SEVERITY_BADGE: Record<IssueSeverity, string> = {
  Critical: "bg-rose-100 text-rose-800 border-rose-200",
  High: "bg-orange-100 text-orange-800 border-orange-200",
  Medium: "bg-amber-100 text-amber-800 border-amber-200",
  Low: "bg-slate-100 text-slate-700 border-slate-200",
};

export function ValidationRulesSection({
  datasetId,
  columns,
}: {
  datasetId: string;
  columns: string[];
}) {
  const [rules, setRules] = useState<ValidationRule[]>([]);
  const [issues, setIssues] = useState<QualityIssueItem[]>([]);
  const [lastRun, setLastRun] = useState<ValidationRunResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [columnName, setColumnName] = useState(columns[0] ?? "");
  const [ruleType, setRuleType] = useState<RuleType>("not_null");
  const [severity, setSeverity] = useState<IssueSeverity>("Medium");
  const [minVal, setMinVal] = useState("");
  const [maxVal, setMaxVal] = useState("");
  const [pattern, setPattern] = useState("");
  const [allowedValues, setAllowedValues] = useState("");
  const [expectedType, setExpectedType] = useState("integer");
  const [dateFormat, setDateFormat] = useState("%Y-%m-%d");
  const [creating, setCreating] = useState(false);

  useEffect(() => {
    if (columns.length > 0 && !columns.includes(columnName)) {
      setColumnName(columns[0]);
    }
  }, [columns, columnName]);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [rulesRes, resultsRes] = await Promise.all([
        validationApi.listRules(datasetId),
        validationApi.getResults(datasetId),
      ]);
      setRules(rulesRes.rules);
      setIssues(resultsRes.issues);
    } catch (err) {
      setError(
        err instanceof ApiClientError
          ? err.message
          : "Failed to load validation rules."
      );
    } finally {
      setLoading(false);
    }
  }, [datasetId]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleCreateRule = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    const config: Record<string, unknown> = {};
    if (ruleType === "min") {
      config.min_value = Number(minVal);
    } else if (ruleType === "max") {
      config.max_value = Number(maxVal);
    } else if (ruleType === "range") {
      config.min_value = Number(minVal);
      config.max_value = Number(maxVal);
    } else if (ruleType === "regex") {
      config.pattern = pattern;
    } else if (ruleType === "allowed_values") {
      config.values = allowedValues
        .split(",")
        .map((v) => v.trim())
        .filter(Boolean);
    } else if (ruleType === "data_type") {
      config.expected_type = expectedType;
    } else if (ruleType === "date_format") {
      config.format = dateFormat.trim();
    }

    setCreating(true);
    try {
      await validationApi.createRule(datasetId, {
        column_name: columnName,
        rule_type: ruleType,
        severity,
        config,
      });
      setMinVal("");
      setMaxVal("");
      setPattern("");
      setAllowedValues("");
      await loadAll();
    } catch (err) {
      setError(
        err instanceof ApiClientError ? err.message : "Failed to create rule."
      );
    } finally {
      setCreating(false);
    }
  };

  const handleToggleRule = async (rule: ValidationRule) => {
    setError(null);
    try {
      await validationApi.updateRule(datasetId, rule.id, {
        is_active: !rule.is_active,
      });
      await loadAll();
    } catch (err) {
      setError(
        err instanceof ApiClientError ? err.message : "Failed to update rule."
      );
    }
  };

  const handleDeleteRule = async (ruleId: string) => {
    setError(null);
    try {
      await validationApi.deleteRule(datasetId, ruleId);
      await loadAll();
    } catch (err) {
      setError(
        err instanceof ApiClientError ? err.message : "Failed to delete rule."
      );
    }
  };

  const handleRunValidation = async () => {
    setRunning(true);
    setError(null);
    try {
      const summary = await validationApi.runValidation(datasetId);
      setLastRun(summary);
      const res = await validationApi.getResults(datasetId);
      setIssues(res.issues);
    } catch (err) {
      setError(
        err instanceof ApiClientError ? err.message : "Validation run failed."
      );
    } finally {
      setRunning(false);
    }
  };

  if (loading) return <LoadingState label="Loading validation rules..." />;

  return (
    <div className="space-y-6">
      {error && <InlineAlert variant="error" message={error} />}

      {/* Add Rule Form */}
      <form
        onSubmit={handleCreateRule}
        className="rounded-xl border border-slate-200 bg-white p-5 space-y-4"
      >
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-base font-semibold text-slate-900">
              Add Validation Rule
            </h2>
            <p className="text-xs text-slate-500">
              Failed rules generate tracked quality issues with sample offending values.
            </p>
          </div>
          <button
            type="button"
            onClick={handleRunValidation}
            disabled={running || rules.length === 0}
            className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            <Play className="h-4 w-4" />
            {running ? "Validating..." : "Run validation"}
          </button>
        </div>

        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <label
              htmlFor="rule-column"
              className="mb-1 block text-xs font-medium text-slate-600"
            >
              Column
            </label>
            {columns.length > 0 ? (
              <select
                id="rule-column"
                value={columnName}
                onChange={(e) => setColumnName(e.target.value)}
                className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-sm"
              >
                {columns.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            ) : (
              <input
                id="rule-column"
                required
                value={columnName}
                onChange={(e) => setColumnName(e.target.value)}
                placeholder="Column name"
                className="w-full rounded-lg border border-slate-300 px-2.5 py-2 text-sm"
              />
            )}
          </div>

          <div>
            <label
              htmlFor="rule-type"
              className="mb-1 block text-xs font-medium text-slate-600"
            >
              Rule Type
            </label>
            <select
              id="rule-type"
              value={ruleType}
              onChange={(e) => setRuleType(e.target.value as RuleType)}
              className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-sm"
            >
              {(Object.keys(RULE_TYPE_LABELS) as RuleType[]).map((key) => (
                <option key={key} value={key}>
                  {RULE_TYPE_LABELS[key]}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label
              htmlFor="rule-severity"
              className="mb-1 block text-xs font-medium text-slate-600"
            >
              Severity
            </label>
            <select
              id="rule-severity"
              value={severity}
              onChange={(e) => setSeverity(e.target.value as IssueSeverity)}
              className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-sm"
            >
              <option value="Critical">Critical</option>
              <option value="High">High</option>
              <option value="Medium">Medium</option>
              <option value="Low">Low</option>
            </select>
          </div>

          <div className="flex items-end">
            <button
              type="submit"
              disabled={creating || !columnName.trim()}
              className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg bg-slate-900 px-4 py-2 text-sm font-semibold text-white hover:bg-slate-800 disabled:opacity-50"
            >
              <Plus className="h-4 w-4" />
              {creating ? "Adding..." : "Add rule"}
            </button>
          </div>
        </div>

        {/* Dynamic Rule Parameters */}
        {(ruleType === "min" || ruleType === "range") && (
          <div className="max-w-xs inline-block mr-3">
            <label htmlFor="rule-min" className="mb-1 block text-xs font-medium text-slate-600">
              Minimum value
            </label>
            <input
              id="rule-min"
              type="number"
              step="any"
              required
              value={minVal}
              onChange={(e) => setMinVal(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm"
            />
          </div>
        )}
        {(ruleType === "max" || ruleType === "range") && (
          <div className="max-w-xs inline-block">
            <label htmlFor="rule-max" className="mb-1 block text-xs font-medium text-slate-600">
              Maximum value
            </label>
            <input
              id="rule-max"
              type="number"
              step="any"
              required
              value={maxVal}
              onChange={(e) => setMaxVal(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm"
            />
          </div>
        )}
        {ruleType === "regex" && (
          <div className="max-w-md">
            <label htmlFor="rule-regex" className="mb-1 block text-xs font-medium text-slate-600">
              Regex pattern
            </label>
            <input
              id="rule-regex"
              type="text"
              required
              value={pattern}
              onChange={(e) => setPattern(e.target.value)}
              placeholder="^[^@]+@[^@]+\.[^@]+$"
              className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm font-mono"
            />
          </div>
        )}
        {ruleType === "allowed_values" && (
          <div className="max-w-md">
            <label htmlFor="rule-allowed" className="mb-1 block text-xs font-medium text-slate-600">
              Allowed values (comma-separated)
            </label>
            <input
              id="rule-allowed"
              type="text"
              required
              value={allowedValues}
              onChange={(e) => setAllowedValues(e.target.value)}
              placeholder="open, closed, pending"
              className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm"
            />
          </div>
        )}
        {ruleType === "data_type" && (
          <div className="max-w-xs">
            <label htmlFor="rule-dtype" className="mb-1 block text-xs font-medium text-slate-600">
              Expected data type
            </label>
            <select
              id="rule-dtype"
              value={expectedType}
              onChange={(e) => setExpectedType(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm"
            >
              <option value="integer">integer</option>
              <option value="float">float</option>
              <option value="numeric">numeric</option>
              <option value="boolean">boolean</option>
              <option value="datetime">datetime</option>
              <option value="string">string</option>
            </select>
          </div>
        )}
        {ruleType === "date_format" && (
          <div className="max-w-xs">
            <label htmlFor="rule-dfmt" className="mb-1 block text-xs font-medium text-slate-600">
              strptime format
            </label>
            <input
              id="rule-dfmt"
              type="text"
              required
              value={dateFormat}
              onChange={(e) => setDateFormat(e.target.value)}
              placeholder="%Y-%m-%d"
              className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm font-mono"
            />
          </div>
        )}
      </form>

      {/* Latest Run Summary */}
      {lastRun && (
        <section className="rounded-xl border border-slate-200 bg-white p-5 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-sm font-semibold text-slate-900">
              Latest Validation Run
            </h3>
            <span className="text-xs text-slate-500">
              {lastRun.passed_count} passed · {lastRun.failed_count} failed (of {lastRun.total_rules})
            </span>
          </div>
          <div className="space-y-2">
            {lastRun.results.map((res) => (
              <div
                key={res.rule.id}
                className={`flex items-start justify-between gap-3 rounded-lg border px-3.5 py-2.5 text-sm ${
                  res.passed
                    ? "border-emerald-200 bg-emerald-50/60"
                    : "border-rose-200 bg-rose-50/60"
                }`}
              >
                <div className="flex items-start gap-2">
                  {res.passed ? (
                    <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />
                  ) : (
                    <XCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
                  )}
                  <div>
                    <p className="font-medium text-slate-900">
                      {res.column_name} · {RULE_TYPE_LABELS[res.rule_type]}
                    </p>
                    <p className="text-xs text-slate-600">{res.message}</p>
                    {!res.passed && res.sample_values.length > 0 && (
                      <p className="mt-1 text-[11px] text-slate-500">
                        Samples: {res.sample_values.slice(0, 5).map(String).join(", ")}
                      </p>
                    )}
                  </div>
                </div>
                <span className="text-xs font-semibold tabular-nums text-slate-600">
                  {res.affected_count} affected
                </span>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Configured Rules Table */}
      {rules.length === 0 ? (
        <EmptyState
          title="No validation rules configured"
          description="Create a rule above (Not Null, Unique, Range, Regex, Allowed Values, Data Type, or Date Format) and run validation."
        />
      ) : (
        <section className="overflow-hidden rounded-xl border border-slate-200 bg-white">
          <div className="border-b border-slate-200 px-5 py-3">
            <h3 className="text-sm font-semibold text-slate-900">
              Configured Rules ({rules.length})
            </h3>
          </div>
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-sm">
              <thead className="bg-slate-50 text-left text-xs font-semibold uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-2.5">Column</th>
                  <th className="px-4 py-2.5">Rule</th>
                  <th className="px-4 py-2.5">Config</th>
                  <th className="px-4 py-2.5">Severity</th>
                  <th className="px-4 py-2.5">Status</th>
                  <th className="px-4 py-2.5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {rules.map((rule) => (
                  <tr key={rule.id}>
                    <td className="px-4 py-2.5 font-medium text-slate-900">
                      {rule.column_name}
                    </td>
                    <td className="px-4 py-2.5 text-slate-700">
                      {RULE_TYPE_LABELS[rule.rule_type] ?? rule.rule_type}
                    </td>
                    <td className="px-4 py-2.5 font-mono text-xs text-slate-500">
                      {Object.keys(rule.config).length > 0
                        ? JSON.stringify(rule.config)
                        : "—"}
                    </td>
                    <td className="px-4 py-2.5">
                      <span
                        className={`rounded-full border px-2 py-0.5 text-xs font-semibold ${SEVERITY_BADGE[rule.severity]}`}
                      >
                        {rule.severity}
                      </span>
                    </td>
                    <td className="px-4 py-2.5">
                      <button
                        type="button"
                        onClick={() => handleToggleRule(rule)}
                        className={`rounded-full px-2 py-0.5 text-xs font-medium ${
                          rule.is_active
                            ? "bg-emerald-50 text-emerald-700"
                            : "bg-slate-100 text-slate-500"
                        }`}
                      >
                        {rule.is_active ? "Active" : "Paused"}
                      </button>
                    </td>
                    <td className="px-4 py-2.5 text-right">
                      <button
                        type="button"
                        onClick={() => handleDeleteRule(rule.id)}
                        title="Delete rule"
                        className="rounded-md p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {/* Persisted Validation Issues */}
      {issues.length > 0 && (
        <section className="overflow-hidden rounded-xl border border-slate-200 bg-white">
          <div className="border-b border-slate-200 px-5 py-3">
            <h3 className="text-sm font-semibold text-slate-900">
              Recorded Validation Issues ({issues.length})
            </h3>
          </div>
          <div className="divide-y divide-slate-100">
            {issues.map((issue) => (
              <div key={issue.id} className="px-5 py-3 flex flex-wrap items-center justify-between gap-2 text-sm">
                <div>
                  <p className="font-medium text-slate-900">{issue.title}</p>
                  <p className="text-xs text-slate-500">{issue.description}</p>
                </div>
                <div className="flex items-center gap-2">
                  <span
                    className={`rounded-full border px-2 py-0.5 text-xs font-semibold ${SEVERITY_BADGE[issue.severity]}`}
                  >
                    {issue.severity}
                  </span>
                  <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-700">
                    {issue.status}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
