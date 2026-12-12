import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Eye, Loader2, Pencil, Plus, Search, Trash2, Users } from "lucide-react";
import {
  createClient,
  deleteClient,
  fetchClients,
  updateClient,
} from "../api/clients";
import ClientFormModal from "../components/ClientFormModal";
import ConfirmDialog from "../components/ConfirmDialog";
import EmptyState from "../components/EmptyState";
import SourceBadge from "../components/SourceBadge";
import { StatusBadge } from "../components/StatusBadge";
import { useToast } from "../context/ToastContext";
import { formatDate } from "../utils/formatters";

export default function ClientsPage() {
  const { showToast } = useToast();
  const [clients, setClients] = useState([]);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [formOpen, setFormOpen] = useState(false);
  const [editingClient, setEditingClient] = useState(null);
  const [deletingClient, setDeletingClient] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const loadClients = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await fetchClients({
        search,
        status: statusFilter || undefined,
      });
      setClients(data);
    } catch (err) {
      setError(err.friendlyMessage || "Unable to load clients.");
    } finally {
      setLoading(false);
    }
  }, [search, statusFilter]);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      loadClients();
    }, 200);
    return () => window.clearTimeout(timer);
  }, [loadClients]);

  const handleSave = async (payload) => {
    if (editingClient) {
      await updateClient(editingClient.id, payload);
      showToast("Client updated successfully.");
    } else {
      await createClient(payload);
      showToast("Client created successfully.");
    }
    await loadClients();
  };

  const handleDelete = async () => {
    if (!deletingClient) return;
    setDeleting(true);
    try {
      await deleteClient(deletingClient.id);
      showToast("Client and linked records deleted.", "info");
      setDeletingClient(null);
      await loadClients();
    } catch (err) {
      showToast(err.friendlyMessage || "Unable to delete client.", "error");
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h2 className="text-xl font-semibold text-slate-900">Clients</h2>
          <p className="text-sm text-slate-500">
            Manage client relationships, contacts, and accounts created manually or by Claude.
          </p>
        </div>
        <button
          type="button"
          onClick={() => {
            setEditingClient(null);
            setFormOpen(true);
          }}
          className="inline-flex items-center gap-2 self-start rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-indigo-700"
        >
          <Plus className="h-4 w-4" />
          <span>Add Client</span>
        </button>
      </div>

      <div className="flex flex-col gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:flex-row">
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by client name, email, or company..."
            className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3.5 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
          />
        </div>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          aria-label="Filter clients by status"
          className="rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 sm:w-48"
        >
          <option value="">All statuses</option>
          <option value="active">Active</option>
          <option value="lead">Lead</option>
          <option value="inactive">Inactive</option>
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
            <span>Loading clients...</span>
          </div>
        </div>
      ) : clients.length === 0 ? (
        <EmptyState
          icon={Users}
          title="No clients found"
          description={
            search || statusFilter
              ? "Try clearing your search or status filter."
              : "Add your first client or ask Claude to create one via MCP."
          }
          action={
            !search && !statusFilter ? (
              <button
                type="button"
                onClick={() => {
                  setEditingClient(null);
                  setFormOpen(true);
                }}
                className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
              >
                <Plus className="h-4 w-4" />
                Add Client
              </button>
            ) : null
          }
        />
      ) : (
        <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
              <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wider text-slate-500">
                <tr>
                  <th className="px-5 py-3.5">Client</th>
                  <th className="px-5 py-3.5">Contact</th>
                  <th className="px-5 py-3.5">Status</th>
                  <th className="px-5 py-3.5">Source</th>
                  <th className="px-5 py-3.5">Created</th>
                  <th className="px-5 py-3.5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {clients.map((client) => (
                  <tr key={client.id} className="transition hover:bg-slate-50">
                    <td className="px-5 py-4">
                      <Link
                        to={`/clients/${client.id}`}
                        className="font-semibold text-slate-900 hover:text-indigo-600"
                      >
                        {client.name}
                      </Link>
                      {client.company && (
                        <p className="text-xs text-slate-500">{client.company}</p>
                      )}
                    </td>
                    <td className="px-5 py-4 text-slate-600">
                      <p>{client.email || "—"}</p>
                      {client.phone && (
                        <p className="text-xs text-slate-400">{client.phone}</p>
                      )}
                    </td>
                    <td className="px-5 py-4">
                      <StatusBadge value={client.status} />
                    </td>
                    <td className="px-5 py-4">
                      <SourceBadge
                        createdBy={client.created_by}
                        creationSource={client.creation_source}
                      />
                    </td>
                    <td className="px-5 py-4 text-xs text-slate-500">
                      {formatDate(client.created_at)}
                    </td>
                    <td className="px-5 py-4">
                      <div className="flex items-center justify-end gap-1.5">
                        <Link
                          to={`/clients/${client.id}`}
                          className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-900"
                          title="View client details"
                        >
                          <Eye className="h-4 w-4" />
                        </Link>
                        <button
                          type="button"
                          onClick={() => {
                            setEditingClient(client);
                            setFormOpen(true);
                          }}
                          className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 hover:text-indigo-600"
                          title="Edit client"
                        >
                          <Pencil className="h-4 w-4" />
                        </button>
                        <button
                          type="button"
                          onClick={() => setDeletingClient(client)}
                          className="rounded-lg p-1.5 text-slate-500 hover:bg-rose-50 hover:text-rose-600"
                          title="Delete client"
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

      <ClientFormModal
        isOpen={formOpen}
        onClose={() => setFormOpen(false)}
        onSubmit={handleSave}
        initialData={editingClient}
      />

      <ConfirmDialog
        isOpen={Boolean(deletingClient)}
        onClose={() => setDeletingClient(null)}
        onConfirm={handleDelete}
        title="Delete Client?"
        message={`Deleting "${deletingClient?.name}" will permanently remove this client along with all of its linked projects and tasks.`}
        confirmLabel="Delete Client"
        loading={deleting}
      />
    </div>
  );
}
