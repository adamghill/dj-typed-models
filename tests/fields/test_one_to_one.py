"""Tests for OneToOne relationship fields."""

from django.db import models

from dj_typed_models import TypedModel
from dj_typed_models.fields import OneToOne


def test_one_to_one_requires_sentinel_for_proper_type():
    """OneToOne requires the sentinel to create OneToOneField - plain annotation creates ForeignKey."""

    class O2OProfile1(TypedModel):
        bio: str

        class Meta:
            app_label = "test_app"

    class O2OUser1(TypedModel):
        profile: O2OProfile1  # Plain annotation creates ForeignKey, not OneToOneField

        class Meta:
            app_label = "test_app"

    field = O2OUser1._meta.get_field("profile")
    # Without the OneToOne sentinel, it creates a ForeignKey
    assert isinstance(field, models.ForeignKey)
    assert field.remote_field.model is O2OProfile1


def test_one_to_one_with_sentinel_and_on_delete():
    class O2OProfile2(TypedModel):
        bio: str

        class Meta:
            app_label = "test_app"

    class O2OUser2(TypedModel):
        profile: O2OProfile2 = OneToOne(on_delete=models.CASCADE)

        class Meta:
            app_label = "test_app"

    field = O2OUser2._meta.get_field("profile")
    assert isinstance(field, models.OneToOneField)
    assert field.remote_field.on_delete is models.CASCADE


def test_one_to_one_with_sentinel():
    class O2OProfile2(TypedModel):
        bio: str

        class Meta:
            app_label = "test_app"

    class O2OUser2(TypedModel):
        profile: O2OProfile2 = OneToOne()

        class Meta:
            app_label = "test_app"

    field = O2OUser2._meta.get_field("profile")
    assert isinstance(field, models.OneToOneField)
    assert field.remote_field.on_delete is models.CASCADE


def test_one_to_one_with_nullable():
    class O2OAddress(TypedModel):
        street: str

        class Meta:
            app_label = "test_app"

    class O2OPerson(TypedModel):
        address: O2OAddress | None = OneToOne(on_delete=models.SET_NULL)

        class Meta:
            app_label = "test_app"

    field = O2OPerson._meta.get_field("address")
    assert isinstance(field, models.OneToOneField)
    assert field.null is True


def test_one_to_one_with_explicit_model():
    class O2OProfile3(TypedModel):
        bio: str

        class Meta:
            app_label = "test_app"

    class O2OUser3(TypedModel):
        profile: O2OProfile3 = OneToOne(O2OProfile3, on_delete=models.CASCADE)

        class Meta:
            app_label = "test_app"

    field = O2OUser3._meta.get_field("profile")
    assert isinstance(field, models.OneToOneField)
    assert field.remote_field.model is O2OProfile3
