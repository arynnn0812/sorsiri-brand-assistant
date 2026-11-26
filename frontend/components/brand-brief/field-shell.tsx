import { Check, Sparkles } from "lucide-react";

import { cn } from "@/lib/utils";

interface FieldShellProps {
  id: string;
  label: string;
  agentUpdated: boolean;
  justSaved: boolean;
  hint?: string;
  children: React.ReactNode;
}

/** Label row + status for one Brand Brief field. */
export function FieldShell({ id, label, agentUpdated, justSaved, hint, children }: FieldShellProps) {
  return (
    <div
      className={cn(
        "-mx-2 rounded-lg px-2 py-2 transition-colors duration-700",
        agentUpdated && "bg-accent/60",
      )}
      data-agent-updated={agentUpdated || undefined}
    >
      <div className="mb-1.5 flex items-center justify-between gap-2">
        <label htmlFor={id} className="text-xs font-medium text-muted-foreground">
          {label}
        </label>
        <span aria-live="polite" className="flex items-center gap-1 text-[11px]">
          {agentUpdated ? (
            <span className="flex items-center gap-1 font-medium text-accent-foreground">
              <Sparkles className="size-3" /> Updated by assistant
            </span>
          ) : justSaved ? (
            <span className="flex items-center gap-1 text-muted-foreground">
              <Check className="size-3" /> Saved
            </span>
          ) : hint ? (
            <span className="text-muted-foreground/70">{hint}</span>
          ) : null}
        </span>
      </div>
      {children}
    </div>
  );
}
