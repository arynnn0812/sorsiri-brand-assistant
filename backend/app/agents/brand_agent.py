"""The Brand Intelligence agent (Pydantic AI)."""

from __future__ import annotations

import logging

from pydantic_ai import Agent, RunContext
from pydantic_ai.exceptions import ModelAPIError, ModelHTTPError
from pydantic_ai.models import Model
from pydantic_ai.models.fallback import FallbackModel
from pydantic_ai.models.google import GoogleModel
from pydantic_ai.providers.google import GoogleProvider
from pydantic_ai.ui import StateDeps

from app.agents.prompts import BASE_INSTRUCTIONS, brief_block
from app.config import Settings
from app.models.brand_brief import BrandBrief
from app.services.brand_service import describe_brief
from app.tools.brand_tools import register_brand_tools

BrandDeps = StateDeps[BrandBrief]

logger = logging.getLogger(__name__)


def _log_and_fall_back(exc: Exception) -> bool:
    """Log why a model failed (so the terminal shows 503 vs 429 vs bad key), then decide on fallback."""
    if isinstance(exc, ModelHTTPError):
        logger.warning("Model %s failed: HTTP %s %s", exc.model_name, exc.status_code, str(exc.body)[:200])
    else:
        logger.warning("Model call failed: %s", exc)
    return isinstance(exc, ModelAPIError)


def build_model(settings: Settings) -> Model:
    """Gemini via the Gemini API (Google AI Studio key). The key stays on the server.

    If a fallback model is configured, requests that fail with an API error
    (e.g. 503 "high demand" or 429 rate limit) are retried on it automatically.
    """
    provider = GoogleProvider(api_key=settings.gemini_api_key.get_secret_value())
    primary = GoogleModel(settings.gemini_model, provider=provider)
    fallback_name = settings.gemini_fallback_model.strip()
    if not fallback_name or fallback_name == settings.gemini_model:
        return primary
    return FallbackModel(
        primary,
        GoogleModel(fallback_name, provider=provider),
        fallback_on=_log_and_fall_back,
    )


def build_agent(model: Model | str | None = None) -> Agent[BrandDeps, str]:
    """Create the agent. ``model`` can be None and supplied per run (tests do this)."""
    agent: Agent[BrandDeps, str] = Agent(
        model,
        deps_type=BrandDeps,
        output_type=str,
        instructions=BASE_INSTRUCTIONS,
        name="brand_assistant",
    )

    @agent.instructions
    def current_brief(ctx: RunContext[BrandDeps]) -> str:
        # Re-evaluated on every run from the state the frontend just sent,
        # so manual edits are always what the model sees.
        return brief_block(describe_brief(ctx.deps.state))

    register_brand_tools(agent)
    return agent
