"""Agent tools that read and update the shared Brand Brief.

Each update tool changes only the fields it owns, goes through
``brand_service.apply_update`` for validation, and on success returns a
``ToolReturn`` carrying an AG-UI ``StateSnapshotEvent``. Pydantic AI's AG-UI
adapter sends that event to the frontend, which is how the Brand Brief panel
updates live while the agent is still talking.
"""

from __future__ import annotations

import logging
from typing import Any

from ag_ui.core import EventType, StateSnapshotEvent
from pydantic_ai import Agent, RunContext, ToolReturn
from pydantic_ai.ui import StateDeps

from app.models.agent_models import CopyBrief, CopyFormat, ListMode, UpdateResult
from app.models.brand_brief import FIELD_LABELS, BrandBrief
from app.services import brand_service

logger = logging.getLogger(__name__)

Ctx = RunContext[StateDeps[BrandBrief]]


def _commit(ctx: Ctx, changes: dict[str, Any]) -> ToolReturn:
    """Apply a partial update to shared state and broadcast the new snapshot."""
    try:
        updated, changed = brand_service.apply_update(ctx.deps.state, changes)
    except brand_service.BriefUpdateError as exc:
        logger.info("Rejected brief update %s: %s", list(changes), exc)
        return ToolReturn(
            return_value=UpdateResult(ok=False, message=f"Update rejected: {exc}. Nothing was changed.")
        )

    if not changed:
        return ToolReturn(
            return_value=UpdateResult(ok=True, message="Those values were already in the brief. Nothing changed.")
        )

    ctx.deps.state = updated
    labels = ", ".join(FIELD_LABELS[f] for f in changed)
    return ToolReturn(
        return_value=UpdateResult(ok=True, changed_fields=changed, message=f"Saved: {labels}."),
        metadata=[
            StateSnapshotEvent(type=EventType.STATE_SNAPSHOT, snapshot=updated.model_dump()),
        ],
    )


def register_brand_tools(agent: Agent[StateDeps[BrandBrief], str]) -> None:
    """Attach the Brand Brief tools to ``agent``."""

    @agent.tool
    def update_brand_voice(
        ctx: Ctx,
        brand_voice: str | None = None,
        personality_traits: list[str] | None = None,
        personality_mode: ListMode = "replace",
        communication_style: str | None = None,
    ) -> ToolReturn:
        """Save how the brand sounds.

        Args:
            brand_voice: Short description of the voice, e.g. "Professional but approachable".
            personality_traits: Personality adjectives, e.g. ["confident", "warm"].
            personality_mode: "replace", "add" or "remove" for personality_traits.
            communication_style: How the brand communicates, e.g. "Concise, plain English, no jargon".
        """
        changes: dict[str, Any] = {"brand_voice": brand_voice, "communication_style": communication_style}
        if personality_traits is not None:
            changes["brand_personality"] = brand_service.merge_list(
                ctx.deps.state.brand_personality, personality_traits, personality_mode
            )
        return _commit(ctx, changes)

    @agent.tool
    def update_target_audience(ctx: Ctx, target_audience: str) -> ToolReturn:
        """Save who the brand is for.

        Args:
            target_audience: The audience description, e.g. "Early-stage startup founders".
        """
        return _commit(ctx, {"target_audience": target_audience})

    @agent.tool
    def update_target_markets(ctx: Ctx, markets: list[str], mode: ListMode = "replace") -> ToolReturn:
        """Save the countries or regions the brand is launching in.

        Args:
            markets: Market names, e.g. ["India", "United Kingdom"].
            mode: "replace" for the full new list, "add" to append, "remove" to drop markets.
        """
        merged = brand_service.merge_list(ctx.deps.state.target_markets, markets, mode)
        return _commit(ctx, {"target_markets": merged})

    @agent.tool
    def update_brand_positioning(ctx: Ctx, brand_positioning: str) -> ToolReturn:
        """Save the brand's positioning: what it stands for and how it differs from alternatives.

        Args:
            brand_positioning: One or two sentences of positioning.
        """
        return _commit(ctx, {"brand_positioning": brand_positioning})

    @agent.tool
    def update_product_information(
        ctx: Ctx,
        brand_name: str | None = None,
        company_description: str | None = None,
        products_services: list[str] | None = None,
        products_mode: ListMode = "replace",
    ) -> ToolReturn:
        """Save the brand name, what the company does, and its products or services.

        Args:
            brand_name: The brand or company name.
            company_description: One or two sentences on what the company does.
            products_services: Product or service names.
            products_mode: "replace", "add" or "remove" for products_services.
        """
        changes: dict[str, Any] = {"brand_name": brand_name, "company_description": company_description}
        if products_services is not None:
            changes["products_services"] = brand_service.merge_list(
                ctx.deps.state.products_services, products_services, products_mode
            )
        return _commit(ctx, changes)

    @agent.tool
    def update_vocabulary(
        ctx: Ctx,
        words_to_use: list[str] | None = None,
        words_to_avoid: list[str] | None = None,
        mode: ListMode = "add",
    ) -> ToolReturn:
        """Save words or phrases the brand should use or avoid.

        Args:
            words_to_use: Preferred words or phrases.
            words_to_avoid: Words or phrases the brand must not use.
            mode: "replace", "add" or "remove", applied to whichever lists are given.
        """
        state = ctx.deps.state
        changes: dict[str, Any] = {}
        if words_to_use is not None:
            changes["words_to_use"] = brand_service.merge_list(state.words_to_use, words_to_use, mode)
        if words_to_avoid is not None:
            changes["words_to_avoid"] = brand_service.merge_list(state.words_to_avoid, words_to_avoid, mode)
        return _commit(ctx, changes)

    @agent.tool
    def prepare_copy_brief(ctx: Ctx, copy_format: CopyFormat, market: str | None = None) -> CopyBrief:
        """Get the latest brand context and writing rules before writing any marketing copy.

        Always call this before writing copy, so the copy reflects the current brief
        (including the user's manual edits), not earlier chat messages.

        Args:
            copy_format: The kind of copy to write.
            market: Optional target market to adapt the copy for, e.g. "United Kingdom".
        """
        return brand_service.build_copy_brief(ctx.deps.state, copy_format, market)
