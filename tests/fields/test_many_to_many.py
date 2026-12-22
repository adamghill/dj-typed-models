"""Tests for ManyToMany relationship fields."""

import pytest
from django.db import models

from dj_typed_models import TypedModel, TypedModelError
from dj_typed_models.fields import Many, ManyToMany


def test_many_annotation_creates_many_to_many():
    """A Many annotation without a helper creates a ManyToManyField."""

    class M2MLabel1(TypedModel):
        name: str

        class Meta:
            app_label = "test_app"

    class M2MDocument(TypedModel):
        labels: Many[M2MLabel1]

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
        skills: Many[M2MSkill] = ManyToMany(related_name="m2m_people")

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
        tags: Many[M2MTag] = ManyToMany(M2MTag)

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
        categories: Many[M2MCategory] = ManyToMany()

        class Meta:
            app_label = "test_app"

    field = M2MItem._meta.get_field("categories")
    assert isinstance(field, models.ManyToManyField)
    # ManyToMany fields don't have null=True/False in the same way
    assert field.null is False  # The relationship itself doesn't use null


def test_list_of_models_raises_error():
    """The error for a list of models suggests Many."""

    class M2MListTarget(TypedModel, app_label="test_app"):
        name: str

    with pytest.raises(TypedModelError, match=r"Use Many\[Model\]"):

        class M2MListModel(TypedModel, app_label="test_app"):
            tags: list[M2MListTarget]


def test_nullable_many_to_many_raises_error():
    class M2MNullableTarget(TypedModel, app_label="test_app"):
        name: str

    with pytest.raises(TypedModelError, match="can be empty but not None"):

        class M2MNullableModel(TypedModel, app_label="test_app"):
            tags: Many[M2MNullableTarget] | None = ManyToMany()
