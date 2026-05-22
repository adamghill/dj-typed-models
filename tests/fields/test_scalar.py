"""Tests for scalar field types: Char, Integer, Boolean, Float, Decimal, UUID."""

import uuid
from decimal import Decimal

from django.db import models

from dj_typed_models import TypedModel
from dj_typed_models.fields import UUID, Boolean, Char, Integer
from dj_typed_models.fields import Decimal as DecimalField


def test_char_field_creates_charfield_with_max_length():
    class CharMaxLengthModel(TypedModel):
        name: str = Char(max_length=150)

        class Meta:
            app_label = "test_app"

    field = CharMaxLengthModel._meta.get_field("name")
    assert isinstance(field, models.CharField)
    assert field.max_length == 150


def test_char_field_with_default():
    class CharDefaultModel(TypedModel):
        name: str = Char(max_length=100, default="test")

        class Meta:
            app_label = "test_app"

    field = CharDefaultModel._meta.get_field("name")
    assert field.default == "test"


def test_integer_field_creates_integerfield():
    class IntegerModel(TypedModel):
        age: int = Integer()

        class Meta:
            app_label = "test_app"

    field = IntegerModel._meta.get_field("age")
    assert isinstance(field, models.IntegerField)


def test_integer_field_with_default():
    class IntegerDefaultModel(TypedModel):
        age: int = Integer(default=18)

        class Meta:
            app_label = "test_app"

    field = IntegerDefaultModel._meta.get_field("age")
    assert isinstance(field, models.IntegerField)
    assert field.default == 18


def test_boolean_field_creates_booleanfield():
    class BooleanModel(TypedModel):
        is_active: bool = Boolean()

        class Meta:
            app_label = "test_app"

    field = BooleanModel._meta.get_field("is_active")
    assert isinstance(field, models.BooleanField)


def test_boolean_field_with_default_true():
    class BooleanTrueModel(TypedModel):
        is_active: bool = Boolean(default=True)

        class Meta:
            app_label = "test_app"

    field = BooleanTrueModel._meta.get_field("is_active")
    assert field.default is True


def test_boolean_field_with_default_false():
    class BooleanFalseModel(TypedModel):
        is_active: bool = Boolean(default=False)

        class Meta:
            app_label = "test_app"

    field = BooleanFalseModel._meta.get_field("is_active")
    assert field.default is False


def test_float_field_creates_floatfield():
    from dj_typed_models.fields import Float

    class FloatModel(TypedModel):
        rating: float = Float()

        class Meta:
            app_label = "test_app"

    field = FloatModel._meta.get_field("rating")
    assert isinstance(field, models.FloatField)


def test_float_field_with_default():
    from dj_typed_models.fields import Float

    class FloatDefaultModel(TypedModel):
        rating: float = Float(default=4.5)

        class Meta:
            app_label = "test_app"

    field = FloatDefaultModel._meta.get_field("rating")
    assert field.default == 4.5


def test_decimal_field_creates_decimalfield():
    class DecimalModel(TypedModel):
        price: Decimal = DecimalField(max_digits=10, decimal_places=2)

        class Meta:
            app_label = "test_app"

    field = DecimalModel._meta.get_field("price")
    assert isinstance(field, models.DecimalField)
    assert field.max_digits == 10
    assert field.decimal_places == 2


def test_decimal_field_with_default():
    class DecimalDefaultModel(TypedModel):
        price: Decimal = DecimalField(max_digits=10, decimal_places=2, default=Decimal("9.99"))

        class Meta:
            app_label = "test_app"

    field = DecimalDefaultModel._meta.get_field("price")
    assert field.default == Decimal("9.99")


def test_uuid_field_creates_uuidfield():
    class UUIDModel(TypedModel):
        uid: uuid.UUID = UUID()

        class Meta:
            app_label = "test_app"

    field = UUIDModel._meta.get_field("uid")
    assert isinstance(field, models.UUIDField)


def test_uuid_field_as_primary_key():
    class UUIDPKModel(TypedModel):
        uid: uuid.UUID = UUID(primary_key=True, default=uuid.uuid4)

        class Meta:
            app_label = "test_app"

    field = UUIDPKModel._meta.get_field("uid")
    assert field.primary_key is True
    assert field.default == uuid.uuid4


def test_uuid_field_with_callable_default():
    class UUIDCallableModel(TypedModel):
        uid: uuid.UUID = UUID(default=uuid.uuid4)

        class Meta:
            app_label = "test_app"

    field = UUIDCallableModel._meta.get_field("uid")
    assert field.default == uuid.uuid4
