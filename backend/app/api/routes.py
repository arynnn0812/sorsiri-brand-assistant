"""HTTP routes: the AG-UI agent endpoint and a health check."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from pydantic_ai import Agent
from pydantic_ai.ui import StateDeps
from pydantic_ai.ui.ag_ui import AGUIAdapter
from pydantic_ai.usage import UsageLimits
from starlette.responses import Response

from app.models.brand_brief import BrandBrief

logger = logging.getLogger(__name__)


def build_router(
    agent: Agent[StateDeps[BrandBrief], str], *, model_name: str, fallback_model: str, max_requests: int
) -> APIRouter:
    router = APIRouter()

    @router.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok", "model": model_name, "fallback_model": fallback_model}

    @router.post("/agent")
    async def run_agent(request: Request) -> Response:
        """AG-UI endpoint. Streams text, tool-call and state events back as SSE.

        A fresh ``StateDeps`` is created per request: the adapter writes the
        client's state onto it, so sharing one instance would let concurrent
        runs overwrite each other.
        """
        try:
            return await AGUIAdapter.dispatch_request(
                request,
                agent=agent,
                deps=StateDeps(BrandBrief()),
                usage_limits=UsageLimits(request_limit=max_requests),
            )
        except ValidationError as exc:
            # The client sent a Brand Brief that doesn't match the schema. Refuse before the model runs.
            fields = sorted({".".join(str(p) for p in e["loc"]) for e in exc.errors()})
            logger.info("Rejected invalid client state: %s", fields)
            return JSONResponse(
                {"error": "Invalid Brand Brief state", "fields": fields},
                status_code=422,
            )
        except Exception:  # pragma: no cover - last-resort guard; stream errors become RUN_ERROR events
            logger.exception("Agent request failed before streaming started")
            return JSONResponse({"error": "The agent could not start. Check the server logs."}, status_code=500)

    return router
