import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  ArrowLeft,
  Building2,
  Loader2,
  Mail,
  Pencil,
  Phone,
  Plus,
  Trash2,
} from "lucide-react";
import { deleteClient, fetchClientById, updateClient } from "../api/clients";
import { createProject, fetchProjects } from "../api/projects";
import ClientFormModal from "../components/ClientFormModal";
import ConfirmDialog from "../components/ConfirmDialog";
import ProjectFormModal from "../components/ProjectFormModal";
import SourceBadge from "../components/SourceBadge";
import { StatusBadge } from "../components/StatusBadge";
import { useToast } from "../context/ToastContext";
import { formatCurrency, formatDate } from "../utils/formatters";

export default function ClientDetailPage() {
  const { clientId } = useParams();
  const navigate = useNavigate();
  const { showToast } = useToast();

  const [client, setClient] = useState(null);
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [editOpen, setEditOpen] = useState(false);
  const [projectModalOpen, setProjectModalOpen] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [deleting, setDeleting] = useState(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [clientData, projectList] = await Promise.all([
        fetchClientById(clientId),
        fetchProjects({ client_id: clientId }),
      ]);
      setClient(clientData);
      setProjects(projectList);
    } catch (err) {
      setError(err.friendlyMessage || "Unable to load client details.");
    } finally {
      setLoading(false);
    }
  }, [clientId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleUpdateClient = async (payload) => {
    await updateClient(clientId, payload);
    showToast("Client updated.");
    await loadData();
  };

  const handleCreateProject = async (payload) => {
    await createProject(payload);
    showToast("Project added for client.");
    await loadData();
  };

  const handleDeleteClient = async () => {
    setDeleting(true);
    try {
      await deleteClient(clientId);
      showToast("Client deleted.", "info");
      navigate("/clients", { replace: true });
    } catch (err) {
      showToast(err.friendlyMessage || "Failed to delete client.", "error");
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

  if (error || !client) {
    return (
      <div className="space-y-4">
        <Link
          to="/clients"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-slate-900"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Clients
        </Link>
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error || "Client not found."}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <Link
            to="/clients"
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-500 hover:text-slate-800"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            All Clients
          </Link>
          <div className="mt-2 flex flex-wrap items-center gap-2.5">
            <h2 className="text-2xl font-bold text-slate-900">{client.name}</h2>
            <StatusBadge value={client.status} />
            <SourceBadge
              createdBy={client.created_by}
              creationSource={client.creation_source}
            />
          </div>
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => setEditOpen(true)}
            className="inline-flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            <Pencil className="h-4 w-4" />
            Edit
          </button>
          <button
            type="button"
            onClick={() => setDeleteOpen(true)}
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
            Client Profile
          </h3>
          <dl className="mt-4 space-y-3 text-sm">
            <div className="flex items-center gap-2.5 text-slate-700">
              <Building2 className="h-4 w-4 text-slate-400" />
              <span>{client.company || "No company listed"}</span>
            </div>
            <div className="flex items-center gap-2.5 text-slate-700">
              <Mail className="h-4 w-4 text-slate-400" />
              <span>{client.email || "No email listed"}</span>
            </div>
            <div className="flex items-center gap-2.5 text-slate-700">
              <Phone className="h-4 w-4 text-slate-400" />
              <span>{client.phone || "No phone listed"}</span>
            </div>
          </dl>
          <div className="mt-5 border-t border-slate-100 pt-4">
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">Notes</p>
            <p className="mt-1.5 whitespace-pre-wrap text-sm text-slate-600">
              {client.notes || "No notes added yet."}
            </p>
          </div>
          <p className="mt-4 text-xs text-slate-400">
            Created {formatDate(client.created_at)} • Updated {formatDate(client.updated_at)}
          </p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white shadow-sm lg:col-span-2">
          <div className="flex items-center justify-between border-b border-slate-100 px-5 py-4">
            <h3 className="text-base font-semibold text-slate-900">
              Projects ({projects.length})
            </h3>
            <button
              type="button"
              onClick={() => setProjectModalOpen(true)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700"
            >
              <Plus className="h-3.5 w-3.5" />
              New Project
            </button>
          </div>

          {projects.length === 0 ? (
            <div className="px-5 py-10 text-center text-sm text-slate-500">
              No projects linked to this client yet.
            </div>
          ) : (
            <ul className="divide-y divide-slate-100">
              {projects.map((project) => (
                <li key={project.id} className="px-5 py-4 hover:bg-slate-50">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <Link
                        to={`/projects/${project.id}`}
                        className="text-sm font-semibold text-slate-900 hover:text-indigo-600"
                      >
                        {project.name}
                      </Link>
                      <p className="mt-0.5 text-xs text-slate-500">
                        Budget: {formatCurrency(project.budget, project.currency)} • Deadline:{" "}
                        {formatDate(project.deadline)}
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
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
          )}
        </div>
      </div>

      <ClientFormModal
        isOpen={editOpen}
        onClose={() => setEditOpen(false)}
        onSubmit={handleUpdateClient}
        initialData={client}
      />

      <ProjectFormModal
        isOpen={projectModalOpen}
        onClose={() => setProjectModalOpen(false)}
        onSubmit={handleCreateProject}
        clients={[client]}
        defaultClientId={client.id}
      />

      <ConfirmDialog
        isOpen={deleteOpen}
        onClose={() => setDeleteOpen(false)}
        onConfirm={handleDeleteClient}
        title="Delete Client?"
        message={`This will permanently delete "${client.name}" and all linked projects and tasks.`}
        confirmLabel="Delete Client"
        loading={deleting}
      />
    </div>
  );
}
