"use client";

import { useRef, useState } from "react";

import { Input, Textarea } from "@/components/ui/input";
import type { FieldConfig } from "@/types/brand-brief";
import { FieldShell } from "./field-shell";
import { useSavedFlash } from "./use-saved-flash";

interface TextFieldProps {
  config: FieldConfig;
  value: string;
  disabled: boolean;
  agentUpdated: boolean;
  onCommit: (value: string) => void;
}

/**
 * Edits locally and commits to shared state on blur (or Enter for one-line fields),
 * so the agent receives one clean update instead of one per keystroke.
 */
export function TextField({ config, value, disabled, agentUpdated, onCommit }: TextFieldProps) {
  const [draft, setDraft] = useState(value);
  const [focused, setFocused] = useState(false);
  const { justSaved, flash } = useSavedFlash();
  const cancelled = useRef(false);

  // While not editing, show the shared value directly so agent updates, resets and
  // reloads appear immediately. While editing, show the local draft.
  const shown = focused ? draft : value;

  const commit = () => {
    const next = draft.trim();
    if (next !== value) {
      onCommit(next);
      flash();
    }
    setDraft(next);
  };

  const id = `brief-${config.key}`;
  const nearLimit = focused && draft.length > config.maxLength * 0.8;
  const common = {
    id,
    value: shown,
    disabled,
    maxLength: config.maxLength,
    placeholder: config.placeholder,
    onFocus: () => {
      setDraft(value);
      setFocused(true);
    },
    onBlur: () => {
      setFocused(false);
      if (cancelled.current) {
        cancelled.current = false; // Escape: discard the edit
        return;
      }
      commit();
    },
  };

  return (
    <FieldShell
      id={id}
      label={config.label}
      agentUpdated={agentUpdated}
      justSaved={justSaved}
      hint={nearLimit ? `${draft.length}/${config.maxLength}` : undefined}
    >
      {config.kind === "longtext" ? (
        <Textarea {...common} rows={3} onChange={(e) => setDraft(e.target.value)} />
      ) : (
        <Input
          {...common}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter") (e.target as HTMLInputElement).blur();
            if (e.key === "Escape") {
              cancelled.current = true;
              (e.target as HTMLInputElement).blur();
            }
          }}
        />
      )}
    </FieldShell>
  );
}
