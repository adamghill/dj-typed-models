"""Tests that an empty default sets blank=True, so that the field can be left empty in forms."""

import datetime

import pytest
from django.db import models
from django.forms import modelform_factory

from dj_typed_models import (
    JSON,
    Binary,
    Boolean,
    Char,
    Date,
    ForeignKey,
    Integer,
    OneToOne,
    Text,
    TypedModel,
)


class EmptyDefaultTarget(TypedModel, app_label="test_app"):
    name: str


def get_field(annotation, *value):
    """Create a model with one field, and return it."""

    attrs = {"__module__": __name__, "__annotations__": {"field": annotation}}

    if value:
        attrs["field"] = value[0]

    class Meta:
        app_label = "test_app"
        # Django warns about a second model with the same name
        abstract = True

    return type(TypedModel)("EmptyDefault", (TypedModel,), {**attrs, "Meta": Meta})._meta.get_field(
        "field"
    )


@pytest.mark.parametrize(
    "annotation, value, null, blank",
    [
        (str, (), False, False),
        (str, ("",), False, True),
        (int | None, (), True, False),
        (int | None, (None,), True, True),
    ],
)
def test_annotation_sets_null_and_default_sets_blank(annotation, value, null, blank):
    field = get_field(annotation, *value)

    assert (field.null, field.blank) == (null, blank)


@pytest.mark.parametrize(
    "annotation",
    [str, int, bool, datetime.date, dict, EmptyDefaultTarget],
)
def test_none_sets_blank_for_every_type(annotation):
    assert get_field(annotation | None, None).blank is True
    assert get_field(annotation | None).blank is False


def test_none_is_not_added_to_migrations():
    *_, kwargs = get_field(int | None, None).deconstruct()

    assert kwargs == {"null": True, "blank": True}


@pytest.mark.parametrize("value", [{}, dict])
def test_empty_dict_sets_blank(value):
    assert get_field(dict, JSON(default=value)).blank is True


@pytest.mark.parametrize("value", [[], list])
def test_empty_list_sets_blank(value):
    assert get_field(list, JSON(default=value)).blank is True


def test_empty_bytes_set_blank():
    assert get_field(bytes, Binary(default=b"")).blank is True


@pytest.mark.parametrize(
    "annotation, value",
    [(int, 0), (float, 0.0), (bool, False), (str, "text"), (dict, {"key": "value"})],
)
def test_other_defaults_do_not_set_blank(annotation, value):
    assert get_field(annotation, value).blank is False


def test_nullable_helper_without_a_default_does_not_set_blank():
    assert get_field(int | None, Integer()).blank is False


@pytest.mark.parametrize(
    "annotation, helper",
    [
        (int | None, Integer),
        (bool | None, Boolean),
        (datetime.date | None, Date),
        (EmptyDefaultTarget | None, ForeignKey),
        (EmptyDefaultTarget | None, OneToOne),
    ],
)
def test_explicit_blank_wins_over_none(annotation, helper):
    assert get_field(annotation, helper(default=None)).blank is True
    assert get_field(annotation, helper(default=None, blank=False)).blank is False


def test_explicit_blank_wins_over_an_empty_dict():
    assert get_field(dict, JSON(default=dict, blank=False)).blank is False


def test_form_accepts_empty_values():
    class EmptyDefaultForm(TypedModel, app_label="test_app"):
        year: int | None = None
        settings: dict = {}

    form = modelform_factory(EmptyDefaultForm, fields="__all__")({"year": "", "settings": "{}"})

    assert form.is_valid(), form.errors
    assert form.cleaned_data == {"year": None, "settings": {}}


def test_form_requires_a_nullable_field_without_a_default():
    class NoDefaultForm(TypedModel, app_label="test_app"):
        year: int | None

    form = modelform_factory(NoDefaultForm, fields="__all__")({"year": ""})

    assert list(form.errors) == ["year"]


def test_same_as_plain_django():
    expected = models.IntegerField(null=True, blank=True).deconstruct()

    assert get_field(int | None, None).deconstruct()[1:] == expected[1:]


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
