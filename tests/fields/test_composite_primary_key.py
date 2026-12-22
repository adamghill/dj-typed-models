"""Tests for composite primary keys."""

import pytest
from django.db import connection

from dj_typed_models import CompositePrimaryKey, TypedModel, TypedModelError
from tests.shop.models import Tag


class Alias(TypedModel, app_label="test_app"):
    pk: tuple[int, int] = CompositePrimaryKey("tag_id", "number")
    tag: Tag
    number: int


def test_object_is_loaded_by_its_key(transactional_db):
    with connection.schema_editor() as editor:
        editor.create_model(Alias)

    try:
        tag = Tag.objects.create(name="winter")
        Alias.objects.create(tag=tag, number=2)

        assert Alias.objects.get(pk=(tag.pk, 2)).pk == (tag.pk, 2)
    finally:
        with connection.schema_editor() as editor:
            editor.delete_model(Alias)


def test_no_other_primary_key_is_added():
    assert [field.name for field in Alias._meta.fields] == ["pk", "tag", "number"]


def test_error_without_annotation_suggests_a_tuple():
    with pytest.raises(TypedModelError, match="pk: tuple = "):

        class UnannotatedModel(TypedModel, app_label="test_app"):
            pk = CompositePrimaryKey("a", "b")
            a: int
            b: int
