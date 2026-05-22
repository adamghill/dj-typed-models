"""Tests for TypedModel as a mixin with other classes."""

from django.db import models

from dj_typed_models import TypedModel


class TimestampMixin(models.Model):
    """Plain Django abstract mixin."""

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
        app_label = "test_app"


class TypedAuditMixin(TypedModel):
    """TypedModel-based abstract mixin."""

    created_by: str = "system"

    class Meta:
        abstract = True
        app_label = "test_app"


class PlainPyMixin:
    """Pure-Python mixin with no metaclass."""

    def display(self) -> str:
        return f"<{self.__class__.__name__}>"


def test_mixin_with_django_abstract_model():
    """TypedModel + plain Django abstract Model — fields from both should appear."""

    class MixinArticle(TypedModel, TimestampMixin):
        title: str

        class Meta:
            app_label = "test_app"

    field_names = {f.name for f in MixinArticle._meta.get_fields()}
    assert {"title", "created_at", "updated_at"} <= field_names


def test_typed_model_inheriting_typed_abstract():
    """A TypedModel subclassing another TypedModel-based abstract."""

    class InheritPost(TypedAuditMixin):
        body: str

        class Meta:
            app_label = "test_app"

    fields = {f.name: f for f in InheritPost._meta.get_fields()}
    assert "body" in fields
    assert "created_by" in fields
    assert fields["created_by"].default == "system"


def test_mixin_with_plain_python_class():
    """TypedModel + plain Python mixin — methods + fields preserved."""

    class PyNote(PlainPyMixin, TypedModel):
        text: str

        class Meta:
            app_label = "test_app"

    field_names = {f.name for f in PyNote._meta.get_fields()}
    assert "text" in field_names
    assert PyNote().display() == "<PyNote>"


def test_mro_contains_all_bases():
    """MRO should include TypedModel and any mixin bases."""

    class MROArticle(TypedModel, TimestampMixin):
        title: str

        class Meta:
            app_label = "test_app"

    assert TypedModel in MROArticle.__mro__
    assert TimestampMixin in MROArticle.__mro__
    assert models.Model in MROArticle.__mro__


def test_multiple_typed_mixins():
    """Combining multiple TypedModel-based abstract mixins."""

    class SoftDeleteMixin(TypedModel):
        is_deleted: bool = False

        class Meta:
            abstract = True
            app_label = "test_app"

    class MultiComment(TypedAuditMixin, SoftDeleteMixin):
        message: str

        class Meta:
            app_label = "test_app"

    fields = {f.name: f for f in MultiComment._meta.get_fields()}
    assert {"message", "created_by", "is_deleted"} <= set(fields)
    assert fields["is_deleted"].default is False
    assert fields["created_by"].default == "system"
