"""Tests for ForeignKey relationship fields."""

from django.db import models

from dj_typed_models import TypedModel
from dj_typed_models.fields import ForeignKey


def test_foreign_key_auto_infers_target_from_annotation():
    class FKAuthor(TypedModel):
        name: str

        class Meta:
            app_label = "test_app"

    class FKPost(TypedModel):
        author: FKAuthor

        class Meta:
            app_label = "test_app"

    field = FKPost._meta.get_field("author")
    assert isinstance(field, models.ForeignKey)
    assert field.remote_field.model is FKAuthor


def test_foreign_key_with_sentinel_and_options():
    class FKCategory(TypedModel):
        name: str

        class Meta:
            app_label = "test_app"

    class FKArticle(TypedModel):
        category: FKCategory = ForeignKey(on_delete=models.PROTECT, related_name="fk_articles")

        class Meta:
            app_label = "test_app"

    field = FKArticle._meta.get_field("category")
    assert isinstance(field, models.ForeignKey)
    assert field.remote_field.on_delete is models.PROTECT
    assert field.remote_field.related_name == "fk_articles"


def test_nullable_foreign_key_sets_null_true():
    class FKTag(TypedModel):
        name: str

        class Meta:
            app_label = "test_app"

    class FKItem(TypedModel):
        tag: FKTag | None = ForeignKey(on_delete=models.SET_NULL)

        class Meta:
            app_label = "test_app"

    field = FKItem._meta.get_field("tag")
    assert isinstance(field, models.ForeignKey)
    assert field.null is True


def test_foreign_key_with_explicit_model():
    class ExplicitAuthor(TypedModel):
        name: str

        class Meta:
            app_label = "test_app"

    class ExplicitBook(TypedModel):
        author: ExplicitAuthor = ForeignKey(ExplicitAuthor, on_delete=models.CASCADE)

        class Meta:
            app_label = "test_app"

    field = ExplicitBook._meta.get_field("author")
    assert isinstance(field, models.ForeignKey)
    assert field.remote_field.model is ExplicitAuthor


class StringRefAuthor(TypedModel):
    name: str

    class Meta:
        app_label = "test_app"


def test_foreign_key_with_string_reference():
    class StringRefBook(TypedModel):
        author: "StringRefAuthor" = ForeignKey("StringRefAuthor", on_delete=models.CASCADE)

        class Meta:
            app_label = "test_app"

    field = StringRefBook._meta.get_field("author")
    assert isinstance(field, models.ForeignKey)
    # String references are resolved at runtime
    assert field.remote_field.model == StringRefAuthor


def test_foreign_key_with_string_reference_no_explicit_model():
    class StringRefBook(TypedModel):
        author: "StringRefAuthor" = ForeignKey(on_delete=models.CASCADE)

        class Meta:
            app_label = "test_app"

    field = StringRefBook._meta.get_field("author")
    assert isinstance(field, models.ForeignKey)
    # String references are resolved at runtime
    assert field.remote_field.model == StringRefAuthor
