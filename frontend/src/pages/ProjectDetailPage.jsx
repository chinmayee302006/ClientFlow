import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  ArrowLeft,
  Calendar,
  DollarSign,
  Loader2,
  Pencil,
  Plus,
  Trash2,
  User,
} from "lucide-react";
import { fetchClients } from "../api/clients";
import { deleteProject, fetchProjectById, updateProject } from "../api/projects";
import { createTask, deleteTask, fetchTasks, updateTask } from "../api/tasks";
import ConfirmDialog from "../components/ConfirmDialog";
import ProjectFormModal from "../components/ProjectFormModal";
import SourceBadge from "../components/SourceBadge";
import { PriorityBadge, StatusBadge } from "../components/StatusBadge";
import TaskFormModal from "../components/TaskFormModal";
import { useToast } from "../context/ToastContext";
import { formatCurrency, formatDate } from "../utils/formatters";

export default function ProjectDetailPage() {
  const { projectId } = useParams();
  const navigate = useNavigate();
  const { showToast } = useToast();

  const [project, setProject] = useState(null);
  const [clients, setClients] = useState([]);
  const [tasks, setTasks] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [editProjectOpen, setEditProjectOpen] = useState(false);
  const [deleteProjectOpen, setDeleteProjectOpen] = useState(false);
  const [taskModalOpen, setTaskModalOpen] = useState(false);
  const [editingTask, setEditingTask] = useState(null);
  const [deletingTask, setDeletingTask] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [projectData, taskList, clientList] = await Promise.all([
        fetchProjectById(projectId),
        fetchTasks({ project_id: projectId }),
        fetchClients({ limit: 500 }),
      ]);
      setProject(projectData);
      setTasks(taskList);
      setClients(clientList);
    } catch (err) {
      setError(err.friendlyMessage || "Unable to load project details.");
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleUpdateProject = async (payload) => {
    await updateProject(projectId, payload);
    showToast("Project updated.");
    await loadData();
  };

  const handleDeleteProject = async () => {
    setDeleting(true);
    try {
      await deleteProject(projectId);
      showToast("Project deleted.", "info");
      navigate("/projects", { replace: true });
    } catch (err) {
      showToast(err.friendlyMessage || "Failed to delete project.", "error");
    } finally {
      setDeleting(false);
    }
  };

  const handleSaveTask = async (payload) => {
    if (editingTask) {
      await updateTask(editingTask.id, payload);
      showToast("Task updated.");
    } else {
      await createTask(payload);
      showToast("Task created.");
    }
    await loadData();
  };

  const handleDeleteTask = async () => {
    if (!deletingTask) return;
    setDeleting(true);
    try {
      await deleteTask(deletingTask.id);
      showToast("Task deleted.", "info");
      setDeletingTask(null);
      await loadData();
    } catch (err) {
      showToast(err.friendlyMessage || "Failed to delete task.", "error");
    } finally {
      setDeleting(false);
    }
  };

  if (loading) {
    return (
      <div className="flex min-h-[260px] items-center justify-center">
        <Loader2 className="h-6 w-6 animate-spin text-indigo-600" />
      </div>
    );
  }

  if (error || !project) {
    return (
      <div className="space-y-4">
        <Link
          to="/projects"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-slate-900"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Projects
        </Link>
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error || "Project not found."}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <Link
            to="/projects"
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-500 hover:text-slate-800"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            All Projects
          </Link>
          <div className="mt-2 flex flex-wrap items-center gap-2.5">
            <h2 className="text-2xl font-bold text-slate-900">{project.name}</h2>
            <StatusBadge value={project.status} />
            <SourceBadge
              createdBy={project.created_by}
              creationSource={project.creation_source}
            />
          </div>
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => setEditProjectOpen(true)}
            className="inline-flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            <Pencil className="h-4 w-4" />
            Edit
          </button>
          <button
            type="button"
            onClick={() => setDeleteProjectOpen(true)}
            className="inline-flex items-center gap-2 rounded-lg border border-rose-200 bg-white px-3.5 py-2 text-sm font-medium text-rose-600 hover:bg-rose-50"
          >
            <Trash2 className="h-4 w-4" />
            Delete
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
          <h3 className="text-sm font-semibold uppercase tracking-wider text-slate-500">
            Project Overview
          </h3>
          <dl className="mt-4 space-y-3 text-sm">
            <div className="flex items-center gap-2.5 text-slate-700">
              <User className="h-4 w-4 text-slate-400" />
              <span>
                Client:{" "}
                <Link
                  to={`/clients/${project.client_id}`}
                  className="font-semibold text-indigo-600 hover:text-indigo-500"
                >
                  {project.client_name || project.client_id}
                </Link>
              </span>
            </div>
            <div className="flex items-center gap-2.5 text-slate-700">
              <DollarSign className="h-4 w-4 text-slate-400" />
              <span>
                Budget: {formatCurrency(project.budget, project.currency)} ({project.currency})
              </span>
            </div>
            <div className="flex items-center gap-2.5 text-slate-700">
              <Calendar className="h-4 w-4 text-slate-400" />
              <span>Deadline: {formatDate(project.deadline)}</span>
            </div>
          </dl>
          <div className="mt-5 border-t border-slate-100 pt-4">
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Description
            </p>
            <p className="mt-1.5 whitespace-pre-wrap text-sm text-slate-600">
              {project.description || "No description provided."}
            </p>
          </div>
          <p className="mt-4 text-xs text-slate-400">
            Created {formatDate(project.created_at)} • Updated {formatDate(project.updated_at)}
          </p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white shadow-sm lg:col-span-2">
          <div className="flex items-center justify-between border-b border-slate-100 px-5 py-4">
            <h3 className="text-base font-semibold text-slate-900">Tasks ({tasks.length})</h3>
            <button
              type="button"
              onClick={() => {
                setEditingTask(null);
                setTaskModalOpen(true);
              }}
              className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700"
            >
              <Plus className="h-3.5 w-3.5" />
              Add Task
            </button>
          </div>

          {tasks.length === 0 ? (
            <div className="px-5 py-10 text-center text-sm text-slate-500">
              No tasks added to this project yet.
            </div>
          ) : (
            <ul className="divide-y divide-slate-100">
              {tasks.map((task) => (
                <li key={task.id} className="px-5 py-4 hover:bg-slate-50">
                  <div className="flex items-start justify-between gap-3">
                    <div className="min-w-0">
                      <p className="text-sm font-semibold text-slate-900">{task.title}</p>
                      {task.description && (
                        <p className="mt-0.5 text-xs text-slate-500">{task.description}</p>
                      )}
                      <p className="mt-1 text-xs text-slate-400">
                        Due {formatDate(task.due_date)}
                        {task.estimated_hours ? ` • Est. ${task.estimated_hours}h` : ""}
                      </p>
                    </div>
                    <div className="flex shrink-0 flex-wrap items-center justify-end gap-1.5">
                      <SourceBadge
                        createdBy={task.created_by}
                        creationSource={task.creation_source}
                      />
                      <PriorityBadge value={task.priority} />
                      <StatusBadge value={task.status} />
                      <button
                        type="button"
                        onClick={() => {
                          setEditingTask(task);
                          setTaskModalOpen(true);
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
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      <ProjectFormModal
        isOpen={editProjectOpen}
        onClose={() => setEditProjectOpen(false)}
        onSubmit={handleUpdateProject}
        clients={clients}
        initialData={project}
      />

      <TaskFormModal
        isOpen={taskModalOpen}
        onClose={() => setTaskModalOpen(false)}
        onSubmit={handleSaveTask}
        projects={[project]}
        initialData={editingTask}
        defaultProjectId={project.id}
      />

      <ConfirmDialog
        isOpen={deleteProjectOpen}
        onClose={() => setDeleteProjectOpen(false)}
        onConfirm={handleDeleteProject}
        title="Delete Project?"
        message={`Deleting "${project.name}" will permanently delete the project and all of its tasks.`}
        confirmLabel="Delete Project"
        loading={deleting}
      />

      <ConfirmDialog
        isOpen={Boolean(deletingTask)}
        onClose={() => setDeletingTask(null)}
        onConfirm={handleDeleteTask}
        title="Delete Task?"
        message={`Are you sure you want to delete "${deletingTask?.title}"?`}
        confirmLabel="Delete Task"
        loading={deleting}
      />
    </div>
  );
}
