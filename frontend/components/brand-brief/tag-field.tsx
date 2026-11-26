"use client";

import { useState } from "react";
import { X } from "lucide-react";

import { LIMITS } from "@/lib/brand-brief";
import { cn } from "@/lib/utils";
import type { FieldConfig } from "@/types/brand-brief";
import { FieldShell } from "./field-shell";
import { useSavedFlash } from "./use-saved-flash";

interface TagFieldProps {
  config: FieldConfig;
  value: string[];
  disabled: boolean;
  agentUpdated: boolean;
  onCommit: (value: string[]) => void;
}

/** A list field edited as chips: Enter or comma adds, × or Backspace removes. */
export function TagField({ config, value, disabled, agentUpdated, onCommit }: TagFieldProps) {
  const [draft, setDraft] = useState("");
  const { justSaved, flash } = useSavedFlash();
  const id = `brief-${config.key}`;
  const full = value.length >= LIMITS.listItems;

  const commit = (next: string[]) => {
    onCommit(next);
    flash();
  };

  const add = () => {
    const item = draft.trim().replace(/,$/, "").trim();
    setDraft("");
    if (!item || full) return;
    if (value.some((v) => v.toLowerCase() === item.toLowerCase())) return;
    commit([...value, item]);
  };

  const remove = (item: string) => commit(value.filter((v) => v !== item));

  return (
    <FieldShell
      id={id}
      label={config.label}
      agentUpdated={agentUpdated}
      justSaved={justSaved}
      hint={full ? `Max ${LIMITS.listItems}` : undefined}
    >
      <div
        className={cn(
          "flex min-h-9 flex-wrap items-center gap-1.5 rounded-md border border-input bg-background px-2 py-1.5 shadow-xs transition-[box-shadow,border-color]",
          "focus-within:border-ring focus-within:ring-2 focus-within:ring-ring/30",
          disabled && "cursor-not-allowed opacity-60",
        )}
      >
        {value.map((item) => (
          <span key={item} className="inline-flex items-center gap-1 rounded-md bg-muted py-0.5 pr-1 pl-2 text-xs font-medium">
            {item}
            <button
              type="button"
              onClick={() => remove(item)}
              disabled={disabled}
              aria-label={`Remove ${item}`}
              className="rounded p-0.5 text-muted-foreground hover:bg-background hover:text-foreground disabled:pointer-events-none"
            >
              <X className="size-3" />
            </button>
          </span>
        ))}
        <input
          id={id}
          value={draft}
          disabled={disabled || full}
          maxLength={config.maxLength}
          placeholder={value.length === 0 ? config.placeholder : "Add…"}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" || e.key === ",") {
              e.preventDefault();
              add();
            } else if (e.key === "Backspace" && !draft && value.length > 0) {
              remove(value[value.length - 1]);
            }
          }}
          onBlur={add}
          className="min-w-24 flex-1 bg-transparent py-0.5 text-sm outline-none placeholder:text-muted-foreground/70 disabled:cursor-not-allowed"
        />
      </div>
    </FieldShell>
  );
}
