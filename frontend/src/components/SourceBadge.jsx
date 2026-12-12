import { Bot, User } from "lucide-react";

export default function SourceBadge({ createdBy, creationSource }) {
  const isMcp = createdBy === "claude_mcp" || creationSource === "mcp";

  if (isMcp) {
    return (
      <span className="inline-flex items-center gap-1 rounded-full border border-indigo-200 bg-indigo-50 px-2.5 py-0.5 text-xs font-medium text-indigo-700">
        <Bot className="h-3 w-3" />
        Claude MCP
      </span>
    );
  }

  return (
    <span className="inline-flex items-center gap-1 rounded-full border border-slate-200 bg-slate-50 px-2.5 py-0.5 text-xs font-medium text-slate-600">
      <User className="h-3 w-3" />
      Manual
    </span>
  );
}
