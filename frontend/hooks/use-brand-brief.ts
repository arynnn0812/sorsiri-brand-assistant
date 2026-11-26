"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useAgent, UseAgentUpdate } from "@copilotkit/react-core/v2";

import { AGENT_HIGHLIGHT_MS, AGENT_ID, BRIEF_STORAGE_KEY } from "@/lib/constants";
import { changedFields, EMPTY_BRIEF, loadStoredBrief, normalizeBrief, storeBrief } from "@/lib/brand-brief";
import type { BrandBrief, BriefField } from "@/types/brand-brief";

export interface UseBrandBrief {
  brief: BrandBrief;
  /** True while the agent is running; the panel is read-only then to avoid conflicting writes. */
  isAgentRunning: boolean;
  /** False until CopilotKit has connected to the runtime. */
  isReady: boolean;
  /** Fields the agent changed in the last few seconds (for highlighting). */
  agentUpdated: ReadonlySet<BriefField>;
  /** Write one field. Only that field changes; everything else is preserved. */
  updateField: <K extends BriefField>(key: K, value: BrandBrief[K]) => void;
  resetBrief: () => void;
}

/**
 * The single place the UI reads and writes shared agent state.
 *
 * - Reads `agent.state` (kept in sync by AG-UI STATE_SNAPSHOT events from the backend).
 * - Writes with `agent.setState`, which CopilotKit sends as `state` on the next run,
 *   so the agent always sees the latest manual edits.
 * - Persists to localStorage so a page reload restores the same brief.
 */
export function useBrandBrief(): UseBrandBrief {
  const { agent, isReady } = useAgent({
    agentId: AGENT_ID,
    updates: [UseAgentUpdate.OnStateChanged, UseAgentUpdate.OnRunStatusChanged],
  });

  // Key on the serialized state so the brief only changes identity when its content changes.
  const stateJson = JSON.stringify(agent.state ?? {});
  const brief = useMemo(() => normalizeBrief(JSON.parse(stateJson)), [stateJson]);
  const isAgentRunning = agent.isRunning;

  // Restore the persisted brief once the real agent is connected.
  const restored = useRef(false);
  useEffect(() => {
    if (!isReady || restored.current) return;
    restored.current = true;
    const stored = loadStoredBrief(BRIEF_STORAGE_KEY);
    agent.setState(stored ?? EMPTY_BRIEF);
  }, [agent, isReady]);

  // Persist every change after the restore has happened.
  useEffect(() => {
    if (restored.current) storeBrief(BRIEF_STORAGE_KEY, brief);
  }, [brief]);

  // Highlight fields that changed while the agent was running (edits are locked then,
  // so any change during a run came from the agent).
  const [agentUpdated, setAgentUpdated] = useState<ReadonlySet<BriefField>>(new Set());
  const previous = useRef<BrandBrief>(brief);
  useEffect(() => {
    const changed = changedFields(previous.current, brief);
    previous.current = brief;
    if (!isAgentRunning || changed.length === 0) return;
    setAgentUpdated((cur) => new Set([...cur, ...changed]));
    const timer = window.setTimeout(() => {
      setAgentUpdated((cur) => {
        const next = new Set(cur);
        changed.forEach((f) => next.delete(f));
        return next;
      });
    }, AGENT_HIGHLIGHT_MS);
    return () => window.clearTimeout(timer);
  }, [brief, isAgentRunning]);

  const updateField = useCallback(
    <K extends BriefField>(key: K, value: BrandBrief[K]) => {
      if (agent.isRunning) return; // guarded in the UI too
      const current = normalizeBrief(agent.state);
      agent.setState(normalizeBrief({ ...current, [key]: value }));
    },
    [agent],
  );

  const resetBrief = useCallback(() => {
    if (!agent.isRunning) agent.setState(EMPTY_BRIEF);
  }, [agent]);

  return { brief, isAgentRunning, isReady, agentUpdated, updateField, resetBrief };
}
