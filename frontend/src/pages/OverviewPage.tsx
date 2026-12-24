import { Database, ShieldCheck, UploadCloud } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { datasetsApi } from "../api/datasets";
import { EmptyState } from "../components/States";
import { useAuth } from "../contexts/AuthContext";

export function OverviewPage() {
  const { user } = useAuth();
  const [datasetCount, setDatasetCount] = useState<number | null>(null);

  useEffect(() => {
    let active = true;
    datasetsApi
      .list({ page: 1, per_page: 1 })
      .then((res) => {
        if (active) setDatasetCount(res.meta.total);
      })
      .catch(() => {
        if (active) setDatasetCount(null);
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-1 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Overview</h1>
          <p className="text-sm text-slate-500">
            Welcome, {user?.full_name}. Authentication and dataset storage are active.
          </p>
        </div>
        <span className="inline-flex w-fit items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-medium text-emerald-700">
          <ShieldCheck className="h-3.5 w-3.5" />
          Phase 2 Ready
        </span>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <p className="text-xs font-medium uppercase text-slate-500">
            Datasets
          </p>
          <p className="mt-1 text-2xl font-bold tabular-nums text-slate-900">
            {datasetCount === null ? "—" : datasetCount.toLocaleString()}
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Live count from PostgreSQL metadata
          </p>
        </div>
      </div>

      <EmptyState
        icon={<Database className="h-5 w-5" />}
        title={
          datasetCount && datasetCount > 0
            ? "Datasets are ready for profiling"
            : "No datasets uploaded yet"
        }
        description={
          datasetCount && datasetCount > 0
            ? "Automated profiling, quality scoring, validation, and anomaly detection will appear here starting in Phase 3."
            : "Upload a CSV, XLSX, or JSON dataset to inspect its inferred schema and preview rows. No synthetic metrics are displayed."
        }
        action={
          <Link
            to="/datasets"
            className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
          >
            <UploadCloud className="h-4 w-4" />
            Go to Datasets
          </Link>
        }
      />
    </div>
  );
}
