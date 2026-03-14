import uuid

from django.db import models

from dj_typed_models.decorators import typed_model
from dj_typed_models.fields import Boolean, Char, DecimalField, Integer, Uuid


def test() -> None:
    @typed_model
    class MyModel:
        name: Char(max_length=150)
        age: Integer(default=18)
        is_active: Boolean(default=True)
        price: DecimalField(max_digits=10, decimal_places=2)
        uuid: Uuid(primary_key=True, default=uuid.uuid4)

        class Meta:
            app_label = "test_app"

    fields = {f.name: f for f in MyModel._meta.fields}  # type: ignore[attr-defined]

    assert isinstance(fields["name"], models.CharField)
    assert fields["name"].max_length == 150

    assert isinstance(fields["age"], models.IntegerField)
    assert fields["age"].default == 18

    assert isinstance(fields["is_active"], models.BooleanField)
    assert fields["is_active"].default is True

    assert isinstance(fields["price"], models.DecimalField)
    assert fields["price"].max_digits == 10
    assert fields["price"].decimal_places == 2

    assert isinstance(fields["uuid"], models.UUIDField)
    assert fields["uuid"].primary_key is True
    assert fields["uuid"].default == uuid.uuid4


def test_overrides() -> None:
    @typed_model
    class OverrideModel:
        bio: Char(max_length=50, null=False, blank=True) | None

        class Meta:
            app_label = "test_app"

    fields = {f.name: f for f in OverrideModel._meta.fields}  # type: ignore[attr-defined]

    assert isinstance(fields["bio"], models.CharField)
    assert fields["bio"].null is False
    assert fields["bio"].blank is True
    assert fields["bio"].max_length == 50
