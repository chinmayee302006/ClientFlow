import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  ArrowRight,
  CheckCircle2,
  Clock,
  FolderKanban,
  Loader2,
  RefreshCw,
  Users,
} from "lucide-react";
import { fetchDashboardSummary } from "../api/dashboard";
import SourceBadge from "../components/SourceBadge";
import { PriorityBadge, StatusBadge } from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";
import { formatCurrency, formatDate } from "../utils/formatters";

export default function DashboardPage() {
  const { user, oneTimeMcpToken } = useAuth();
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");

  const loadSummary = useCallback(async (isRefresh = false) => {
    if (isRefresh) {
      setRefreshing(true);
    } else {
      setLoading(true);
    }
    setError("");
    try {
      const data = await fetchDashboardSummary(5);
      setSummary(data);
    } catch (err) {
      setError(err.friendlyMessage || "Failed to load dashboard metrics.");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    loadSummary(false);
  }, [loadSummary]);

  useEffect(() => {
    const onFocus = () => loadSummary(true);
    window.addEventListener("focus", onFocus);
    return () => window.removeEventListener("focus", onFocus);
  }, [loadSummary]);

  if (loading) {
    return (
      <div className="flex min-h-[320px] items-center justify-center">
        <div className="flex items-center gap-2.5 text-sm text-slate-500">
          <Loader2 className="h-5 w-5 animate-spin text-indigo-600" />
          <span>Loading dashboard summary...</span>
        </div>
      </div>
    );
  }

  const statCards = [
    {
      label: "Total Clients",
      value: summary?.total_clients ?? 0,
      icon: Users,
      iconBg: "bg-indigo-50 text-indigo-600",
      to: "/clients",
    },
    {
      label: "Total Projects",
      value: summary?.total_projects ?? 0,
      icon: FolderKanban,
      iconBg: "bg-sky-50 text-sky-600",
      to: "/projects",
    },
    {
      label: "Active Projects",
      value: summary?.active_projects ?? 0,
      icon: Activity,
      iconBg: "bg-emerald-50 text-emerald-600",
      to: "/projects?status=active",
    },
    {
      label: "Pending Tasks",
      value: summary?.pending_tasks ?? 0,
      icon: Clock,
      iconBg: "bg-amber-50 text-amber-600",
      to: "/tasks",
    },
    {
      label: "Completed Tasks",
      value: summary?.completed_tasks ?? 0,
      icon: CheckCircle2,
      iconBg: "bg-teal-50 text-teal-600",
      to: "/tasks?status=done",
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-xl font-semibold text-slate-900">
            Welcome back, {user?.name?.split(" ")[0] || "there"}
          </h2>
          <p className="text-sm text-slate-500">
            Live overview of your clients, active projects, and recent Claude MCP or manual updates.
          </p>
        </div>
        <button
          type="button"
          onClick={() => loadSummary(true)}
          disabled={refreshing}
          className="inline-flex items-center gap-2 self-start rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 shadow-sm transition hover:bg-slate-50 disabled:opacity-50"
        >
          <RefreshCw className={`h-4 w-4 ${refreshing ? "animate-spin" : ""}`} />
          <span>Refresh</span>
        </button>
      </div>

      {oneTimeMcpToken && (
        <div className="flex flex-col justify-between gap-3 rounded-xl border border-indigo-200 bg-indigo-50 px-4 py-3.5 sm:flex-row sm:items-center">
          <div>
            <p className="text-sm font-semibold text-indigo-900">
              Your personal MCP Bearer token was generated on signup
            </p>
            <p className="text-xs text-indigo-700">
              Visit MCP Settings to copy it once for your Claude connection.
            </p>
          </div>
          <Link
            to="/settings"
            className="inline-flex items-center gap-1.5 self-start rounded-lg bg-indigo-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-indigo-700"
          >
            <span>Open MCP Settings</span>
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      )}

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
        {statCards.map(({ label, value, icon: Icon, iconBg, to }) => (
          <Link
            key={label}
            to={to}
            className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm transition hover:border-slate-300 hover:shadow"
          >
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium uppercase tracking-wider text-slate-500">
                {label}
              </span>
              <div className={`flex h-9 w-9 items-center justify-center rounded-lg ${iconBg}`}>
                <Icon className="h-4 w-4" />
              </div>
            </div>
            <p className="mt-3 text-3xl font-bold tracking-tight text-slate-900">{value}</p>
          </Link>
        ))}
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
          <div className="flex items-center justify-between border-b border-slate-100 px-5 py-4">
            <h3 className="text-base font-semibold text-slate-900">Recent Projects</h3>
            <Link
              to="/projects"
              className="inline-flex items-center gap-1 text-xs font-semibold text-indigo-600 hover:text-indigo-500"
            >
              <span>View all</span>
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
          {summary?.recent_projects?.length ? (
            <ul className="divide-y divide-slate-100">
              {summary.recent_projects.map((project) => (
                <li key={project.id} className="px-5 py-3.5 transition hover:bg-slate-50">
                  <div className="flex items-start justify-between gap-3">
                    <div className="min-w-0">
                      <Link
                        to={`/projects/${project.id}`}
                        className="block truncate text-sm font-semibold text-slate-900 hover:text-indigo-600"
                      >
                        {project.name}
                      </Link>
                      <p className="mt-0.5 text-xs text-slate-500">
                        {project.client_name || "Unassigned client"}
                        {project.budget !== null && project.budget !== undefined
                          ? ` • ${formatCurrency(project.budget, project.currency)}`
                          : ""}
                        {project.deadline ? ` • Due ${formatDate(project.deadline)}` : ""}
                      </p>
                    </div>
                    <div className="flex shrink-0 items-center gap-2">
                      <SourceBadge
                        createdBy={project.created_by}
                        creationSource={project.creation_source}
                      />
                      <StatusBadge value={project.status} />
                    </div>
                  </div>
                </li>
              ))}
            </ul>
          ) : (
            <div className="px-5 py-10 text-center text-sm text-slate-500">
              No projects yet. Create one in Projects or via Claude MCP.
            </div>
          )}
        </section>

        <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
          <div className="flex items-center justify-between border-b border-slate-100 px-5 py-4">
            <h3 className="text-base font-semibold text-slate-900">Recent Tasks</h3>
            <Link
              to="/tasks"
              className="inline-flex items-center gap-1 text-xs font-semibold text-indigo-600 hover:text-indigo-500"
            >
              <span>View all</span>
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
          {summary?.recent_tasks?.length ? (
            <ul className="divide-y divide-slate-100">
              {summary.recent_tasks.map((task) => (
                <li key={task.id} className="px-5 py-3.5 transition hover:bg-slate-50">
                  <div className="flex items-start justify-between gap-3">
                    <div className="min-w-0">
                      <Link
                        to={`/projects/${task.project_id}`}
                        className="block truncate text-sm font-semibold text-slate-900 hover:text-indigo-600"
                      >
                        {task.title}
                      </Link>
                      <p className="mt-0.5 text-xs text-slate-500">
                        {task.project_name || "Project"}
                        {task.due_date ? ` • Due ${formatDate(task.due_date)}` : ""}
                      </p>
                    </div>
                    <div className="flex shrink-0 flex-wrap items-center justify-end gap-1.5">
                      <SourceBadge
                        createdBy={task.created_by}
                        creationSource={task.creation_source}
                      />
                      <PriorityBadge value={task.priority} />
                      <StatusBadge value={task.status} />
                    </div>
                  </div>
                </li>
              ))}
            </ul>
          ) : (
            <div className="px-5 py-10 text-center text-sm text-slate-500">
              No tasks yet. Create one in Tasks or via Claude MCP.
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
