"use client";

import { CopilotChat, useConfigureSuggestions, useDefaultRenderTool } from "@copilotkit/react-core/v2";

import { AGENT_ID } from "@/lib/constants";
import { ToolActivity } from "./tool-activity";

const STARTERS = [
  { title: "Define my brand voice", message: "Help me define my brand voice." },
  { title: "Describe our audience", message: "Our audience is early-stage startup founders." },
  { title: "Add target markets", message: "We want to expand into India and the UK." },
  { title: "Write a product intro", message: "Write a product introduction for the UK market." },
];

export function ChatPanel() {
  // Starter prompts while the conversation is empty.
  useConfigureSuggestions({ suggestions: STARTERS, available: "before-first-message" });

  // Every backend tool call is drawn as a compact activity line in the chat.
  useDefaultRenderTool(
    {
      render: ({ name, status, result }) => <ToolActivity name={name} status={status} result={result} />,
    },
    [],
  );

  return (
    <CopilotChat
      agentId={AGENT_ID}
      className="h-full"
      labels={{
        welcomeMessageText:
          "Tell me about your brand. I'll capture it in the Brand Brief and write copy for every market.",
        chatInputPlaceholder: "Tell me about your brand…",
        chatDisclaimerText: "The Brand Brief is the source of truth. You can edit it any time.",
      }}
    />
  );
}
