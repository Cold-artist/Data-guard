import { Clock } from "lucide-react";
import { EmptyState } from "../components/States";

export function ModulePlaceholderPage({
  title,
  phase,
  description,
}: {
  title: string;
  phase: string;
  description: string;
}) {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">{title}</h1>
        <p className="text-sm text-slate-500">Scheduled for {phase}.</p>
      </div>
      <EmptyState
        icon={<Clock className="h-5 w-5" />}
        title={`${title} is not implemented yet`}
        description={description}
      />
    </div>
  );
}
