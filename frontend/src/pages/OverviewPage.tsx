import { Database, ShieldCheck } from "lucide-react";
import { Link } from "react-router-dom";
import { EmptyState } from "../components/States";
import { useAuth } from "../contexts/AuthContext";

export function OverviewPage() {
  const { user } = useAuth();

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-1 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Overview</h1>
          <p className="text-sm text-slate-500">
            Welcome, {user?.full_name}. Authentication and workspace isolation are active.
          </p>
        </div>
        <span className="inline-flex w-fit items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-medium text-emerald-700">
          <ShieldCheck className="h-3.5 w-3.5" />
          Phase 1 Ready
        </span>
      </div>

      <EmptyState
        icon={<Database className="h-5 w-5" />}
        title="No datasets uploaded yet"
        description="Dataset uploads, profiling, quality scoring, validation, and anomaly detection will appear here as Phases 2–7 are implemented. No synthetic metrics are displayed."
        action={
          <Link
            to="/settings"
            className="inline-flex items-center rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            Manage account settings
          </Link>
        }
      />
    </div>
  );
}
