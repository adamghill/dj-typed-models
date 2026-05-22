"""Tests for empty string defaults implying blank=True feature."""

from django.db import models

from dj_typed_models import TypedModel
from dj_typed_models.fields import Char, Text


def test_empty_string_default_sets_blank_true():
    """Empty string defaults set blank=True on string fields."""

    class BlankTruePerson(TypedModel):
        name: str = ""
        bio: str | None = ""
        notes: str = Text()

        class Meta:
            app_label = "test_app"

    name_field = BlankTruePerson._meta.get_field("name")
    bio_field = BlankTruePerson._meta.get_field("bio")
    notes_field = BlankTruePerson._meta.get_field("notes")

    assert name_field.blank is True
    assert bio_field.blank is True
    assert notes_field.blank is False  # No empty string default


def test_explicit_blank_false_overrides_empty_string():
    """Explicit blank=False overrides empty string default behavior."""

    class BlankFalseProduct(TypedModel):
        name: str = Char(max_length=100, blank=False, default="")
        description: str = Char(max_length=500, blank=True, default="")

        class Meta:
            app_label = "test_app"

    name_field = BlankFalseProduct._meta.get_field("name")
    description_field = BlankFalseProduct._meta.get_field("description")

    assert name_field.blank is False
    assert description_field.blank is True


def test_non_empty_default_does_not_set_blank():
    """Non-empty defaults don't affect blank setting."""

    class NonEmptyDefaultSettings(TypedModel):
        site_name: str = "My Site"
        default_status: str = Char(max_length=20, default="active")

        class Meta:
            app_label = "test_app"

    site_name_field = NonEmptyDefaultSettings._meta.get_field("site_name")
    default_status_field = NonEmptyDefaultSettings._meta.get_field("default_status")

    assert site_name_field.blank is False
    assert default_status_field.blank is False


def test_empty_string_only_applies_to_string_fields():
    """Empty string logic only applies to string field types."""

    class EmptyStringMixedModel(TypedModel):
        name: str = ""  # String field - should get blank=True
        count: int = 0
        price: float = 0.0
        active: bool = True

        class Meta:
            app_label = "test_app"

    name_field = EmptyStringMixedModel._meta.get_field("name")
    count_field = EmptyStringMixedModel._meta.get_field("count")
    price_field = EmptyStringMixedModel._meta.get_field("price")
    active_field = EmptyStringMixedModel._meta.get_field("active")

    assert name_field.blank is True
    assert not hasattr(count_field, "blank") or count_field.blank is False
    assert not hasattr(price_field, "blank") or price_field.blank is False
    assert not hasattr(active_field, "blank") or active_field.blank is False


def test_empty_string_with_field_helper():
    """Empty string defaults work with field helpers."""

    class EmptyStringHelperModel(TypedModel):
        name: str = Char(max_length=100, default="")
        description: str = Text(default="")

        class Meta:
            app_label = "test_app"

    name_field = EmptyStringHelperModel._meta.get_field("name")
    description_field = EmptyStringHelperModel._meta.get_field("description")

    assert name_field.blank is True
    assert description_field.blank is True
    assert name_field.default == ""
    assert description_field.default == ""
