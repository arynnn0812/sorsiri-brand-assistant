/**
 * CopilotKit runtime endpoint.
 *
 * The browser talks to this route; this route forwards each run to the
 * Python agent over AG-UI (HTTP + server-sent events). The Gemini API key
 * lives only in the Python backend, never here and never in the browser.
 */
import { CopilotRuntime, createCopilotRuntimeHandler } from "@copilotkit/runtime/v2";
import { HttpAgent } from "@ag-ui/client";

import { AGENT_ID } from "@/lib/constants";

const AGENT_URL = process.env.AGENT_URL ?? "http://localhost:8000/agent";

const runtime = new CopilotRuntime({
  agents: {
    [AGENT_ID]: new HttpAgent({ url: AGENT_URL }),
  },
});

const handler = createCopilotRuntimeHandler({
  runtime,
  basePath: "/api/copilotkit",
});

export const GET = handler;
export const POST = handler;
