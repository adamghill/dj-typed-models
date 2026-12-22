"""Tests for mutable default values."""

import pytest
from django.db.migrations.writer import MigrationWriter

from dj_typed_models import TypedModel
from dj_typed_models.fields import JSON


def test_empty_mutable_default_is_not_shared():
    class EmptyDefault(TypedModel, app_label="test_app"):
        metadata: dict = {}

    EmptyDefault().metadata["key"] = "value"

    assert EmptyDefault().metadata == {}


def test_nested_mutable_default_is_not_shared():
    class NestedDefault(TypedModel, app_label="test_app"):
        metadata: dict = JSON(default={"tags": []})

    NestedDefault().metadata["tags"].append("value")

    assert NestedDefault().metadata == {"tags": []}


@pytest.mark.parametrize("default", [{}, {"key": "value"}])
def test_mutable_default_can_be_used_in_migrations(default):
    class MigratedDefault(TypedModel, app_label="test_app"):
        metadata: dict = JSON(default=default)

    source, imports = MigrationWriter.serialize(MigratedDefault._meta.get_field("metadata"))
    names = {}
    exec("\n".join([*imports, f"field = {source}"]), names)

    assert names["field"].get_default() == default
