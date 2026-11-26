"use client";

import { CopilotKit } from "@copilotkit/react-core/v2";

import { AGENT_ID } from "@/lib/constants";
import { AppShell } from "./app-shell";

/** Client root: the CopilotKit provider, pointed at our Next.js runtime route. */
export function AssistantApp() {
  return (
    <CopilotKit
      runtimeUrl="/api/copilotkit"
      agent={AGENT_ID}
      showIntelligenceIndicator={false}
      // Errors are shown in our own friendly banner (see useAgentErrors).
      enableInspector={false}
    >
      <AppShell />
    </CopilotKit>
  );
}
