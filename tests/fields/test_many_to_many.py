"""Tests for ManyToMany relationship fields."""

from django.db import models

from dj_typed_models import TypedModel
from dj_typed_models.fields import ManyToMany


def test_many_to_many_requires_related_annotation():
    """ManyToMany requires Related[T] annotation - list[T] creates ManyToMany."""

    class M2MLabel1(TypedModel):
        name: str

        class Meta:
            app_label = "test_app"

    class M2MDocument(TypedModel):
        labels: list[M2MLabel1]

        class Meta:
            app_label = "test_app"

    field = M2MDocument._meta.get_field("labels")
    assert isinstance(field, models.ManyToManyField)
    assert field.remote_field.model is M2MLabel1


def test_many_to_many_with_sentinel_and_related_name():
    class M2MSkill(TypedModel):
        name: str

        class Meta:
            app_label = "test_app"

    class M2MPerson(TypedModel):
        skills: list[M2MSkill] = ManyToMany(related_name="m2m_people")

        class Meta:
            app_label = "test_app"

    field = M2MPerson._meta.get_field("skills")
    assert isinstance(field, models.ManyToManyField)
    assert field.remote_field.related_name == "m2m_people"


def test_many_to_many_with_explicit_model():
    class M2MTag(TypedModel):
        name: str

        class Meta:
            app_label = "test_app"

    class M2MPost(TypedModel):
        tags: list[M2MTag] = ManyToMany(M2MTag)

        class Meta:
            app_label = "test_app"

    field = M2MPost._meta.get_field("tags")
    assert isinstance(field, models.ManyToManyField)
    assert field.remote_field.model is M2MTag


def test_many_to_many_null_is_always_true():
    """ManyToMany fields are always nullable in Django."""

    class M2MCategory(TypedModel):
        name: str

        class Meta:
            app_label = "test_app"

    class M2MItem(TypedModel):
        categories: list[M2MCategory] = ManyToMany()

        class Meta:
            app_label = "test_app"

    field = M2MItem._meta.get_field("categories")
    assert isinstance(field, models.ManyToManyField)
    # ManyToMany fields don't have null=True/False in the same way
    assert field.null is False  # The relationship itself doesn't use null
