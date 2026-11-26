"use client";

import { useState } from "react";
import { MessageSquare, NotebookPen } from "lucide-react";

import { BrandBriefPanel } from "@/components/brand-brief/brand-brief-panel";
import { ChatPanel } from "@/components/chat/chat-panel";
import { useAgentErrors } from "@/hooks/use-agent-errors";
import { useBrandBrief } from "@/hooks/use-brand-brief";
import { BRIEF_FIELDS, isFilled } from "@/lib/brand-brief";
import { cn } from "@/lib/utils";
import { AppHeader } from "./app-header";
import { ErrorBanner } from "./error-banner";

type MobileTab = "chat" | "brief";

export function AppShell() {
  const briefState = useBrandBrief();
  const { error, dismiss } = useAgentErrors();
  const [tab, setTab] = useState<MobileTab>("chat");

  const filled = BRIEF_FIELDS.filter((k) => isFilled(briefState.brief[k])).length;
  const unseenUpdates = tab === "chat" && briefState.agentUpdated.size > 0;

  return (
    <div className="flex h-dvh flex-col bg-muted/30">
      <AppHeader isReady={briefState.isReady} isAgentRunning={briefState.isAgentRunning} />
      {error && <ErrorBanner message={error} onDismiss={dismiss} />}

      {/* Mobile: switch between chat and brief. Desktop shows both side by side. */}
      <nav className="flex border-b border-border bg-background md:hidden" aria-label="View">
        {(
          [
            { id: "chat", label: "Chat", icon: MessageSquare },
            { id: "brief", label: `Brief · ${filled}/${BRIEF_FIELDS.length}`, icon: NotebookPen },
          ] as const
        ).map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            type="button"
            onClick={() => setTab(id)}
            aria-current={tab === id ? "page" : undefined}
            className={cn(
              "relative flex flex-1 items-center justify-center gap-1.5 py-2.5 text-sm font-medium text-muted-foreground",
              tab === id && "text-foreground after:absolute after:inset-x-6 after:bottom-0 after:h-0.5 after:bg-foreground",
            )}
          >
            <Icon className="size-4" />
            {label}
            {id === "brief" && unseenUpdates && <span className="size-1.5 rounded-full bg-sky-500" aria-label="New updates" />}
          </button>
        ))}
      </nav>

      <main className="flex min-h-0 flex-1 gap-0 md:gap-4 md:p-4">
        <div
          className={cn(
            "min-h-0 min-w-0 flex-1 overflow-hidden bg-background md:rounded-xl md:border md:border-border md:shadow-sm",
            tab !== "chat" && "hidden md:block",
          )}
        >
          <ChatPanel />
        </div>
        <aside
          className={cn(
            "min-h-0 w-full overflow-hidden bg-background md:w-[380px] md:shrink-0 md:rounded-xl md:border md:border-border md:shadow-sm lg:w-[420px]",
            tab !== "brief" && "hidden md:block",
          )}
        >
          <BrandBriefPanel {...briefState} />
        </aside>
      </main>
    </div>
  );
}
