"use client";

import dynamic from "next/dynamic";

/**
 * The assistant is rendered on the client only: CopilotKit creates thread and run IDs
 * (random UUIDs) while rendering, and the brief is restored from localStorage, so
 * prerendering it on the server would produce mismatched values.
 */
export const ClientApp = dynamic(() => import("./providers").then((m) => m.AssistantApp), {
  ssr: false,
  loading: () => (
    <div className="flex h-dvh items-center justify-center bg-muted/30 text-sm text-muted-foreground" role="status">
      Loading assistant…
    </div>
  ),
});
