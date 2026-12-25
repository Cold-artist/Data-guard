import { ArrowLeft, Save } from "lucide-react";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Link, useParams } from "react-router-dom";
import { ApiClientError } from "../api/client";
import { issuesApi } from "../api/issues";
import { ErrorState, InlineAlert, LoadingState } from "../components/States";
import type { IssueRecord, IssueStatus } from "../types/issue";
import { formatDateTime } from "../utils/format";

export function IssueDetailPage() {
  const { id } = useParams<{ id: string }>();
  const [issue, setIssue] = useState<IssueRecord | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [status, setStatus] = useState<IssueStatus>("Open");
  const [notes, setNotes] = useState("");
  const [saving, setSaving] = useState(false);
  const [feedback, setFeedback] = useState<{
    variant: "success" | "error";
    message: string;
  } | null>(null);

  const loadIssue = useCallback(async () => {
    if (!id) return;
    setLoading(true);
    setError(null);
    try {
      const { issue: data } = await issuesApi.detail(id);
      setIssue(data);
      setStatus(data.status);
      setNotes(data.notes ?? "");
    } catch (err) {
      setError(
        err instanceof ApiClientError ? err.message : "Failed to load issue."
      );
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    loadIssue();
  }, [loadIssue]);

  const handleSave = async (e: FormEvent) => {
    e.preventDefault();
    if (!issue) return;
    setSaving(true);
    setFeedback(null);
    try {
      const { issue: updated } = await issuesApi.update(issue.id, {
        status,
        notes: notes.trim() || null,
      });
      setIssue(updated);
      setFeedback({ variant: "success", message: "Issue updated successfully." });
    } catch (err) {
      setFeedback({
        variant: "error",
        message:
          err instanceof ApiClientError ? err.message : "Failed to update issue.",
      });
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <LoadingState label="Loading issue details..." />;
  if (error || !issue) {
    return (
      <div className="space-y-4">
        <Link
          to="/issues"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-slate-900"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Issues
        </Link>
        <ErrorState message={error ?? "Issue not found."} onRetry={loadIssue} />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="space-y-1">
        <Link
          to="/issues"
          className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-500 hover:text-slate-900"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Issues
        </Link>
        <h1 className="text-2xl font-bold text-slate-900">{issue.title}</h1>
        <p className="text-sm text-slate-600">{issue.description}</p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <p className="text-xs font-medium uppercase text-slate-500">Dataset</p>
          <Link
            to={`/datasets/${issue.dataset_id}`}
            className="mt-1 block text-sm font-semibold text-indigo-600 hover:underline"
          >
            {issue.dataset_name ?? issue.dataset_id}
          </Link>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <p className="text-xs font-medium uppercase text-slate-500">Column</p>
          <p className="mt-1 font-mono text-sm font-semibold text-slate-900">
            {issue.column_name ?? "—"}
          </p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <p className="text-xs font-medium uppercase text-slate-500">Affected Rows</p>
          <p className="mt-1 text-xl font-bold tabular-nums text-slate-900">
            {issue.affected_count.toLocaleString()}
          </p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4">
          <p className="text-xs font-medium uppercase text-slate-500">Severity &amp; Detected</p>
          <p className="mt-1 text-sm font-semibold text-slate-900">
            {issue.severity}
          </p>
          <p className="text-xs text-slate-500">{formatDateTime(issue.detected_at)}</p>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          {/* Intelligent Investigation Context */}
          {issue.investigation && (
            <section className="rounded-xl border border-indigo-200 bg-indigo-50/40 p-5 space-y-3 text-sm">
              <h2 className="text-base font-semibold text-indigo-950">
                Evidence-Based Investigation Context
              </h2>
              <div className="grid gap-3 sm:grid-cols-2 text-xs">
                <div>
                  <span className="font-semibold text-slate-600 uppercase">Root Cause Category:</span>{" "}
                  <span className="rounded bg-white px-2 py-0.5 font-medium text-indigo-800 border border-indigo-200">
                    {issue.investigation.root_cause_category.replace(/_/g, " ")}
                  </span>
                </div>
                <div>
                  <span className="font-semibold text-slate-600 uppercase">Magnitude:</span>{" "}
                  <span className="text-slate-800">{issue.investigation.magnitude}</span>
                </div>
              </div>
              {issue.investigation.drift_signal && (
                <div className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900">
                  <strong>Correlated Drift Signal:</strong> {issue.investigation.drift_signal.status} (PSI=
                  {issue.investigation.drift_signal.psi ?? "—"}) —{" "}
                  {issue.investigation.drift_signal.explanation}
                </div>
              )}
              {issue.investigation.related_failed_rules.length > 0 && (
                <div className="text-xs">
                  <p className="font-semibold text-slate-600 uppercase mb-1">
                    Related Open Issues on Same Column
                  </p>
                  <ul className="space-y-1">
                    {issue.investigation.related_failed_rules.map((r) => (
                      <li key={r.id}>
                        <Link
                          to={`/issues/${r.id}`}
                          className="text-indigo-700 hover:underline font-medium"
                        >
                          {r.title}
                        </Link>{" "}
                        <span className="text-slate-500">({r.severity})</span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </section>
          )}

          {/* Sample Affected Values */}
          <section className="rounded-xl border border-slate-200 bg-white p-5 space-y-3">
            <h2 className="text-base font-semibold text-slate-900">
              Sample Affected Values
            </h2>
            {issue.sample_values.length === 0 ? (
              <p className="text-sm text-slate-500">No sample values recorded.</p>
            ) : (
              <div className="flex flex-wrap gap-2">
                {issue.sample_values.map((val, idx) => (
                  <span
                    key={`${issue.id}-s-${idx}`}
                    className="rounded-md border border-rose-200 bg-rose-50 px-2.5 py-1 font-mono text-xs text-rose-800"
                  >
                    {val === null ? "null" : String(val)}
                  </span>
                ))}
              </div>
            )}
          </section>

          {/* Evidence & Metadata */}
          <section className="rounded-xl border border-slate-200 bg-white p-5 space-y-3">
            <h2 className="text-base font-semibold text-slate-900">Evidence</h2>
            <pre className="overflow-x-auto rounded-lg bg-slate-50 p-3 text-xs text-slate-700 border border-slate-200">
              {JSON.stringify(issue.evidence, null, 2)}
            </pre>
          </section>

          {/* Suggested Investigation Steps */}
          {issue.suggested_steps && issue.suggested_steps.length > 0 && (
            <section className="rounded-xl border border-slate-200 bg-white p-5 space-y-2.5">
              <h2 className="text-base font-semibold text-slate-900">
                Suggested Investigation Steps
              </h2>
              <ul className="list-disc space-y-1.5 pl-5 text-sm text-slate-700">
                {issue.suggested_steps.map((step, i) => (
                  <li key={i}>{step}</li>
                ))}
              </ul>
            </section>
          )}
        </div>

        {/* Status & Investigation Notes */}
        <form
          onSubmit={handleSave}
          className="h-fit rounded-xl border border-slate-200 bg-white p-5 space-y-4"
        >
          <h2 className="text-base font-semibold text-slate-900">
            Investigation Status
          </h2>
          {feedback && (
            <InlineAlert variant={feedback.variant} message={feedback.message} />
          )}

          <div>
            <label
              htmlFor="issue-status"
              className="mb-1 block text-xs font-medium text-slate-600"
            >
              Status
            </label>
            <select
              id="issue-status"
              value={status}
              onChange={(e) => setStatus(e.target.value as IssueStatus)}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
            >
              <option value="Open">Open</option>
              <option value="Investigating">Investigating</option>
              <option value="Resolved">Resolved</option>
              <option value="Ignored">Ignored</option>
            </select>
          </div>

          <div>
            <label
              htmlFor="issue-notes"
              className="mb-1 block text-xs font-medium text-slate-600"
            >
              Investigation notes
            </label>
            <textarea
              id="issue-notes"
              rows={5}
              maxLength={4000}
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Document root cause findings or remediation steps..."
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>

          <button
            type="submit"
            disabled={saving}
            className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
          >
            <Save className="h-4 w-4" />
            {saving ? "Saving..." : "Save update"}
          </button>
        </form>
      </div>
    </div>
  );
}
