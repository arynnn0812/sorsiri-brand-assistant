"""Shared test helpers.

Integration tests run the real FastAPI app, the real Pydantic AI agent and
tools, and the real AG-UI adapter. Only the LLM is replaced, by Pydantic AI's
``FunctionModel``, so tests are deterministic and need no API key or network.
"""

from __future__ import annotations

import json
import os
from collections.abc import AsyncIterator, Callable
from typing import Any

import httpx
import pytest

os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")

from pydantic_ai.messages import ModelMessage, ModelRequest, ToolReturnPart  # noqa: E402
from pydantic_ai.models.function import AgentInfo, DeltaToolCall, FunctionModel  # noqa: E402

from app.agents.brand_agent import build_agent  # noqa: E402
from app.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402

StreamFn = Callable[[list[ModelMessage], AgentInfo], AsyncIterator[Any]]


def tool_then_text(tool_name: str, args: dict[str, Any], reply: list[str]) -> StreamFn:
    """A fake model that calls one tool, then streams ``reply`` once the tool has returned."""

    async def stream(messages: list[ModelMessage], info: AgentInfo) -> AsyncIterator[Any]:
        last = messages[-1]
        if isinstance(last, ModelRequest) and any(isinstance(p, ToolReturnPart) for p in last.parts):
            for chunk in reply:
                yield chunk
            return
        yield {0: DeltaToolCall(name=tool_name, json_args=json.dumps(args), tool_call_id="call_1")}

    return stream


def text_only(reply: list[str]) -> StreamFn:
    async def stream(messages: list[ModelMessage], info: AgentInfo) -> AsyncIterator[Any]:
        for chunk in reply:
            yield chunk

    return stream


def run_input(state: dict[str, Any] | None, text: str, *, thread_id: str = "thread-1") -> dict[str, Any]:
    """A minimal AG-UI RunAgentInput, as CopilotKit's HttpAgent sends it."""
    return {
        "threadId": thread_id,
        "runId": "run-1",
        "state": state if state is not None else {},
        "messages": [{"id": "msg-1", "role": "user", "content": text}],
        "tools": [],
        "context": [],
        "forwardedProps": {},
    }


def parse_sse(body: str) -> list[dict[str, Any]]:
    return [json.loads(line[5:]) for line in body.splitlines() if line.startswith("data:")]


def events_of(events: list[dict[str, Any]], kind: str) -> list[dict[str, Any]]:
    return [e for e in events if e["type"] == kind]


@pytest.fixture
def settings() -> Settings:
    return Settings(GEMINI_API_KEY="test-key", _env_file=None)  # type: ignore[call-arg]


@pytest.fixture
def post_agent(settings: Settings):
    """Run one AG-UI request against the real app with a fake model; return parsed events."""

    async def _post(stream_fn: StreamFn, body: dict[str, Any]) -> tuple[int, list[dict[str, Any]]]:
        agent = build_agent(FunctionModel(stream_function=stream_fn))
        app = create_app(settings, agent)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.post("/agent", json=body, headers={"accept": "text/event-stream"})
        return resp.status_code, parse_sse(resp.text) if resp.status_code == 200 else []

    return _post
