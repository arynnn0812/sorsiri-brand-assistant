"""Unit tests for Brand Brief validation and partial updates."""

import pytest

from app.models.brand_brief import BrandBrief
from app.services import brand_service
from app.services.brand_service import BriefUpdateError, apply_update, merge_list

FULL = BrandBrief(
    brand_name="Acme",
    brand_voice="Bold",
    target_audience="Founders",
    target_markets=["India"],
    words_to_avoid=["synergy"],
)


def test_partial_update_changes_only_requested_field():
    updated, changed = apply_update(FULL, {"brand_voice": "Minimal and premium"})
    assert changed == ["brand_voice"]
    assert updated.brand_voice == "Minimal and premium"
    for field in ("brand_name", "target_audience", "target_markets", "words_to_avoid"):
        assert getattr(updated, field) == getattr(FULL, field)


def test_none_values_are_ignored_not_cleared():
    updated, changed = apply_update(FULL, {"brand_voice": "Calm", "communication_style": None})
    assert changed == ["brand_voice"]
    assert updated.communication_style == ""


def test_unchanged_value_reports_no_change():
    _, changed = apply_update(FULL, {"brand_voice": "Bold"})
    assert changed == []


def test_unknown_field_is_rejected():
    with pytest.raises(BriefUpdateError, match="Unknown brief field"):
        apply_update(FULL, {"favourite_colour": "blue"})


def test_empty_update_is_rejected():
    with pytest.raises(BriefUpdateError, match="No values"):
        apply_update(FULL, {"brand_voice": None})


def test_invalid_value_is_rejected_and_original_untouched():
    before = FULL.model_dump()
    with pytest.raises(BriefUpdateError, match="brand_voice"):
        apply_update(FULL, {"brand_voice": "x" * 301})
    with pytest.raises(BriefUpdateError):
        apply_update(FULL, {"target_markets": "India"})  # wrong type
    with pytest.raises(BriefUpdateError):
        apply_update(FULL, {"target_markets": [f"M{i}" for i in range(21)]})  # too many
    assert FULL.model_dump() == before


def test_lists_are_trimmed_and_deduplicated():
    brief = BrandBrief(target_markets=[" India ", "india", "UK"])
    assert brief.target_markets == ["India", "UK"]


def test_brief_rejects_unknown_keys_from_client():
    with pytest.raises(ValueError):
        BrandBrief.model_validate({"brand_name": "A", "hacked": True})


@pytest.mark.parametrize(
    ("mode", "items", "expected"),
    [
        ("replace", ["UK"], ["UK"]),
        ("add", ["UK"], ["India", "UK"]),
        ("remove", ["india"], []),
    ],
)
def test_merge_list_modes(mode, items, expected):
    assert merge_list(["India"], items, mode) == expected


def test_describe_brief_marks_missing_fields():
    text = brand_service.describe_brief(FULL)
    assert "Brand voice [brand_voice]: Bold" in text
    assert "Brand positioning [brand_positioning]: (not set)" in text


def test_copy_brief_uses_current_values_and_flags_missing():
    brief = BrandBrief(brand_voice="Minimal and premium", words_to_avoid=["cheap"])
    copy = brand_service.build_copy_brief(brief, "product_introduction", "United Kingdom")
    joined = " ".join(copy.guidance)
    assert "Minimal and premium" in joined
    assert "cheap" in joined
    assert "United Kingdom" in joined
    assert "Target audience" in copy.missing_fields
