"""Typed inputs and results used by the agent's tools."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

ListMode = Literal["replace", "add", "remove"]
"""How a list field is changed: replace the whole list, add items, or remove items."""

CopyFormat = Literal[
    "product_introduction",
    "tagline",
    "social_post",
    "website_hero",
    "email",
    "ad_copy",
]


class UpdateResult(BaseModel):
    """What a brief-updating tool reports back to the model."""

    ok: bool
    changed_fields: list[str] = Field(default_factory=list)
    message: str


class CopyBrief(BaseModel):
    """Everything the model needs to write on-brand copy, built from the latest brief."""

    copy_format: CopyFormat
    market: str | None
    brand_context: dict[str, str | list[str]]
    missing_fields: list[str]
    guidance: list[str]
