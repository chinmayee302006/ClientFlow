import { useEffect, useState } from "react";
import { Check, Copy, KeyRound, Loader2, RefreshCw, ShieldAlert, Trash2 } from "lucide-react";
import { generateOrRotateMcpToken, revokeMcpToken } from "../api/auth";
import { MCP_ENDPOINT_URL } from "../api/client";
import ConfirmDialog from "../components/ConfirmDialog";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { formatDate } from "../utils/formatters";

export default function SettingsPage() {
  const { user, refreshUser, oneTimeMcpToken, clearOneTimeMcpToken } = useAuth();
  const { showToast } = useToast();

  const [revealedToken, setRevealedToken] = useState(oneTimeMcpToken || "");
  const [copiedToken, setCopiedToken] = useState(false);
  const [copiedUrl, setCopiedUrl] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [revoking, setRevoking] = useState(false);
  const [confirmRotateOpen, setConfirmRotateOpen] = useState(false);
  const [confirmRevokeOpen, setConfirmRevokeOpen] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (oneTimeMcpToken) {
      setRevealedToken(oneTimeMcpToken);
    }
  }, [oneTimeMcpToken]);

  useEffect(() => {
    return () => {
      // Do not keep one-time registration token lingering after leaving settings.
      clearOneTimeMcpToken();
    };
  }, [clearOneTimeMcpToken]);

  const handleCopy = async (value, type) => {
    try {
      await navigator.clipboard.writeText(value);
      if (type === "token") {
        setCopiedToken(true);
        setTimeout(() => setCopiedToken(false), 2000);
      } else {
        setCopiedUrl(true);
        setTimeout(() => setCopiedUrl(false), 2000);
      }
      showToast("Copied to clipboard.");
    } catch {
      showToast("Unable to access clipboard. Please copy manually.", "error");
    }
  };

  const handleGenerateOrRotate = async () => {
    setError("");
    setGenerating(true);
    try {
      const result = await generateOrRotateMcpToken();
      setRevealedToken(result.mcp_token);
      clearOneTimeMcpToken();
      await refreshUser();
      setConfirmRotateOpen(false);
      showToast("New MCP Bearer token generated. Copy it now—it will not be shown again.");
    } catch (err) {
      setError(err.friendlyMessage || "Failed to generate MCP token.");
    } finally {
      setGenerating(false);
    }
  };

  const handleRevoke = async () => {
    setError("");
    setRevoking(true);
    try {
      await revokeMcpToken();
      setRevealedToken("");
      clearOneTimeMcpToken();
      await refreshUser();
      setConfirmRevokeOpen(false);
      showToast("MCP Bearer token revoked.", "info");
    } catch (err) {
      setError(err.friendlyMessage || "Failed to revoke MCP token.");
    } finally {
      setRevoking(false);
    }
  };

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div>
        <h2 className="text-xl font-semibold text-slate-900">MCP Connection Settings</h2>
        <p className="mt-1 text-sm text-slate-500">
          Connect Claude or any Streamable HTTP MCP client to your ClientFlow workspace using a
          personal Bearer token.
        </p>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      <div className="rounded-xl border border-amber-200 bg-amber-50 p-4">
        <div className="flex items-start gap-3">
          <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-amber-600" />
          <div className="text-sm text-amber-900">
            <p className="font-semibold">Treat your MCP Bearer token as a secret</p>
            <p className="mt-0.5 text-amber-800">
              Anyone with this token can create, edit, and delete clients, projects, and tasks in
              your workspace. ClientFlow stores only a cryptographic SHA-256 hash—raw tokens are
              never saved or retrievable after this screen.
            </p>
          </div>
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <h3 className="text-base font-semibold text-slate-900">MCP Server Endpoint</h3>
        <p className="mt-1 text-sm text-slate-500">
          Transport: <span className="font-medium text-slate-700">Streamable HTTP</span>
        </p>
        <div className="mt-3 flex flex-col gap-2 sm:flex-row">
          <input
            type="text"
            readOnly
            value={MCP_ENDPOINT_URL}
            className="flex-1 rounded-lg border border-slate-200 bg-slate-50 px-3.5 py-2 font-mono text-xs text-slate-700"
          />
          <button
            type="button"
            onClick={() => handleCopy(MCP_ENDPOINT_URL, "url")}
            className="inline-flex items-center justify-center gap-2 rounded-lg border border-slate-200 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            {copiedUrl ? <Check className="h-4 w-4 text-emerald-600" /> : <Copy className="h-4 w-4" />}
            <span>{copiedUrl ? "Copied" : "Copy URL"}</span>
          </button>
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div className="flex items-start gap-3">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600">
              <KeyRound className="h-5 w-5" />
            </div>
            <div>
              <h3 className="text-base font-semibold text-slate-900">Personal MCP Bearer Token</h3>
              {user?.has_mcp_token ? (
                <p className="mt-0.5 text-sm text-slate-600">
                  Status:{" "}
                  <span className="font-semibold text-emerald-700">Configured</span> (ending in{" "}
                  <code className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-xs">
                    ••••{user.mcp_token_last4}
                  </code>
                  {user.mcp_token_created_at
                    ? ` • Created ${formatDate(user.mcp_token_created_at)}`
                    : ""}
                  )
                </p>
              ) : (
                <p className="mt-0.5 text-sm text-slate-500">
                  Status: <span className="font-semibold text-slate-700">Not configured</span>
                </p>
              )}
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <button
              type="button"
              onClick={() =>
                user?.has_mcp_token ? setConfirmRotateOpen(true) : handleGenerateOrRotate()
              }
              disabled={generating}
              className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
            >
              {generating ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <RefreshCw className="h-4 w-4" />
              )}
              <span>{user?.has_mcp_token ? "Rotate Token" : "Generate Token"}</span>
            </button>

            {user?.has_mcp_token && (
              <button
                type="button"
                onClick={() => setConfirmRevokeOpen(true)}
                disabled={revoking}
                className="inline-flex items-center gap-2 rounded-lg border border-rose-200 bg-white px-4 py-2 text-sm font-medium text-rose-600 hover:bg-rose-50 disabled:opacity-50"
              >
                <Trash2 className="h-4 w-4" />
                <span>Revoke</span>
              </button>
            )}
          </div>
        </div>

        {revealedToken && (
          <div className="mt-5 rounded-xl border border-emerald-200 bg-emerald-50 p-4">
            <p className="text-xs font-semibold uppercase tracking-wider text-emerald-800">
              One-Time Token Display — Copy Now
            </p>
            <p className="mt-1 text-xs text-emerald-700">
              This raw token is displayed only once. Once you leave or refresh this page, it cannot
              be recovered.
            </p>
            <div className="mt-3 flex flex-col gap-2 sm:flex-row">
              <input
                type="text"
                readOnly
                value={revealedToken}
                className="flex-1 rounded-lg border border-emerald-300 bg-white px-3.5 py-2 font-mono text-xs text-slate-900"
              />
              <button
                type="button"
                onClick={() => handleCopy(revealedToken, "token")}
                className="inline-flex items-center justify-center gap-2 rounded-lg bg-emerald-700 px-4 py-2 text-sm font-medium text-white hover:bg-emerald-800"
              >
                {copiedToken ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
                <span>{copiedToken ? "Copied!" : "Copy Token"}</span>
              </button>
            </div>
          </div>
        )}

        <div className="mt-5 border-t border-slate-100 pt-4">
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            Authorization Header Format
          </p>
          <pre className="mt-2 overflow-x-auto rounded-lg bg-slate-900 p-3 text-xs text-slate-100">
            {`Authorization: Bearer ${revealedToken || "<your_cf_mcp_token>"}`}
          </pre>
        </div>
      </div>

      <ConfirmDialog
        isOpen={confirmRotateOpen}
        onClose={() => setConfirmRotateOpen(false)}
        onConfirm={handleGenerateOrRotate}
        title="Rotate MCP Bearer Token?"
        message="Generating a new token will immediately invalidate your previous MCP token. Any active Claude MCP connection using the old token will stop working until updated."
        confirmLabel="Rotate Token"
        confirmVariant="primary"
        loading={generating}
      />

      <ConfirmDialog
        isOpen={confirmRevokeOpen}
        onClose={() => setConfirmRevokeOpen(false)}
        onConfirm={handleRevoke}
        title="Revoke MCP Bearer Token?"
        message="Revoking this token will immediately disconnect Claude and any MCP clients using it. You can generate a new token anytime."
        confirmLabel="Revoke Token"
        confirmVariant="danger"
        loading={revoking}
      />
    </div>
  );
}
