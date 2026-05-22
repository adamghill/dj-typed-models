"""Tests for default value compatibility validation."""

import pytest
from django.db import models

from dj_typed_models import TypedModel
from dj_typed_models.errors import TypedModelError
from dj_typed_models.fields import Char, Integer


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
