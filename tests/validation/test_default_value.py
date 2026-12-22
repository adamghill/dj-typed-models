"""Tests for default value compatibility validation."""

import decimal

import pytest
from django.utils.translation import gettext_lazy

from dj_typed_models import TypedModel
from dj_typed_models.errors import TypedModelError
from dj_typed_models.fields import Char, Decimal, Float, Integer


def test_default_value_mismatch_raises_error():
    """Default value not matching annotation raises error."""
    with pytest.raises(TypedModelError) as exc_info:

        class BadDefaultModel(TypedModel):
            name: str = Char(max_length=50, default=123)

            class Meta:
                app_label = "test_app"

    error = exc_info.value
    assert error.model_name == "BadDefaultModel"
    assert error.field_name == "name"
    assert "default value 123 is not compatible with annotation" in str(error)
    assert "Expected type: str" in str(error)


def test_matching_default_value_works():
    """Matching default values work fine."""

    class GoodDefaultModel(TypedModel):
        name: str = Char(max_length=50, default="test")
        age: int = Integer(default=25)
        count: int | None = Integer(null=True, default=None)

        class Meta:
            app_label = "test_app"

    fields = {f.name: f for f in GoodDefaultModel._meta.fields}
    assert fields["name"].default == "test"
    assert fields["age"].default == 25
    assert fields["count"].default is None


def test_callable_default_is_skipped():
    """Callable defaults are not validated."""

    def get_default_name() -> str:
        return "dynamic"

    class CallableDefaultModel(TypedModel):
        name: str = Char(max_length=50, default=get_default_name)

        class Meta:
            app_label = "test_app"

    # Should not raise any errors
    field = CallableDefaultModel._meta.get_field("name")
    assert field.default == get_default_name


def test_plain_default_mismatch_raises_error():
    """A plain default is validated in the same way as a helper default."""
    with pytest.raises(TypedModelError, match="Expected type: int"):

        class BadPlainDefaultModel(TypedModel, app_label="test_app"):
            age: int = "abc"


def test_int_default_for_float_and_decimal_works():
    """An int is a valid default for float and Decimal fields."""

    class IntDefaultModel(TypedModel, app_label="test_app"):
        rating: float = Float(default=0)
        plain_rating: float = 0
        price: decimal.Decimal = Decimal(default=0)

    assert IntDefaultModel().rating == 0
    assert IntDefaultModel().plain_rating == 0
    assert IntDefaultModel().price == 0


def test_lazy_translation_default_works():
    """A lazy translation is a valid default for a str field."""

    class LazyDefaultModel(TypedModel, app_label="test_app"):
        name: str = gettext_lazy("Untitled")

    assert LazyDefaultModel._meta.get_field("name").has_default()
