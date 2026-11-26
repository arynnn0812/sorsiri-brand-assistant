"use client";

import { useState } from "react";
import { Lock, RotateCcw } from "lucide-react";

import { Button } from "@/components/ui/button";
import { BRIEF_FIELDS, FIELD_GROUPS, isFilled } from "@/lib/brand-brief";
import type { UseBrandBrief } from "@/hooks/use-brand-brief";
import type { BrandBrief, BriefField } from "@/types/brand-brief";
import { TagField } from "./tag-field";
import { TextField } from "./text-field";

type Props = Pick<UseBrandBrief, "brief" | "isAgentRunning" | "isReady" | "agentUpdated" | "updateField" | "resetBrief">;

export function BrandBriefPanel({ brief, isAgentRunning, isReady, agentUpdated, updateField, resetBrief }: Props) {
  const [confirmReset, setConfirmReset] = useState(false);
  const filled = BRIEF_FIELDS.filter((k) => isFilled(brief[k])).length;
  const total = BRIEF_FIELDS.length;
  const locked = isAgentRunning || !isReady;

  return (
    <section aria-labelledby="brief-title" className="flex h-full min-h-0 flex-col">
      <header className="border-b border-border px-5 pt-5 pb-4">
        <div className="flex items-start justify-between gap-3">
          <div>
            <h2 id="brief-title" className="text-sm font-semibold tracking-tight">
              Brand Brief
            </h2>
            <p className="mt-0.5 text-xs text-muted-foreground">Shared live with the assistant. Edit any field.</p>
          </div>
          {confirmReset ? (
            <div className="flex items-center gap-1">
              <Button
                size="sm"
                variant="destructive"
                onClick={() => {
                  resetBrief();
                  setConfirmReset(false);
                }}
              >
                Clear all
              </Button>
              <Button size="sm" variant="ghost" onClick={() => setConfirmReset(false)}>
                Cancel
              </Button>
            </div>
          ) : (
            <Button
              size="icon"
              variant="ghost"
              aria-label="Clear the brief"
              title="Clear the brief"
              disabled={locked || filled === 0}
              onClick={() => setConfirmReset(true)}
            >
              <RotateCcw />
            </Button>
          )}
        </div>

        <div className="mt-4 flex items-center gap-3">
          <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-muted" aria-hidden>
            <div className="h-full rounded-full bg-primary transition-[width] duration-500" style={{ width: `${(filled / total) * 100}%` }} />
          </div>
          <span className="text-xs tabular-nums text-muted-foreground">
            {filled}/{total} fields
          </span>
        </div>

        {isAgentRunning && (
          <p className="mt-3 flex items-center gap-1.5 rounded-md bg-muted px-2.5 py-1.5 text-xs text-muted-foreground" role="status">
            <Lock className="size-3" /> Editing is paused while the assistant is responding.
          </p>
        )}
      </header>

      <div className="min-h-0 flex-1 overflow-y-auto px-5 py-4">
        {FIELD_GROUPS.map((group) => (
          <fieldset key={group.title} className="mb-5 last:mb-0" disabled={locked}>
            <legend className="mb-1 text-[11px] font-semibold tracking-wider text-muted-foreground/80 uppercase">
              {group.title}
            </legend>
            {group.fields.map((config) => {
              const key = config.key as BriefField;
              const common = { config, disabled: locked, agentUpdated: agentUpdated.has(key) };
              return config.kind === "list" ? (
                <TagField
                  key={key}
                  {...common}
                  value={brief[key] as string[]}
                  onCommit={(v) => updateField(key, v as BrandBrief[typeof key])}
                />
              ) : (
                <TextField
                  key={key}
                  {...common}
                  value={brief[key] as string}
                  onCommit={(v) => updateField(key, v as BrandBrief[typeof key])}
                />
              );
            })}
          </fieldset>
        ))}
      </div>
    </section>
  );
}
