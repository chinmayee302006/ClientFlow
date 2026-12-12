import { useEffect, useState } from "react";
import { Loader2 } from "lucide-react";
import Modal from "./Modal";
import { toDateInputValue, toIsoDateTime } from "../utils/formatters";

const INITIAL_FORM = {
  client_id: "",
  name: "",
  description: "",
  status: "planning",
  budget: "",
  currency: "USD",
  deadline: "",
};

export default function ProjectFormModal({
  isOpen,
  onClose,
  onSubmit,
  clients = [],
  initialData = null,
  defaultClientId = "",
}) {
  const [form, setForm] = useState(INITIAL_FORM);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!isOpen) return;
    setError("");
    if (initialData) {
      setForm({
        client_id: initialData.client_id || "",
        name: initialData.name || "",
        description: initialData.description || "",
        status: initialData.status || "planning",
        budget:
          initialData.budget !== null && initialData.budget !== undefined
            ? String(initialData.budget)
            : "",
        currency: initialData.currency || "USD",
        deadline: toDateInputValue(initialData.deadline),
      });
    } else {
      setForm({
        ...INITIAL_FORM,
        client_id: defaultClientId || clients[0]?.id || "",
      });
    }
  }, [isOpen, initialData, defaultClientId, clients]);

  const handleChange = (event) => {
    const { name, value } = event.target;
    setForm((prev) => ({ ...prev, [name]: value }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError("");

    if (!form.client_id) {
      setError("Please select a client.");
      return;
    }
    if (!form.name.trim()) {
      setError("Project name is required.");
      return;
    }
    if (form.budget !== "" && Number(form.budget) < 0) {
      setError("Budget cannot be negative.");
      return;
    }
    const cleanCurrency = form.currency.trim().toUpperCase();
    if (!/^[A-Z]{3}$/.test(cleanCurrency)) {
      setError("Currency must be a 3-letter ISO code (e.g., USD, EUR, INR).");
      return;
    }

    const payload = {
      client_id: form.client_id,
      name: form.name.trim(),
      description: form.description.trim() || null,
      status: form.status,
      budget: form.budget === "" ? null : Number(form.budget),
      currency: cleanCurrency,
      deadline: toIsoDateTime(form.deadline),
    };

    setSubmitting(true);
    try {
      await onSubmit(payload);
      onClose();
    } catch (err) {
      setError(err.friendlyMessage || "Unable to save project.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={initialData ? "Edit Project" : "New Project"}
      subtitle={
        initialData
          ? "Update project scope, timeline, budget, or status."
          : "Create a project linked to one of your clients."
      }
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && (
          <div className="rounded-lg border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm text-rose-700">
            {error}
          </div>
        )}

        <div>
          <label className="block text-sm font-medium text-slate-700">
            Client <span className="text-rose-500">*</span>
          </label>
          <select
            name="client_id"
            required
            value={form.client_id}
            onChange={handleChange}
            className="mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
          >
            <option value="" disabled>
              Select a client...
            </option>
            {clients.map((client) => (
              <option key={client.id} value={client.id}>
                {client.name}
                {client.company ? ` (${client.company})` : ""}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-sm font-medium text-slate-700">
            Project Name <span className="text-rose-500">*</span>
          </label>
          <input
            type="text"
            name="name"
            required
            maxLength={150}
            value={form.name}
            onChange={handleChange}
            placeholder="e.g., Website Redesign"
            className="mt-1.5 w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
          />
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div>
            <label className="block text-sm font-medium text-slate-700">Status</label>
            <select
              name="status"
              value={form.status}
              onChange={handleChange}
              className="mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
            >
              <option value="planning">Planning</option>
              <option value="active">Active</option>
              <option value="on_hold">On Hold</option>
              <option value="completed">Completed</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700">Budget</label>
            <input
              type="number"
              name="budget"
              min="0"
              step="0.01"
              value={form.budget}
              onChange={handleChange}
              placeholder="5000"
              className="mt-1.5 w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700">Currency</label>
            <input
              type="text"
              name="currency"
              maxLength={3}
              value={form.currency}
              onChange={handleChange}
              placeholder="USD"
              className="mt-1.5 w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm uppercase text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
            />
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-slate-700">Deadline</label>
          <input
            type="date"
            name="deadline"
            value={form.deadline}
            onChange={handleChange}
            className="mt-1.5 w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-slate-700">Description</label>
          <textarea
            name="description"
            rows={3}
            maxLength={3000}
            value={form.description}
            onChange={handleChange}
            placeholder="Deliverables, milestones, and technical scope..."
            className="mt-1.5 w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
          />
        </div>

        <div className="flex justify-end gap-3 pt-2">
          <button
            type="button"
            onClick={onClose}
            disabled={submitting}
            className="rounded-lg border border-slate-200 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            Cancel
          </button>
          <button
            type="submit"
            disabled={submitting}
            className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            {submitting && <Loader2 className="h-4 w-4 animate-spin" />}
            {initialData ? "Save Changes" : "Create Project"}
          </button>
        </div>
      </form>
    </Modal>
  );
}
