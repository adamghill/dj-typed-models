"""Verify TypedModel works correctly as a mixin with other classes in the MRO."""

from django.db import models

from dj_typed_models import TypedModel


class TimestampMixin(models.Model):
    """Plain Django abstract mixin (uses Django's ModelBase, not TypedModelBase)."""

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

    class Article(TypedModel, TimestampMixin):
        title: str

        class Meta:
            app_label = "test_app"

    field_names = {f.name for f in Article._meta.get_fields()}
    assert {"title", "created_at", "updated_at"} <= field_names


def test_typed_model_inheriting_typed_abstract():
    """A TypedModel subclassing another TypedModel-based abstract."""

    class Post(TypedAuditMixin):
        body: str

        class Meta:
            app_label = "test_app"

    fields = {f.name: f for f in Post._meta.get_fields()}
    assert "body" in fields
    assert "created_by" in fields
    assert fields["created_by"].default == "system"


def test_mixin_with_plain_python_class():
    """TypedModel + plain Python mixin (no metaclass) — methods + fields preserved."""

    class Note(PlainPyMixin, TypedModel):
        text: str

        class Meta:
            app_label = "test_app"

    field_names = {f.name for f in Note._meta.get_fields()}
    assert "text" in field_names
    assert Note().display() == "<Note>"


def test_mro_contains_all_bases():
    """MRO should include TypedModel and any mixin bases."""

    class Article(TypedModel, TimestampMixin):
        title: str

        class Meta:
            app_label = "test_app"

    assert TypedModel in Article.__mro__
    assert TimestampMixin in Article.__mro__
    assert models.Model in Article.__mro__


def test_multiple_typed_mixins():
    """Combining multiple TypedModel-based abstract mixins."""

    class SoftDeleteMixin(TypedModel):
        is_deleted: bool = False

        class Meta:
            abstract = True
            app_label = "test_app"

    class Comment(TypedAuditMixin, SoftDeleteMixin):
        message: str

        class Meta:
            app_label = "test_app"

    fields = {f.name: f for f in Comment._meta.get_fields()}
    assert {"message", "created_by", "is_deleted"} <= set(fields)
    assert fields["is_deleted"].default is False
    assert fields["created_by"].default == "system"
