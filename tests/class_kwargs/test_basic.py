"""Tests for basic class kwargs Meta options."""

from django.db import models
from django.db.models import Index, UniqueConstraint

from dj_typed_models import TypedModel


def test_single_meta_option_as_kwarg():
    """Single Meta option as class kwarg produces correct _meta attribute."""

    class SingleKwargPerson(TypedModel, db_table="people"):
        name: str
        email: str

        class Meta:
            app_label = "test_app"

    assert SingleKwargPerson._meta.app_label == "test_app"
    assert SingleKwargPerson._meta.db_table == "people"


def test_multiple_meta_options_as_kwargs():
    """Multiple Meta options as class kwargs all work."""

    class MultipleKwargArticle(
        TypedModel,
        db_table="articles",
        ordering=["-published_date"],
        verbose_name="Article",
        verbose_name_plural="Articles",
    ):
        title: str
        content: str
        published_date: models.DateTimeField

        class Meta:
            app_label = "test_app"

    assert MultipleKwargArticle._meta.app_label == "test_app"
    assert MultipleKwargArticle._meta.db_table == "articles"
    assert MultipleKwargArticle._meta.ordering == ["-published_date"]
    assert MultipleKwargArticle._meta.verbose_name == "Article"
    assert MultipleKwargArticle._meta.verbose_name_plural == "Articles"


def test_complex_meta_options():
    """Complex Meta options like indexes and constraints."""

    class ComplexMetaProduct(
        TypedModel,
        db_table="products",
        ordering=["name"],
        indexes=[Index(fields=["sku"], name="product_sku_idx")],
        constraints=[UniqueConstraint(fields=["sku"], name="unique_sku")],
    ):
        name: str
        sku: str
        price: models.DecimalField

        class Meta:
            app_label = "test_app"

    assert ComplexMetaProduct._meta.app_label == "test_app"
    assert ComplexMetaProduct._meta.db_table == "products"
    assert ComplexMetaProduct._meta.ordering == ["name"]
    assert len(ComplexMetaProduct._meta.indexes) == 1
    assert ComplexMetaProduct._meta.indexes[0].name == "product_sku_idx"
    assert len(ComplexMetaProduct._meta.constraints) == 1
    assert ComplexMetaProduct._meta.constraints[0].name == "unique_sku"


def test_empty_kwargs():
    """Empty kwargs work fine."""

    class EmptyKwargModel(TypedModel):
        name: str

        class Meta:
            app_label = "test_app"

    assert EmptyKwargModel._meta.app_label == "test_app"
    # Django auto-generates db_table when not provided
    assert EmptyKwargModel._meta.db_table is not None
    assert "emptykwargmodel" in EmptyKwargModel._meta.db_table


def test_none_values():
    """None values are handled correctly."""

    class NoneValueModel(TypedModel, ordering=None, verbose_name=None):
        name: str

        class Meta:
            app_label = "test_app"

    assert NoneValueModel._meta.ordering is None
    assert NoneValueModel._meta.verbose_name is None
