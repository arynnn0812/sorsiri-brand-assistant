# Brand Intelligence Assistant

An AI chat interface with **real two-way shared state** between a Pydantic AI agent and a React UI, built for the Sorsiri Software Development Internship assessment.

A founder chats with the assistant about their brand. The agent captures what they say into a structured **Brand Brief** that updates live beside the chat. The founder can edit the brief by hand at any time, and the agent always works from the latest version, including when it writes copy for a specific market.

![Agent updates the Brand Brief while the user edits it](docs/screenshots/03-copy-from-latest-state.png)

---

## Contents

1. [Problem statement](#problem-statement)
2. [Features](#features)
3. [Technology stack](#technology-stack)
4. [Architecture](#architecture)
5. [Project structure](#project-structure)
6. [Setup and running](#setup-and-running)
7. [How shared state works](#how-shared-state-works)
8. [Agent tools](#agent-tools)
9. [API](#api)
10. [Testing](#testing)
11. [Design decisions](#design-decisions)
12. [Known limitations](#known-limitations)
13. [Future improvements](#future-improvements)

---

## Problem statement

Sorsiri turns founder context into a structured Brand OS, then generates culture-aware copy for each market. That needs two things working together:

- **A conversation**, because founders describe their brand naturally, not by filling in forms.
- **A structured record**, because copy for India and the UK must come from the same agreed facts, and the founder must be able to correct those facts directly.

The hard part is keeping both in sync: when the agent learns something, the record updates; when the founder corrects the record, the agent stops using the old version.

## Features

- **Streaming chat** with a Pydantic AI agent on Gemini, over the AG-UI protocol.
- **Live Brand Brief panel** with 11 fields: text fields and tag lists, grouped into Identity, Voice and Market.
- **Agent → UI updates:** the agent saves facts with typed tools, and the panel updates mid-reply. Changed fields are highlighted "Updated by assistant".
- **UI → agent updates:** any manual edit is sent as shared state on the next message, and the agent treats the brief as the source of truth.
- **Safe partial updates:** each tool owns specific fields and can't touch others. Every change is validated by Pydantic; invalid changes are rejected and nothing is modified.
- **Tool activity in the chat:** "Updating target markets…" → "Saved: Target markets.", or a clear warning if an update was rejected.
- **Copy writing from the latest brief:** `prepare_copy_brief` gives the model the current brief plus format and market rules before it writes.
- **Reload-safe:** the brief is saved in the browser and restored on reload.
- **Model fallback:** if Gemini 3.5 Flash is overloaded (503) or rate-limited, Pydantic AI's `FallbackModel` retries on Gemini 3.1 Flash-Lite automatically.
- **Error handling:** rate limits, a bad API key, a backend that's down and invalid state all show a plain-English banner. The chat keeps working afterwards.
- **Conflict-free editing:** the panel is read-only while the agent is responding, so a manual edit can never be overwritten by a stale snapshot.
- **Responsive:** side-by-side on desktop, Chat / Brief tabs on mobile.
- Onboarding message and starter prompts on an empty chat.

## Technology stack

| Layer | Technology | Version |
|---|---|---|
| Agent | Pydantic AI (`pydantic-ai-slim[ag-ui,google]`) | 2.75.0 |
| Protocol | AG-UI (`ag-ui-protocol`, `@ag-ui/client`) | 1.0.0 / 1.0.5 |
| Model | Gemini via the Gemini API (default `gemini-3.5-flash`) | — |
| Backend | Python 3.11+, FastAPI, Pydantic, pydantic-settings | FastAPI 0.165 |
| Frontend | Next.js (App Router), React, TypeScript | 16.4 / 19.3 |
| Chat UI and state | CopilotKit (`@copilotkit/react-core/v2`, `@copilotkit/runtime/v2`) | 1.90.2 |
| Styling | Tailwind CSS v4, shadcn/ui components, Lucide icons | 4.3 |
| Tests | pytest + pytest-asyncio, Playwright | — |

All versions were checked against PyPI/npm and pinned. Pydantic AI 2.x removed `agent.to_ag_ui()`, so the backend uses the current `AGUIAdapter.dispatch_request()` API.

## Architecture

```mermaid
flowchart LR
  subgraph Browser
    Chat["Chat panel<br/>CopilotChat + tool activity"]
    Brief["Brand Brief panel<br/>editable fields"]
    Hook["useBrandBrief()<br/>useAgent: state, setState, isRunning"]
    LS[("localStorage")]
    Chat --- Hook
    Brief --- Hook
    Hook <--> LS
  end

  subgraph Next["Next.js server"]
    RT["/api/copilotkit<br/>CopilotRuntime + HttpAgent"]
  end

  subgraph Py["FastAPI backend"]
    EP["POST /agent<br/>AGUIAdapter.dispatch_request"]
    AG["Pydantic AI agent<br/>StateDeps[BrandBrief]"]
    TL["Brand tools"]
    SV["brand_service<br/>validated partial updates"]
    EP --> AG --> TL --> SV
  end

  Gemini[("Gemini API")]

  Hook -- "run: messages + current brief" --> RT
  RT -- "AG-UI RunAgentInput (HTTP POST)" --> EP
  AG <-- "streaming" --> Gemini
  EP -- "SSE: TEXT_MESSAGE_*, TOOL_CALL_*, STATE_SNAPSHOT, RUN_ERROR" --> RT
  RT -- "events" --> Hook
```

**Why a Next.js route in the middle?** It follows CopilotKit's documented setup for Pydantic AI. The browser only talks to its own origin, the Python agent stays private, and the Gemini key never leaves the Python process.

## Project structure

```
sorsiri-brand-assistant/
├── backend/
│   ├── app/
│   │   ├── main.py               # App factory: CORS, routes
│   │   ├── config.py             # Env settings; fails fast with a clear message
│   │   ├── agents/
│   │   │   ├── brand_agent.py    # Agent, Gemini model, per-run brief instructions
│   │   │   └── prompts.py        # System instructions
│   │   ├── models/
│   │   │   ├── brand_brief.py    # BrandBrief schema + validation (the shared state)
│   │   │   └── agent_models.py   # Tool inputs/results (UpdateResult, CopyBrief)
│   │   ├── tools/brand_tools.py  # 7 tools; updates emit STATE_SNAPSHOT
│   │   ├── services/brand_service.py  # Pure logic: partial update, merge, copy brief
│   │   └── api/routes.py         # POST /agent (AG-UI), GET /health
│   ├── tests/
│   │   ├── test_brand_service.py # Unit tests
│   │   ├── test_agent_api.py     # Integration tests through the real AG-UI endpoint
│   │   ├── test_live_gemini.py   # Optional: real Gemini (RUN_LIVE_TESTS=1)
│   │   └── e2e/fake_agent_server.py   # Deterministic backend for browser tests
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── app/
│   │   ├── layout.tsx, page.tsx, globals.css
│   │   └── api/copilotkit/[[...slug]]/route.ts   # CopilotKit runtime → Python agent
│   ├── components/
│   │   ├── chat/          # ChatPanel, ToolActivity
│   │   ├── brand-brief/   # BrandBriefPanel, TextField, TagField, FieldShell
│   │   ├── layout/        # AssistantApp (provider), AppShell, AppHeader, ErrorBanner
│   │   └── ui/            # shadcn/ui: Button, Input, Textarea, Badge
│   ├── hooks/
│   │   ├── use-brand-brief.ts    # The only place UI reads/writes shared state
│   │   └── use-agent-errors.ts   # RUN_ERROR / failed runs → friendly message
│   ├── lib/               # Field config, normalisation, error mapping, constants
│   ├── types/brand-brief.ts
│   ├── e2e/shared-state.e2e.py   # Playwright end-to-end test
│   └── .env.example
└── docs/screenshots/
```

## Setup and running

**Prerequisites:** Python 3.11+, Node.js 20+, and a free Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey).

### 1. Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # then paste your key into GEMINI_API_KEY
python -m uvicorn app.main:create_app --factory --reload --port 8000
```

Check it: `curl localhost:8000/health` → `{"status":"ok","model":"gemini-3.5-flash","fallback_model":"gemini-3.1-flash-lite"}`

### 2. Frontend (second terminal)

```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

Open http://localhost:3000.

### Environment variables

| File | Variable | Purpose |
|---|---|---|
| `backend/.env` | `GEMINI_API_KEY` | **Required.** Gemini API key. Server-side only. |
| | `GEMINI_MODEL` | Model ID. Default `gemini-3.5-flash` (free tier at the time of writing); `gemini-3.1-flash-lite` is a lighter free option. |
| | `GEMINI_FALLBACK_MODEL` | Used automatically if the main model returns an error such as 503 "high demand" or 429. Default `gemini-3.1-flash-lite`; empty disables it. |
| | `CORS_ORIGINS` | Origins allowed to call the agent. Default `http://localhost:3000`. |
| | `MAX_MODEL_REQUESTS` | Cap on model calls per message (default 6) to protect the free-tier quota. |
| `frontend/.env.local` | `AGENT_URL` | Python AG-UI endpoint. Default `http://localhost:8000/agent`. |
| | `COPILOTKIT_TELEMETRY_DISABLED` | Opt out of CopilotKit telemetry. |

`.env` files are git-ignored. If `GEMINI_API_KEY` is missing, the backend refuses to start and says which variable to set.

**Free-tier note:** Gemini free-tier limits are applied per Google Cloud project, change over time, and differ by model. Check yours in AI Studio. One chat turn that saves a fact uses 2 model calls (tool call, then reply). If you hit a limit, the UI shows a rate-limit message; wait a minute or switch `GEMINI_MODEL`.

## How shared state works

**The state is the `BrandBrief` Pydantic model**, mirrored by the `BrandBrief` TypeScript type.

| Owner | What it holds |
|---|---|
| Frontend (`agent.state` in CopilotKit) | The current brief. It's sent with every run and persisted to localStorage. |
| Backend (`StateDeps[BrandBrief]`) | A validated copy for the length of one run. The backend stores nothing between runs. |

### Agent → UI

1. The user sends a message. CopilotKit posts an AG-UI `RunAgentInput` containing the messages and the current brief.
2. `AGUIAdapter` validates the brief against `BrandBrief` and puts it on `ctx.deps.state`. Invalid state gets HTTP 422 before the model runs.
3. The model calls a tool, e.g. `update_brand_voice(brand_voice="Friendly and professional")`.
4. The tool merges only that field via `brand_service.apply_update`, re-validates the whole brief, and returns a `ToolReturn` whose metadata carries an AG-UI `STATE_SNAPSHOT` event.
5. The adapter streams that event. CopilotKit replaces `agent.state`, `useAgent` re-renders, and the field updates and highlights while the reply is still streaming.

### UI → agent

1. The user edits a field. The edit is committed on blur or Enter, not on every keystroke.
2. `useBrandBrief.updateField` merges that one field into the current state and calls `agent.setState(...)`.
3. On the next message, the new brief is sent as `state`. The agent's instructions are rebuilt **every run** from `ctx.deps.state` by the `@agent.instructions` function, so the model sees the edited value.

### How stale state is prevented

- **One source of truth per run.** The brief is injected into the instructions on every run, and the prompt says the brief overrides anything said earlier in the chat. `prepare_copy_brief` reads `ctx.deps.state` at call time, so copy never comes from old chat messages.
- **No concurrent writers.** The panel is read-only while a run is in progress (`agent.isRunning`), so a user edit can't race an agent snapshot and get overwritten.
- **Snapshots are full and validated.** The agent always sends the complete, validated brief after a partial merge, so the UI can never receive a half-applied change.
- **Per-request deps.** A fresh `StateDeps` is created for every request, so concurrent users can't leak state into each other.
- **Reload consistency.** The brief is saved to localStorage after every change and restored into `agent.state` when the app connects, so a reload shows the same brief the agent will receive next.

## Agent tools

| Tool | Changes | Purpose |
|---|---|---|
| `update_brand_voice` | `brand_voice`, `brand_personality`, `communication_style` | How the brand sounds |
| `update_target_audience` | `target_audience` | Who it's for |
| `update_target_markets` | `target_markets` | Countries/regions; `replace`, `add` or `remove` |
| `update_brand_positioning` | `brand_positioning` | What it stands for and how it differs |
| `update_product_information` | `brand_name`, `company_description`, `products_services` | What the company is and sells |
| `update_vocabulary` | `words_to_use`, `words_to_avoid` | Brand vocabulary |
| `prepare_copy_brief` | — (read-only) | Returns the latest brief, format rules and market adaptation rules before the model writes copy |

Every update tool:

- takes only its own fields as typed, optional arguments
- treats `None` as "not provided", never as "clear this field"
- supports `add`/`remove`/`replace` for lists, so "also the UK" doesn't wipe India
- validates the merged brief and, on failure, returns `{"ok": false, "message": ...}` with no state change; the model then asks the user for a corrected value
- reports `changed_fields`, and sends a snapshot only when something actually changed

**Why `prepare_copy_brief` instead of a `generate_brand_copy` tool?** A tool that generated copy would need a second LLM call inside the tool, doubling cost and latency on a rate-limited free tier, and the result would be the same model writing the same text. Instead the tool supplies the grounding (current brief, format and market rules) and the agent writes the copy in its streamed reply. That gives one model call, streaming copy, and a guarantee that it's based on the latest brief.

## API

### `POST /agent` (backend)

AG-UI endpoint. Body: an AG-UI `RunAgentInput` (`threadId`, `runId`, `messages`, `state`, `tools`, `context`, `forwardedProps`). `state` must match `BrandBrief`.

| Response | When |
|---|---|
| `200 text/event-stream` | AG-UI events: `RUN_STARTED`, `TEXT_MESSAGE_*`, `TOOL_CALL_*`, `STATE_SNAPSHOT`, `RUN_FINISHED`, or `RUN_ERROR` for model/provider failures |
| `422` | `state` doesn't match the schema (unknown key, wrong type, too long). The model is not called. |

### `GET /health` (backend)

`{"status": "ok", "model": "<GEMINI_MODEL>"}`

### `/api/copilotkit/*` (frontend)

CopilotKit runtime endpoints (`/info`, `/agent/brand_assistant/run`, …), used by the CopilotKit client. Not called directly.

## Testing

### Backend unit and integration tests

```bash
cd backend && source .venv/bin/activate
pytest -q
```

25 tests. Integration tests run the **real** FastAPI app, agent, tools and AG-UI adapter; only the LLM is replaced by Pydantic AI's `FunctionModel`, so they're deterministic and need no key. They cover:

- streaming deltas arriving in order
- an agent update producing exactly one `STATE_SNAPSHOT` with other fields unchanged
- list `add` mode keeping existing items
- the model's instructions containing manually edited values, and not the stale ones
- `prepare_copy_brief` returning the latest voice without changing state
- invalid tool input rejected with no snapshot
- invalid client state refused with 422 before the model runs
- a Gemini 429 becoming a `RUN_ERROR` event
- the health check, the missing-key error message, and the key never appearing in `repr`

### Live Gemini tests (optional, uses your quota)

```bash
RUN_LIVE_TESTS=1 pytest tests/test_live_gemini.py -v
```

Runs Scenarios 1, 2/4 and 3 against real Gemini, asserting on behaviour (which tool ran, which fields changed) rather than exact wording.

### Browser end-to-end test

Runs the real UI, CopilotKit runtime and backend in Chrome, with a scripted model:

```bash
# terminal 1
cd backend && PYTHONPATH=. uvicorn tests.e2e.fake_agent_server:app --port 8000
# terminal 2
cd frontend && npm run build && npx next start -p 3000
# terminal 3
pip install playwright && python -m playwright install chromium
cd frontend && python3 e2e/shared-state.e2e.py --shots ../docs/screenshots
```

| Check | Result |
|---|---|
| Loads with onboarding, starters and an empty brief | ✅ |
| Scenario 1: agent update appears in the panel without reload | ✅ |
| Scenarios 2 + 4: agent builds on manual edits and leaves other fields alone | ✅ |
| Scenario 3: copy uses the latest manually edited voice | ✅ |
| Reload restores the same brief | ✅ |
| Provider error shows a friendly banner and the chat recovers | ✅ |
| Mobile layout switches between chat and brief | ✅ |

Also checked: `npm run typecheck`, `npm run lint`, `npm run build`.

## Design decisions

- **Business logic is framework-free.** `brand_service.py` has no FastAPI, agent or UI imports, so the rules (partial merge, list modes, validation) are unit-tested directly and every tool reuses them.
- **Strict schema on both sides.** `extra="forbid"` plus length and count limits on the backend; the frontend normalises to the same limits so normal use never hits a 422.
- **Commit on blur, not per keystroke.** One clean state change per edit, and no half-typed values sent to the agent.
- **Lock instead of merge during runs.** Field-level merging of concurrent edits is possible, but locking is simple, predictable and easy to explain. A run usually takes seconds.
- **The brief is the source of truth.** Chat history can contradict the brief after a manual edit; the instructions say the brief wins, and the brief is re-sent every run.
- **Tool calls are drawn as quiet activity lines,** not big cards. The panel highlight already shows *what* changed, so the chat only needs to show *that* something happened.
- **Client-only rendering for the assistant.** CopilotKit creates IDs during render and the brief comes from localStorage, so the page shell is prerendered and the assistant mounts on the client.
- **Fonts are self-hosted** via the `geist` package, so builds don't depend on reaching Google Fonts.

## Known limitations

- **Chat history isn't persisted.** A reload keeps the brief but starts a new conversation. Nothing is lost that matters, because the brief is what the agent uses.
- **Single user, single brief per browser.** There's no auth, and no server-side storage of briefs.
- **Free-tier rate limits.** Fast back-and-forth can hit Gemini's per-minute limit. The UI explains this, but it can't queue or retry automatically.
- **The agent decides when to save.** With a real LLM it occasionally asks to confirm instead of saving straight away. The prompt pushes it to save immediately, but it isn't guaranteed.
- **The panel is read-only during a run** (by design, see above).
- **Field highlighting is time-based** (4 seconds) rather than tracked until the user has seen it.

## Future improvements

- Persist threads and briefs server-side (e.g. Postgres) keyed by user, with Pydantic AI's server-managed message history.
- Use `STATE_DELTA` (JSON Patch) instead of full snapshots for large briefs.
- Human-in-the-loop confirmation before the agent overwrites a field the user edited by hand.
- Copy history: save generated copy per market and format next to the brief.
- Version history and undo for the brief.
- Retry with backoff on 429 (model fallback is already in place).
- Logfire or OpenTelemetry tracing of model and tool calls.
