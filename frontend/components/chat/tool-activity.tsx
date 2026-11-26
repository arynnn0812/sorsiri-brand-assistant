"use client";

import { AlertTriangle, BookOpen, Check, Loader2, PenLine } from "lucide-react";

import { cn } from "@/lib/utils";

const TOOL_LABELS: Record<string, { running: string; done: string; reads?: boolean }> = {
  update_brand_voice: { running: "Updating brand voice", done: "Brand voice" },
  update_target_audience: { running: "Updating target audience", done: "Target audience" },
  update_target_markets: { running: "Updating target markets", done: "Target markets" },
  update_brand_positioning: { running: "Updating positioning", done: "Brand positioning" },
  update_product_information: { running: "Updating product information", done: "Product information" },
  update_vocabulary: { running: "Updating vocabulary", done: "Vocabulary" },
  prepare_copy_brief: { running: "Reading the latest Brand Brief", done: "Used the latest Brand Brief", reads: true },
};

interface ToolResult {
  ok?: boolean;
  message?: string;
}

function parseResult(result: string | undefined): ToolResult | null {
  if (!result) return null;
  try {
    const parsed: unknown = JSON.parse(result);
    return parsed && typeof parsed === "object" ? (parsed as ToolResult) : null;
  } catch {
    return null;
  }
}

interface ToolActivityProps {
  name: string;
  status: "inProgress" | "executing" | "complete";
  result: string | undefined;
}

/** Compact inline card showing what the agent is doing with the Brand Brief. */
export function ToolActivity({ name, status, result }: ToolActivityProps) {
  const label = TOOL_LABELS[name] ?? { running: `Running ${name}`, done: name };
  const running = status !== "complete";
  const parsed = running ? null : parseResult(result);
  const failed = parsed?.ok === false;

  let text = label.running + "…";
  if (!running) {
    if (label.reads) text = label.done;
    else if (failed) text = `${label.done} not saved`;
    else text = parsed?.message ?? `${label.done} saved`;
  }

  const Icon = running ? Loader2 : failed ? AlertTriangle : label.reads ? BookOpen : status === "complete" ? Check : PenLine;

  return (
    <div
      className={cn(
        "my-1.5 inline-flex max-w-full items-start gap-2 rounded-lg border px-3 py-1.5 text-xs",
        failed ? "border-destructive/30 bg-destructive/5 text-destructive" : "border-border bg-muted/50 text-muted-foreground",
      )}
      role="status"
      data-tool={name}
      data-status={status}
    >
      <Icon className={cn("mt-px size-3.5 shrink-0", running && "animate-spin", !running && !failed && !label.reads && "text-emerald-600")} />
      <span className="min-w-0">
        {text}
        {failed && parsed?.message && <span className="mt-0.5 block text-destructive/80">{parsed.message}</span>}
      </span>
    </div>
  );
}
