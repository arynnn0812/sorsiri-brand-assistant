import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";

interface AppHeaderProps {
  isReady: boolean;
  isAgentRunning: boolean;
}

export function AppHeader({ isReady, isAgentRunning }: AppHeaderProps) {
  const status = !isReady ? "Connecting" : isAgentRunning ? "Thinking" : "Ready";
  return (
    <header className="flex h-14 shrink-0 items-center justify-between border-b border-border bg-background px-4 md:px-6">
      <div className="flex items-center gap-3">
        <div className="grid size-8 place-items-center rounded-lg bg-primary text-sm font-semibold text-primary-foreground" aria-hidden>
          S
        </div>
        <div className="leading-tight">
          <h1 className="text-sm font-semibold tracking-tight">Brand Intelligence Assistant</h1>
          <p className="hidden text-xs text-muted-foreground sm:block">Capture your brand. Write for every market.</p>
        </div>
      </div>
      <div className="flex items-center gap-2">
        <Badge variant="outline" className="hidden md:inline-flex">
          Pydantic AI · AG-UI
        </Badge>
        <Badge variant="outline" aria-live="polite">
          <span
            className={cn(
              "size-1.5 rounded-full",
              !isReady ? "bg-amber-500" : isAgentRunning ? "animate-pulse bg-sky-500" : "bg-emerald-500",
            )}
          />
          {status}
        </Badge>
      </div>
    </header>
  );
}
