import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Eye, FolderKanban, Loader2, Pencil, Plus, Search, Trash2 } from "lucide-react";
import { fetchClients } from "../api/clients";
import {
  createProject,
  deleteProject,
  fetchProjects,
  updateProject,
} from "../api/projects";
import ConfirmDialog from "../components/ConfirmDialog";
import EmptyState from "../components/EmptyState";
import ProjectFormModal from "../components/ProjectFormModal";
import SourceBadge from "../components/SourceBadge";
import { StatusBadge } from "../components/StatusBadge";
import { useToast } from "../context/ToastContext";
import { formatCurrency, formatDate } from "../utils/formatters";

export default function ProjectsPage() {
  const { showToast } = useToast();
  const [searchParams] = useSearchParams();

  const [projects, setProjects] = useState([]);
  const [clients, setClients] = useState([]);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState(searchParams.get("status") || "");
  const [clientFilter, setClientFilter] = useState(searchParams.get("client_id") || "");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [formOpen, setFormOpen] = useState(false);
  const [editingProject, setEditingProject] = useState(null);
  const [deletingProject, setDeletingProject] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [projectsData, clientsData] = await Promise.all([
        fetchProjects({
          status: statusFilter || undefined,
          client_id: clientFilter || undefined,
        }),
        fetchClients({ limit: 500 }),
      ]);
      setProjects(projectsData);
      setClients(clientsData);
    } catch (err) {
      setError(err.friendlyMessage || "Unable to load projects.");
    } finally {
      setLoading(false);
    }
  }, [statusFilter, clientFilter]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const filteredProjects = useMemo(() => {
    if (!search.trim()) return projects;
    const q = search.trim().toLowerCase();
    return projects.filter(
      (p) =>
        p.name.toLowerCase().includes(q) ||
        (p.client_name && p.client_name.toLowerCase().includes(q)) ||
        (p.description && p.description.toLowerCase().includes(q))
    );
  }, [projects, search]);

  const handleSave = async (payload) => {
    if (editingProject) {
      await updateProject(editingProject.id, payload);
      showToast("Project updated successfully.");
    } else {
      await createProject(payload);
      showToast("Project created successfully.");
    }
    await loadData();
  };

  const handleDelete = async () => {
    if (!deletingProject) return;
    setDeleting(true);
    try {
      await deleteProject(deletingProject.id);
      showToast("Project and linked tasks deleted.", "info");
      setDeletingProject(null);
      await loadData();
    } catch (err) {
      showToast(err.friendlyMessage || "Unable to delete project.", "error");
    } finally {
      setDeleting(false);
    }
  };

  const handleOpenCreate = () => {
    if (clients.length === 0) {
      showToast("Create a client first before adding a project.", "info");
      return;
    }
    setEditingProject(null);
    setFormOpen(true);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h2 className="text-xl font-semibold text-slate-900">Projects</h2>
          <p className="text-sm text-slate-500">
            Track project budgets, deadlines, statuses, and deliverables per client.
          </p>
        </div>
        <button
          type="button"
          onClick={handleOpenCreate}
          className="inline-flex items-center gap-2 self-start rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-indigo-700"
        >
          <Plus className="h-4 w-4" />
          <span>New Project</span>
        </button>
      </div>

      <div className="grid grid-cols-1 gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-3">
        <div className="relative">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search projects or clients..."
            className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3.5 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
          />
        </div>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          aria-label="Filter projects by status"
          className="rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
        >
          <option value="">All statuses</option>
          <option value="planning">Planning</option>
          <option value="active">Active</option>
          <option value="on_hold">On Hold</option>
          <option value="completed">Completed</option>
        </select>
        <select
          value={clientFilter}
          onChange={(e) => setClientFilter(e.target.value)}
          aria-label="Filter projects by client"
          className="rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
        >
          <option value="">All clients</option>
          {clients.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name}
            </option>
          ))}
        </select>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      {loading ? (
        <div className="flex min-h-[240px] items-center justify-center rounded-xl border border-slate-200 bg-white">
          <div className="flex items-center gap-2 text-sm text-slate-500">
            <Loader2 className="h-5 w-5 animate-spin text-indigo-600" />
            <span>Loading projects...</span>
          </div>
        </div>
      ) : filteredProjects.length === 0 ? (
        <EmptyState
          icon={FolderKanban}
          title="No projects found"
          description={
            clients.length === 0
              ? "Add a client first, then create your first project."
              : "Adjust your filters or create a new project."
          }
          action={
            clients.length > 0 ? (
              <button
                type="button"
                onClick={handleOpenCreate}
                className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
              >
                <Plus className="h-4 w-4" />
                New Project
              </button>
            ) : (
              <Link
                to="/clients"
                className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
              >
                Go to Clients
              </Link>
            )
          }
        />
      ) : (
        <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
              <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wider text-slate-500">
                <tr>
                  <th className="px-5 py-3.5">Project</th>
                  <th className="px-5 py-3.5">Client</th>
                  <th className="px-5 py-3.5">Budget</th>
                  <th className="px-5 py-3.5">Deadline</th>
                  <th className="px-5 py-3.5">Status</th>
                  <th className="px-5 py-3.5">Source</th>
                  <th className="px-5 py-3.5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {filteredProjects.map((project) => (
                  <tr key={project.id} className="transition hover:bg-slate-50">
                    <td className="px-5 py-4">
                      <Link
                        to={`/projects/${project.id}`}
                        className="font-semibold text-slate-900 hover:text-indigo-600"
                      >
                        {project.name}
                      </Link>
                      {project.description && (
                        <p className="max-w-xs truncate text-xs text-slate-500">
                          {project.description}
                        </p>
                      )}
                    </td>
                    <td className="px-5 py-4">
                      {project.client_name ? (
                        <Link
                          to={`/clients/${project.client_id}`}
                          className="text-slate-700 hover:text-indigo-600"
                        >
                          {project.client_name}
                        </Link>
                      ) : (
                        <span className="text-slate-400">—</span>
                      )}
                    </td>
                    <td className="px-5 py-4 font-medium text-slate-700">
                      {formatCurrency(project.budget, project.currency)}
                    </td>
                    <td className="px-5 py-4 text-xs text-slate-500">
                      {formatDate(project.deadline)}
                    </td>
                    <td className="px-5 py-4">
                      <StatusBadge value={project.status} />
                    </td>
                    <td className="px-5 py-4">
                      <SourceBadge
                        createdBy={project.created_by}
                        creationSource={project.creation_source}
                      />
                    </td>
                    <td className="px-5 py-4">
                      <div className="flex items-center justify-end gap-1.5">
                        <Link
                          to={`/projects/${project.id}`}
                          className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-900"
                          title="View project details"
                        >
                          <Eye className="h-4 w-4" />
                        </Link>
                        <button
                          type="button"
                          onClick={() => {
                            setEditingProject(project);
                            setFormOpen(true);
                          }}
                          className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 hover:text-indigo-600"
                          title="Edit project"
                        >
                          <Pencil className="h-4 w-4" />
                        </button>
                        <button
                          type="button"
                          onClick={() => setDeletingProject(project)}
                          className="rounded-lg p-1.5 text-slate-500 hover:bg-rose-50 hover:text-rose-600"
                          title="Delete project"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <ProjectFormModal
        isOpen={formOpen}
        onClose={() => setFormOpen(false)}
        onSubmit={handleSave}
        clients={clients}
        initialData={editingProject}
      />

      <ConfirmDialog
        isOpen={Boolean(deletingProject)}
        onClose={() => setDeletingProject(null)}
        onConfirm={handleDelete}
        title="Delete Project?"
        message={`Deleting "${deletingProject?.name}" will permanently remove this project and all of its tasks.`}
        confirmLabel="Delete Project"
        loading={deleting}
      />
    </div>
  );
}
