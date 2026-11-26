"""The Brand Brief: the structured state shared between the agent and the UI.

Every field is optional so a brief can be filled in gradually, one
conversation turn (or one manual edit) at a time. Validation keeps values
tidy and bounded so neither the model nor the client can push junk into
shared state.
"""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

# Short text: names, voice, audience. Long text: descriptions, positioning.
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)]
LongText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=1500)]
ListItem = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]

MAX_LIST_ITEMS = 20

ListField = Literal[
    "brand_personality",
    "products_services",
    "target_markets",
    "words_to_use",
    "words_to_avoid",
]
TextField = Literal[
    "brand_name",
    "company_description",
    "brand_voice",
    "target_audience",
    "communication_style",
    "brand_positioning",
]
BriefField = Literal[TextField, ListField]


def _dedupe(items: list[str]) -> list[str]:
    """Remove empty and case-insensitive duplicate items, keeping order."""
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        key = item.strip().casefold()
        if key and key not in seen:
            seen.add(key)
            out.append(item.strip())
    return out


class BrandBrief(BaseModel):
    """Structured brand context captured from the founder."""

    # Unknown keys from the client are rejected rather than silently stored.
    model_config = ConfigDict(extra="forbid", validate_assignment=True)

    brand_name: ShortText = ""
    company_description: LongText = ""
    brand_voice: ShortText = ""
    brand_personality: list[ListItem] = Field(default_factory=list, max_length=MAX_LIST_ITEMS)
    target_audience: LongText = ""
    products_services: list[ListItem] = Field(default_factory=list, max_length=MAX_LIST_ITEMS)
    target_markets: list[ListItem] = Field(default_factory=list, max_length=MAX_LIST_ITEMS)
    communication_style: ShortText = ""
    words_to_use: list[ListItem] = Field(default_factory=list, max_length=MAX_LIST_ITEMS)
    words_to_avoid: list[ListItem] = Field(default_factory=list, max_length=MAX_LIST_ITEMS)
    brand_positioning: LongText = ""

    @field_validator(
        "brand_personality",
        "products_services",
        "target_markets",
        "words_to_use",
        "words_to_avoid",
        mode="after",
    )
    @classmethod
    def _clean_list(cls, value: list[str]) -> list[str]:
        return _dedupe(value)

    def filled_fields(self) -> list[str]:
        """Names of fields that currently hold a value."""
        return [name for name, value in self.model_dump().items() if value]

    def empty_fields(self) -> list[str]:
        return [name for name, value in self.model_dump().items() if not value]


FIELD_LABELS: dict[str, str] = {
    "brand_name": "Brand name",
    "company_description": "Company description",
    "brand_voice": "Brand voice",
    "brand_personality": "Brand personality",
    "target_audience": "Target audience",
    "products_services": "Products / services",
    "target_markets": "Target markets",
    "communication_style": "Communication style",
    "words_to_use": "Words to use",
    "words_to_avoid": "Words to avoid",
    "brand_positioning": "Brand positioning",
}
