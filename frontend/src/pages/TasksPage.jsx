import { useCallback, useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { CheckSquare, Eye, Loader2, Pencil, Plus, Trash2 } from "lucide-react";
import { fetchClients } from "../api/clients";
import { fetchProjects } from "../api/projects";
import { createTask, deleteTask, fetchTasks, updateTask } from "../api/tasks";
import ConfirmDialog from "../components/ConfirmDialog";
import EmptyState from "../components/EmptyState";
import Modal from "../components/Modal";
import SourceBadge from "../components/SourceBadge";
import { PriorityBadge, StatusBadge } from "../components/StatusBadge";
import TaskFormModal from "../components/TaskFormModal";
import { useToast } from "../context/ToastContext";
import { formatDate } from "../utils/formatters";

export default function TasksPage() {
  const { showToast } = useToast();
  const [searchParams] = useSearchParams();

  const [tasks, setTasks] = useState([]);
  const [projects, setProjects] = useState([]);
  const [clients, setClients] = useState([]);

  const [statusFilter, setStatusFilter] = useState(searchParams.get("status") || "");
  const [priorityFilter, setPriorityFilter] = useState("");
  const [projectFilter, setProjectFilter] = useState("");
  const [clientFilter, setClientFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [formOpen, setFormOpen] = useState(false);
  const [editingTask, setEditingTask] = useState(null);
  const [viewingTask, setViewingTask] = useState(null);
  const [deletingTask, setDeletingTask] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [tasksData, projectsData, clientsData] = await Promise.all([
        fetchTasks({
          status: statusFilter || undefined,
          priority: priorityFilter || undefined,
          project_id: projectFilter || undefined,
          client_id: clientFilter || undefined,
        }),
        fetchProjects({ limit: 500 }),
        fetchClients({ limit: 500 }),
      ]);
      setTasks(tasksData);
      setProjects(projectsData);
      setClients(clientsData);
    } catch (err) {
      setError(err.friendlyMessage || "Unable to load tasks.");
    } finally {
      setLoading(false);
    }
  }, [statusFilter, priorityFilter, projectFilter, clientFilter]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleSave = async (payload) => {
    if (editingTask) {
      await updateTask(editingTask.id, payload);
      showToast("Task updated successfully.");
    } else {
      await createTask(payload);
      showToast("Task created successfully.");
    }
    await loadData();
  };

  const handleQuickStatus = async (task, newStatus) => {
    try {
      await updateTask(task.id, { status: newStatus });
      showToast("Task status updated.");
      await loadData();
    } catch (err) {
      showToast(err.friendlyMessage || "Failed to update status.", "error");
    }
  };

  const handleDelete = async () => {
    if (!deletingTask) return;
    setDeleting(true);
    try {
      await deleteTask(deletingTask.id);
      showToast("Task deleted.", "info");
      setDeletingTask(null);
      await loadData();
    } catch (err) {
      showToast(err.friendlyMessage || "Unable to delete task.", "error");
    } finally {
      setDeleting(false);
    }
  };

  const handleOpenCreate = () => {
    if (projects.length === 0) {
      showToast("Create a project first before adding a task.", "info");
      return;
    }
    setEditingTask(null);
    setFormOpen(true);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h2 className="text-xl font-semibold text-slate-900">Tasks</h2>
          <p className="text-sm text-slate-500">
            Manage deliverables across all projects, including tasks created by Claude MCP.
          </p>
        </div>
        <button
          type="button"
          onClick={handleOpenCreate}
          className="inline-flex items-center gap-2 self-start rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-indigo-700"
        >
          <Plus className="h-4 w-4" />
          <span>New Task</span>
        </button>
      </div>

      <div className="grid grid-cols-1 gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-2 lg:grid-cols-4">
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          aria-label="Filter tasks by status"
          className="rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
        >
          <option value="">All statuses</option>
          <option value="todo">To Do</option>
          <option value="in_progress">In Progress</option>
          <option value="review">Review</option>
          <option value="done">Done</option>
        </select>

        <select
          value={priorityFilter}
          onChange={(e) => setPriorityFilter(e.target.value)}
          aria-label="Filter tasks by priority"
          className="rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
        >
          <option value="">All priorities</option>
          <option value="high">High</option>
          <option value="medium">Medium</option>
          <option value="low">Low</option>
        </select>

        <select
          value={projectFilter}
          onChange={(e) => setProjectFilter(e.target.value)}
          aria-label="Filter tasks by project"
          className="rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
        >
          <option value="">All projects</option>
          {projects.map((p) => (
            <option key={p.id} value={p.id}>
              {p.name}
            </option>
          ))}
        </select>

        <select
          value={clientFilter}
          onChange={(e) => setClientFilter(e.target.value)}
          aria-label="Filter tasks by client"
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
            <span>Loading tasks...</span>
          </div>
        </div>
      ) : tasks.length === 0 ? (
        <EmptyState
          icon={CheckSquare}
          title="No tasks found"
          description={
            projects.length === 0
              ? "Create a project first, then add tasks."
              : "Adjust your filters or create a new task."
          }
          action={
            projects.length > 0 ? (
              <button
                type="button"
                onClick={handleOpenCreate}
                className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
              >
                <Plus className="h-4 w-4" />
                New Task
              </button>
            ) : (
              <Link
                to="/projects"
                className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
              >
                Go to Projects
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
                  <th className="px-5 py-3.5">Task</th>
                  <th className="px-5 py-3.5">Project</th>
                  <th className="px-5 py-3.5">Priority</th>
                  <th className="px-5 py-3.5">Status</th>
                  <th className="px-5 py-3.5">Due Date</th>
                  <th className="px-5 py-3.5">Source</th>
                  <th className="px-5 py-3.5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {tasks.map((task) => (
                  <tr key={task.id} className="transition hover:bg-slate-50">
                    <td className="px-5 py-4">
                      <button
                        type="button"
                        onClick={() => setViewingTask(task)}
                        className="text-left font-semibold text-slate-900 hover:text-indigo-600"
                      >
                        {task.title}
                      </button>
                      {task.description && (
                        <p className="max-w-xs truncate text-xs text-slate-500">
                          {task.description}
                        </p>
                      )}
                    </td>
                    <td className="px-5 py-4">
                      <Link
                        to={`/projects/${task.project_id}`}
                        className="text-slate-700 hover:text-indigo-600"
                      >
                        {task.project_name || task.project_id}
                      </Link>
                    </td>
                    <td className="px-5 py-4">
                      <PriorityBadge value={task.priority} />
                    </td>
                    <td className="px-5 py-4">
                      <select
                        value={task.status}
                        onChange={(e) => handleQuickStatus(task, e.target.value)}
                        aria-label={`Change status for ${task.title}`}
                        className="rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-xs font-medium text-slate-700 focus:border-indigo-500 focus:outline-none"
                      >
                        <option value="todo">To Do</option>
                        <option value="in_progress">In Progress</option>
                        <option value="review">Review</option>
                        <option value="done">Done</option>
                      </select>
                    </td>
                    <td className="px-5 py-4 text-xs text-slate-500">
                      {formatDate(task.due_date)}
                    </td>
                    <td className="px-5 py-4">
                      <SourceBadge
                        createdBy={task.created_by}
                        creationSource={task.creation_source}
                      />
                    </td>
                    <td className="px-5 py-4">
                      <div className="flex items-center justify-end gap-1.5">
                        <button
                          type="button"
                          onClick={() => setViewingTask(task)}
                          className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-900"
                          title="View task details"
                        >
                          <Eye className="h-4 w-4" />
                        </button>
                        <button
                          type="button"
                          onClick={() => {
                            setEditingTask(task);
                            setFormOpen(true);
                          }}
                          className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 hover:text-indigo-600"
                          title="Edit task"
                        >
                          <Pencil className="h-4 w-4" />
                        </button>
                        <button
                          type="button"
                          onClick={() => setDeletingTask(task)}
                          className="rounded-lg p-1.5 text-slate-500 hover:bg-rose-50 hover:text-rose-600"
                          title="Delete task"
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

      <TaskFormModal
        isOpen={formOpen}
        onClose={() => setFormOpen(false)}
        onSubmit={handleSave}
        projects={projects}
        initialData={editingTask}
      />

      <Modal
        isOpen={Boolean(viewingTask)}
        onClose={() => setViewingTask(null)}
        title={viewingTask?.title || "Task Details"}
        subtitle={viewingTask?.project_name ? `Project: ${viewingTask.project_name}` : undefined}
      >
        {viewingTask && (
          <div className="space-y-4 text-sm">
            <div className="flex flex-wrap items-center gap-2">
              <StatusBadge value={viewingTask.status} />
              <PriorityBadge value={viewingTask.priority} />
              <SourceBadge
                createdBy={viewingTask.created_by}
                creationSource={viewingTask.creation_source}
              />
            </div>

            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                Description
              </p>
              <p className="mt-1 whitespace-pre-wrap text-slate-700">
                {viewingTask.description || "No description provided."}
              </p>
            </div>

            <div className="grid grid-cols-2 gap-4 rounded-xl bg-slate-50 p-3.5 text-xs">
              <div>
                <span className="font-semibold text-slate-500">Due Date</span>
                <p className="mt-0.5 text-slate-800">{formatDate(viewingTask.due_date)}</p>
              </div>
              <div>
                <span className="font-semibold text-slate-500">Estimated Hours</span>
                <p className="mt-0.5 text-slate-800">
                  {viewingTask.estimated_hours !== null &&
                  viewingTask.estimated_hours !== undefined
                    ? `${viewingTask.estimated_hours} hrs`
                    : "—"}
                </p>
              </div>
              <div>
                <span className="font-semibold text-slate-500">Created</span>
                <p className="mt-0.5 text-slate-800">{formatDate(viewingTask.created_at)}</p>
              </div>
              <div>
                <span className="font-semibold text-slate-500">Last Updated</span>
                <p className="mt-0.5 text-slate-800">{formatDate(viewingTask.updated_at)}</p>
              </div>
            </div>

            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => {
                  const task = viewingTask;
                  setViewingTask(null);
                  setEditingTask(task);
                  setFormOpen(true);
                }}
                className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700"
              >
                Edit Task
              </button>
            </div>
          </div>
        )}
      </Modal>

      <ConfirmDialog
        isOpen={Boolean(deletingTask)}
        onClose={() => setDeletingTask(null)}
        onConfirm={handleDelete}
        title="Delete Task?"
        message={`Are you sure you want to permanently delete "${deletingTask?.title}"?`}
        confirmLabel="Delete Task"
        loading={deleting}
      />
    </div>
  );
}
