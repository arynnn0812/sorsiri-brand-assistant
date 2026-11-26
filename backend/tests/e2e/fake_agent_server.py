"""Backend for browser end-to-end tests: the real app, agent, tools and AG-UI
adapter, with Gemini replaced by a small scripted model so runs are deterministic
and need no API key.

Run:  PYTHONPATH=. uvicorn tests.e2e.fake_agent_server:app --port 8000
"""

from __future__ import annotations

import json
import os
from collections.abc import AsyncIterator
from typing import Any

os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")

from pydantic_ai.exceptions import ModelHTTPError  # noqa: E402
from pydantic_ai.messages import ModelMessage, ModelRequest, ToolReturnPart, UserPromptPart  # noqa: E402
from pydantic_ai.models.function import AgentInfo, DeltaToolCall, FunctionModel  # noqa: E402

from app.agents.brand_agent import build_agent  # noqa: E402
from app.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402


def _last_user_text(messages: list[ModelMessage]) -> str:
    for msg in reversed(messages):
        if isinstance(msg, ModelRequest):
            for part in reversed(msg.parts):
                if isinstance(part, UserPromptPart) and isinstance(part.content, str):
                    return part.content.lower()
    return ""


def _call(name: str, args: dict[str, Any]) -> dict[int, DeltaToolCall]:
    return {0: DeltaToolCall(name=name, json_args=json.dumps(args), tool_call_id=f"call_{name}")}


async def scripted(messages: list[ModelMessage], info: AgentInfo) -> AsyncIterator[Any]:
    last = messages[-1]
    returns = [p for p in last.parts if isinstance(p, ToolReturnPart)] if isinstance(last, ModelRequest) else []
    if returns:
        content = returns[0].model_response_str()
        if returns[0].tool_name == "prepare_copy_brief":
            voice = json.loads(content)["brand_context"].get("brand_voice", "(none)")
            for chunk in ["Here is your product introduction, ", f"written in a {voice} voice."]:
                yield chunk
        else:
            yield "Done — "
            yield "I've updated the Brand Brief."
        return

    text = _last_user_text(messages)
    if "rate limit" in text:
        raise ModelHTTPError(status_code=429, model_name="gemini-test", body={"error": "RESOURCE_EXHAUSTED"})
    if "voice" in text:
        yield _call("update_brand_voice", {"brand_voice": "Friendly and professional"})
    elif "uk" in text:
        yield _call("update_target_markets", {"markets": ["United Kingdom"], "mode": "add"})
    elif "introduction" in text:
        yield _call("prepare_copy_brief", {"copy_format": "product_introduction"})
    else:
        for chunk in ["Let's start ", "with your brand personality. ", "How should your brand sound?"]:
            yield chunk


app = create_app(
    Settings(GEMINI_API_KEY="e2e-not-used", GEMINI_MODEL="scripted", _env_file=None),  # type: ignore[call-arg]
    build_agent(FunctionModel(stream_function=scripted)),
)
