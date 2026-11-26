"""FastAPI application entry point.

Run with:  uvicorn app.main:create_app --factory --reload --port 8000
(The factory form means importing this module never needs an API key; tests rely on that.)
"""

from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.agents.brand_agent import build_agent, build_model
from app.api.routes import build_router
from app.config import Settings, get_settings

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")


def create_app(settings: Settings | None = None, agent=None) -> FastAPI:
    """Build the app. Tests pass their own settings/agent; production reads the environment."""
    settings = settings or get_settings()
    agent = agent or build_agent(build_model(settings))

    app = FastAPI(title="Sorsiri Brand Intelligence Assistant", version="1.0.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )
    app.include_router(
        build_router(
            agent,
            model_name=settings.gemini_model,
            fallback_model=settings.gemini_fallback_model,
            max_requests=settings.max_model_requests_per_run,
        )
    )
    return app
