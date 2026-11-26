"""Business logic for reading and changing the Brand Brief.

Kept free of any web, agent or UI code so it can be unit-tested directly
and reused by every tool. All changes go through ``apply_update``, which
merges only the requested fields and re-validates the whole brief, so an
update can never touch unrelated fields or leave the brief invalid.
"""

from __future__ import annotations

from typing import Any

from pydantic import ValidationError

from app.models.agent_models import CopyBrief, CopyFormat, ListMode
from app.models.brand_brief import FIELD_LABELS, BrandBrief


class BriefUpdateError(ValueError):
    """Raised when a requested update is invalid. The brief is left unchanged."""


def _readable_errors(error: ValidationError) -> str:
    parts = []
    for err in error.errors():
        loc = ".".join(str(p) for p in err["loc"]) or "brief"
        parts.append(f"{loc}: {err['msg']}")
    return "; ".join(parts)


def apply_update(brief: BrandBrief, changes: dict[str, Any]) -> tuple[BrandBrief, list[str]]:
    """Return a new brief with ``changes`` applied, plus the names of fields that changed.

    Only keys present in ``changes`` are touched. Values of ``None`` mean
    "not provided" and are ignored. The merged result is validated as a whole;
    on failure a ``BriefUpdateError`` is raised and the original is untouched.
    """
    unknown = set(changes) - set(BrandBrief.model_fields)
    if unknown:
        raise BriefUpdateError(f"Unknown brief field(s): {', '.join(sorted(unknown))}")

    provided = {k: v for k, v in changes.items() if v is not None}
    if not provided:
        raise BriefUpdateError("No values were provided to update.")

    current = brief.model_dump()
    merged = {**current, **provided}
    try:
        updated = BrandBrief.model_validate(merged)
    except ValidationError as exc:
        raise BriefUpdateError(_readable_errors(exc)) from exc

    new = updated.model_dump()
    changed = [name for name in provided if new[name] != current[name]]
    return updated, changed


def merge_list(current: list[str], items: list[str], mode: ListMode) -> list[str]:
    """Combine a list field with new items according to ``mode``."""
    if mode == "replace":
        return list(items)
    if mode == "add":
        return [*current, *items]
    remove = {i.strip().casefold() for i in items}
    return [c for c in current if c.strip().casefold() not in remove]


def describe_brief(brief: BrandBrief) -> str:
    """Render the brief as text for the system prompt. Empty fields are listed as missing."""
    lines: list[str] = []
    for name, value in brief.model_dump().items():
        label = FIELD_LABELS[name]
        if isinstance(value, list):
            rendered = ", ".join(value) if value else "(not set)"
        else:
            rendered = value or "(not set)"
        lines.append(f"- {label} [{name}]: {rendered}")
    return "\n".join(lines)


_FORMAT_GUIDANCE: dict[str, str] = {
    "product_introduction": "2 short paragraphs: what it is, who it is for, why it matters.",
    "tagline": "Offer 3 options, each under 10 words.",
    "social_post": "One post under 60 words with a clear call to action.",
    "website_hero": "A headline under 10 words and a subheading under 25 words.",
    "email": "Subject line plus a body under 120 words.",
    "ad_copy": "A headline and one supporting line, under 30 words total.",
}

# Fields copy cannot be written well without.
_ESSENTIAL_FOR_COPY = ("brand_voice", "target_audience", "products_services")


def build_copy_brief(brief: BrandBrief, copy_format: CopyFormat, market: str | None) -> CopyBrief:
    """Collect the latest brand context and rules for writing one piece of copy."""
    context = {name: value for name, value in brief.model_dump().items() if value}
    missing = [FIELD_LABELS[f] for f in _ESSENTIAL_FOR_COPY if not getattr(brief, f)]

    guidance = [_FORMAT_GUIDANCE[copy_format]]
    if brief.brand_voice:
        guidance.append(f"Write in this voice: {brief.brand_voice}.")
    if brief.communication_style:
        guidance.append(f"Communication style: {brief.communication_style}.")
    if brief.words_to_use:
        guidance.append(f"Work in some of these words naturally: {', '.join(brief.words_to_use)}.")
    if brief.words_to_avoid:
        guidance.append(f"Never use these words: {', '.join(brief.words_to_avoid)}.")
    if market:
        guidance.append(
            f"Adapt for {market}: local spelling, idiom, references and level of formality. "
            "Do not use stereotypes."
        )
    if missing:
        guidance.append(
            "Some essentials are missing; write a sensible draft anyway and say which "
            "details would improve it."
        )

    return CopyBrief(
        copy_format=copy_format,
        market=market,
        brand_context=context,
        missing_fields=missing,
        guidance=guidance,
    )
