"""Tests for fields whose values come from the database."""

import pytest
from django.db import models

from dj_typed_models import Auto, BigAuto, Generated, SmallAuto, TypedModel


@pytest.mark.parametrize(
    ("helper", "field_class"),
    [
        (Auto, models.AutoField),
        (BigAuto, models.BigAutoField),
        (SmallAuto, models.SmallAutoField),
    ],
)
def test_auto_helpers_are_primary_keys(helper, field_class):
    class AutoModel(TypedModel, app_label="test_app"):
        number: int = helper()

    assert type(AutoModel._meta.pk) is field_class
    assert AutoModel._meta.pk.name == "number"


def test_generated_helper():
    class GeneratedModel(TypedModel, app_label="test_app"):
        side: int
        area: int = Generated(
            expression=models.F("side") * models.F("side"),
            output_field=models.IntegerField(),
            db_persist=True,
        )

    field = GeneratedModel._meta.get_field("area")

    assert type(field) is models.GeneratedField
    assert field.db_persist
