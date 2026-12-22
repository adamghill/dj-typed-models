"""Tests for ClassVar annotations."""

import sys
from typing import TYPE_CHECKING, ClassVar

import pytest

from dj_typed_models import TypedModel

if TYPE_CHECKING:
    from django.db.models.fields.related_descriptors import RelatedManager


def test_class_var_is_not_a_field():
    class ClassVarModel(TypedModel, app_label="test_app"):
        LIMIT: ClassVar[int] = 3
        name: str

    assert ClassVarModel.LIMIT == 3
    assert [field.name for field in ClassVarModel._meta.fields] == ["id", "name"]


def test_quoted_class_var_with_undefined_names_is_ignored():
    """Reverse relationships can be typed with names that only exist for type checkers."""

    class QuotedReverseModel(TypedModel, app_label="test_app"):
        name: str
        books: "ClassVar[RelatedManager[LaterBook]]"  # noqa: F821

    assert [field.name for field in QuotedReverseModel._meta.fields] == ["id", "name"]


@pytest.mark.skipif(sys.version_info < (3, 14), reason="Requires deferred annotations")
def test_unquoted_class_var_with_undefined_names_is_ignored():
    class UnquotedReverseModel(TypedModel, app_label="test_app"):
        name: str
        books: ClassVar[RelatedManager[LaterBook]]  # noqa: F821

    assert [field.name for field in UnquotedReverseModel._meta.fields] == ["id", "name"]
