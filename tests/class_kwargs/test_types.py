"""Tests for type validation of class kwargs."""

from django.db import models

from dj_typed_models import TypedModel


def test_string_options():
    """String-type options work."""

    class StringOptionModel(
        TypedModel,
        db_table="test_table",
        verbose_name="Test Model",
        verbose_name_plural="Test Models",
    ):
        name: str

        class Meta:
            app_label = "test_app"

    assert StringOptionModel._meta.db_table == "test_table"
    assert StringOptionModel._meta.verbose_name == "Test Model"
    assert StringOptionModel._meta.verbose_name_plural == "Test Models"


def test_boolean_options():
    """Boolean-type options work."""

    class BooleanOptionModel(TypedModel, managed=False):
        name: str

        class Meta:
            app_label = "test_app"

    assert BooleanOptionModel._meta.managed is False


def test_list_options():
    """List-type options work."""

    class ListOptionModel(
        TypedModel,
        ordering=["name", "-created"],
        default_permissions=["add", "change", "view", "delete"],
    ):
        name: str
        created: models.DateTimeField

        class Meta:
            app_label = "test_app"

    assert ListOptionModel._meta.ordering == ["name", "-created"]
    assert ListOptionModel._meta.default_permissions == ["add", "change", "view", "delete"]
