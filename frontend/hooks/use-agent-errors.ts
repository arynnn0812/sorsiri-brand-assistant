"use client";

import { useCallback, useEffect, useState } from "react";
import { useAgent } from "@copilotkit/react-core/v2";

import { AGENT_ID } from "@/lib/constants";
import { friendlyError } from "@/lib/errors";

/**
 * Listens to the agent's run lifecycle and turns failures into a friendly message:
 * - RUN_ERROR events streamed by the backend (e.g. Gemini 429, invalid API key)
 * - runs that fail before or during streaming (backend down, HTTP 422/500)
 * A new run clears the previous error.
 */
export function useAgentErrors() {
  const { agent } = useAgent({ agentId: AGENT_ID });
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const sub = agent.subscribe({
      onRunInitialized: () => setError(null),
      onRunErrorEvent: ({ event }) => {
        console.warn("[assistant] RUN_ERROR", event.message);
        setError(friendlyError(event.message));
      },
      onRunFailed: ({ error: err }) => {
        console.warn("[assistant] run failed", err);
        // A RUN_ERROR event usually arrives first with the specific reason; keep it.
        setError((current) => current ?? friendlyError(err?.message));
      },
    });
    return () => sub.unsubscribe();
  }, [agent]);

  const dismiss = useCallback(() => setError(null), []);
  return { error, dismiss };
}
