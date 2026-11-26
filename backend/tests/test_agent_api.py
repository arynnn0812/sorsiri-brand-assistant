"""Integration tests: real app + agent + tools + AG-UI adapter; only the LLM is faked."""

from __future__ import annotations

from typing import Any

import pytest
from pydantic_ai.exceptions import ModelHTTPError
from pydantic_ai.messages import ModelRequest

from app.config import ConfigError, Settings, get_settings
from tests.conftest import events_of, run_input, text_only, tool_then_text



STARTING_STATE = {
    "brand_name": "Acme",
    "brand_voice": "Bold",
    "target_audience": "Early-stage startup founders",
    "target_markets": ["India"],
}


async def test_agent_streams_text_progressively(post_agent):
    status, events = await post_agent(text_only(["Hello", ", let's ", "define your brand."]), run_input({}, "Hi"))
    assert status == 200
    types = [e["type"] for e in events]
    assert types[0] == "RUN_STARTED" and types[-1] == "RUN_FINISHED"
    deltas = [e["delta"] for e in events_of(events, "TEXT_MESSAGE_CONTENT")]
    assert deltas == ["Hello", ", let's ", "define your brand."]


async def test_agent_update_sends_state_snapshot_and_preserves_other_fields(post_agent):
    """Scenario 1 + 4: agent updates one field; UI receives a snapshot; nothing else changes."""
    model = tool_then_text("update_brand_voice", {"brand_voice": "Friendly and professional"}, ["Saved."])
    status, events = await post_agent(model, run_input(STARTING_STATE, "Make the voice friendly and professional"))
    assert status == 200

    tool_calls = events_of(events, "TOOL_CALL_START")
    assert [t["toolCallName"] for t in tool_calls] == ["update_brand_voice"]

    snapshots = events_of(events, "STATE_SNAPSHOT")
    assert len(snapshots) == 1
    snap = snapshots[0]["snapshot"]
    assert snap["brand_voice"] == "Friendly and professional"
    for key in ("brand_name", "target_audience", "target_markets"):
        assert snap[key] == STARTING_STATE[key]


async def test_list_update_add_mode_keeps_existing_items(post_agent):
    model = tool_then_text("update_target_markets", {"markets": ["United Kingdom"], "mode": "add"}, ["Added."])
    _, events = await post_agent(model, run_input(STARTING_STATE, "Also the UK"))
    assert events_of(events, "STATE_SNAPSHOT")[0]["snapshot"]["target_markets"] == ["India", "United Kingdom"]


async def test_model_sees_latest_manually_edited_state(post_agent):
    """Scenarios 2 + 3: the state sent by the UI (after a manual edit) is what the model reads."""
    seen: dict[str, Any] = {}

    async def spy(messages, info):
        first = messages[0]
        assert isinstance(first, ModelRequest)
        seen["instructions"] = info.instructions or ""
        yield "Here is your introduction."

    edited = {**STARTING_STATE, "brand_voice": "Minimal and premium", "target_markets": ["India", "UK"]}
    status, _ = await post_agent(spy, run_input(edited, "Write a product introduction."))
    assert status == 200
    assert "Brand voice [brand_voice]: Minimal and premium" in seen["instructions"]
    assert "Target markets [target_markets]: India, UK" in seen["instructions"]
    assert "Bold" not in seen["instructions"]


async def test_copy_tool_reads_latest_state(post_agent):
    edited = {**STARTING_STATE, "brand_voice": "Minimal and premium"}
    model = tool_then_text("prepare_copy_brief", {"copy_format": "product_introduction"}, ["Intro..."])
    _, events = await post_agent(model, run_input(edited, "Write a product introduction."))
    results = events_of(events, "TOOL_CALL_RESULT")
    assert len(results) == 1
    assert "Minimal and premium" in results[0]["content"]
    assert events_of(events, "STATE_SNAPSHOT") == []  # reading copy context never changes state


async def test_invalid_agent_update_is_rejected_without_state_change(post_agent):
    model = tool_then_text("update_brand_voice", {"brand_voice": "x" * 500}, ["That was too long."])
    status, events = await post_agent(model, run_input(STARTING_STATE, "..."))
    assert status == 200
    assert events_of(events, "STATE_SNAPSHOT") == []
    result = events_of(events, "TOOL_CALL_RESULT")[0]["content"]
    assert '"ok":false' in result.replace(" ", "")
    assert events[-1]["type"] == "RUN_FINISHED"


async def test_invalid_client_state_is_refused(post_agent):
    for bad_state in ({"brand_name": "A", "hacked": True}, {"target_markets": "India"}, {"brand_voice": "x" * 999}):
        status, events = await post_agent(text_only(["hi"]), run_input(bad_state, "Hi"))
        assert status == 422  # refused before the model is called
        assert events == []


async def test_provider_error_becomes_run_error_event(post_agent):
    async def rate_limited(messages, info):
        raise ModelHTTPError(status_code=429, model_name="gemini-test", body={"error": "RESOURCE_EXHAUSTED"})
        yield  # pragma: no cover

    status, events = await post_agent(rate_limited, run_input(STARTING_STATE, "Hi"))
    assert status == 200
    errors = events_of(events, "RUN_ERROR")
    assert len(errors) == 1
    assert "429" in errors[0]["message"]


async def test_health_endpoint(settings):
    import httpx

    from app.main import create_app

    app = create_app(settings, agent=object())  # agent unused by /health
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get("/health")
    assert r.status_code == 200
    assert r.json()["model"] == settings.gemini_model


def test_missing_api_key_fails_with_clear_message(monkeypatch, tmp_path):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.chdir(tmp_path)  # no .env here
    get_settings.cache_clear()
    with pytest.raises(ConfigError, match="GEMINI_API_KEY"):
        get_settings()
    get_settings.cache_clear()


def test_settings_defaults():
    s = Settings(GEMINI_API_KEY="sk-secret-123", _env_file=None)  # type: ignore[call-arg]
    assert s.gemini_api_key.get_secret_value() == "sk-secret-123"
    assert "sk-secret-123" not in repr(s)  # key is never printed
    assert s.cors_origin_list == ["http://localhost:3000"]


def test_model_uses_fallback_when_configured():
    from pydantic_ai.models.fallback import FallbackModel
    from pydantic_ai.models.google import GoogleModel

    from app.agents.brand_agent import build_model

    with_fallback = build_model(Settings(GEMINI_API_KEY="k", _env_file=None))  # type: ignore[call-arg]
    assert isinstance(with_fallback, FallbackModel)
    without = build_model(Settings(GEMINI_API_KEY="k", GEMINI_FALLBACK_MODEL="", _env_file=None))  # type: ignore[call-arg]
    assert isinstance(without, GoogleModel)
