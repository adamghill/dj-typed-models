"""Tests for interaction between class kwargs and inner Meta class."""

from django.db import models

from dj_typed_models import TypedModel


def test_inner_meta_wins_over_kwargs():
    """Inner Meta attributes win over class kwargs for the same option."""

    class MetaPerson(TypedModel, db_table="people_kwargs", ordering=["name"]):
        name: str
        email: str

        class Meta:
            app_label = "test_app"
            db_table = "people_meta"  # This should win

    assert MetaPerson._meta.db_table == "people_meta"  # Meta wins
    assert MetaPerson._meta.ordering == ["name"]  # From kwargs
    assert MetaPerson._meta.app_label == "test_app"


def test_non_conflicting_options_combine():
    """Class kwargs and inner Meta combine when not conflicting."""

    class CombineArticle(TypedModel, db_table="articles", ordering=["-created"]):
        title: str
        content: str

        class Meta:
            app_label = "test_app"
            verbose_name = "Article"  # Only in Meta

    assert CombineArticle._meta.db_table == "articles"  # From kwargs
    assert CombineArticle._meta.ordering == ["-created"]  # From kwargs
    assert CombineArticle._meta.verbose_name == "Article"  # From Meta
    assert CombineArticle._meta.app_label == "test_app"
