import { formatLabel } from "../utils/formatters";

const STATUS_STYLES = {
  lead: "bg-amber-50 text-amber-700 border-amber-200",
  active: "bg-emerald-50 text-emerald-700 border-emerald-200",
  inactive: "bg-slate-100 text-slate-600 border-slate-200",
  planning: "bg-sky-50 text-sky-700 border-sky-200",
  on_hold: "bg-amber-50 text-amber-700 border-amber-200",
  completed: "bg-indigo-50 text-indigo-700 border-indigo-200",
  todo: "bg-slate-100 text-slate-700 border-slate-200",
  in_progress: "bg-sky-50 text-sky-700 border-sky-200",
  review: "bg-violet-50 text-violet-700 border-violet-200",
  done: "bg-emerald-50 text-emerald-700 border-emerald-200",
};

const PRIORITY_STYLES = {
  low: "bg-slate-100 text-slate-700 border-slate-200",
  medium: "bg-amber-50 text-amber-700 border-amber-200",
  high: "bg-rose-50 text-rose-700 border-rose-200",
};

export function StatusBadge({ value }) {
  const style = STATUS_STYLES[value] || "bg-slate-100 text-slate-700 border-slate-200";
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium ${style}`}
    >
      {formatLabel(value)}
    </span>
  );
}

export function PriorityBadge({ value }) {
  const style = PRIORITY_STYLES[value] || "bg-slate-100 text-slate-700 border-slate-200";
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium ${style}`}
    >
      {formatLabel(value)}
    </span>
  );
}
