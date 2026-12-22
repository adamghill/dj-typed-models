"""Tests for Django's generic foreign keys."""

from typing import Any

import pytest
from django.contrib.contenttypes import fields
from django.contrib.contenttypes.models import ContentType
from django.db import connection, models

from dj_typed_models import GenericForeignKey, TypedModel, TypedModelError
from tests.shop.models import Category, Tag


class Note(TypedModel, app_label="test_app"):
    content_type: ContentType
    object_id: int
    target: Category | Tag | None = GenericForeignKey()


def test_target_is_loaded(transactional_db):
    with connection.schema_editor() as editor:
        editor.create_model(Note)

    try:
        category = Category.objects.create(name="Shoes")
        Note.objects.create(target=category)
        assert Note.objects.get().target == category

        category.delete()
        assert Note.objects.get().target is None
    finally:
        with connection.schema_editor() as editor:
            editor.delete_model(Note)


def test_target_is_not_a_column():
    assert [field.name for field in Note._meta.fields] == ["id", "content_type", "object_id"]


@pytest.mark.parametrize(
    "annotation", [Any, models.Model | None, Category, "Category | LaterModel | None"]
)
def test_other_annotations(annotation):
    class GenericModel(TypedModel, app_label="test_app"):
        kind: ContentType
        key: int
        target: annotation = GenericForeignKey("kind", "key")

    field = GenericModel._meta.private_fields[0]

    assert (field.ct_field, field.fk_field) == ("kind", "key")


def test_django_field_can_be_assigned():
    class DjangoGenericModel(TypedModel, app_label="test_app"):
        object_id: int
        target: Any = fields.GenericForeignKey()

    assert [field.name for field in DjangoGenericModel._meta.private_fields] == ["target"]


def test_error_without_annotation_suggests_a_model():
    with pytest.raises(TypedModelError, match=r"target: Model \| None = "):

        class UnannotatedModel(TypedModel, app_label="test_app"):
            object_id: int
            target = GenericForeignKey()
