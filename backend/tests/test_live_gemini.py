"""Live checks against the real Gemini API (the four shared-state scenarios).

Skipped by default. Run them yourself with a real key:

    RUN_LIVE_TESTS=1 pytest tests/test_live_gemini.py -v

They make about 8-10 Gemini requests, which fits in the free tier.
Assertions are about behaviour (which tool ran, which fields changed),
not exact wording, since model replies vary.
"""

from __future__ import annotations

import os

import httpx
import pytest

from app.agents.brand_agent import build_agent, build_model
from app.config import get_settings
from app.main import create_app
from tests.conftest import events_of, parse_sse, run_input

pytestmark = pytest.mark.skipif(os.getenv("RUN_LIVE_TESTS") != "1", reason="set RUN_LIVE_TESTS=1 to call Gemini")


async def _run(state: dict, text: str) -> list[dict]:
    settings = get_settings()
    app = create_app(settings, build_agent(build_model(settings)))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t", timeout=90) as client:
        resp = await client.post("/agent", json=run_input(state, text))
    assert resp.status_code == 200
    events = parse_sse(resp.text)
    assert not events_of(events, "RUN_ERROR"), events_of(events, "RUN_ERROR")
    return events


def _final_state(events: list[dict], initial: dict) -> dict:
    snaps = events_of(events, "STATE_SNAPSHOT")
    return snaps[-1]["snapshot"] if snaps else initial


async def test_live_agent_updates_voice_only():
    initial = {"brand_name": "Acme", "target_markets": ["India"]}
    events = await _run(initial, "Our brand voice should be friendly and professional.")
    assert events_of(events, "TEXT_MESSAGE_CONTENT"), "expected a streamed reply"
    state = _final_state(events, initial)
    assert "friendly" in state.get("brand_voice", "").lower()
    assert state["brand_name"] == "Acme"
    assert state["target_markets"] == ["India"]


async def test_live_agent_adds_market_to_manual_edit():
    initial = {"brand_voice": "Minimal and premium", "target_markets": ["India"]}
    events = await _run(initial, "We also want to launch in the UK.")
    state = _final_state(events, initial)
    markets = [m.lower() for m in state["target_markets"]]
    assert "india" in markets
    assert any("uk" in m or "united kingdom" in m for m in markets)
    assert state["brand_voice"] == "Minimal and premium"


async def test_live_copy_uses_manually_edited_voice():
    initial = {
        "brand_name": "Acme",
        "brand_voice": "Minimal and premium",
        "products_services": ["Brand OS"],
        "target_audience": "Early-stage founders",
    }
    events = await _run(initial, "Write a product introduction.")
    tools = [e["toolCallName"] for e in events_of(events, "TOOL_CALL_START")]
    assert "prepare_copy_brief" in tools
    results = " ".join(e["content"] for e in events_of(events, "TOOL_CALL_RESULT"))
    assert "Minimal and premium" in results
    assert not events_of(events, "STATE_SNAPSHOT"), "writing copy must not change the brief"
