"""Tests for references to models that aren't defined yet."""

import sys

import pytest
from django.db import models

from dj_typed_models import Many, TypedModel
from dj_typed_models.errors import TypedModelError


def test_quoted_reference_to_later_model():
    class EarlierBook(TypedModel, app_label="test_app"):
        author: "LaterAuthor"

    class LaterAuthor(TypedModel, app_label="test_app"):
        name: str

    assert EarlierBook._meta.get_field("author").related_model is LaterAuthor


def test_many_to_many_reference_to_later_model():
    class EarlierPost(TypedModel, app_label="test_app"):
        tags: Many["LaterTag"]

    class LaterTag(TypedModel, app_label="test_app"):
        name: str

    assert EarlierPost._meta.get_field("tags").related_model is LaterTag


def test_app_label_reference():
    class LabelledPurchase(TypedModel, app_label="test_app"):
        product: "other_app.LabelledProduct | None"

    class LabelledProduct(TypedModel, app_label="other_app"):
        name: str

    assert LabelledPurchase._meta.get_field("product").related_model is LabelledProduct


def test_nullable_quoted_reference():
    class NullableReference(TypedModel, app_label="test_app"):
        author: "NullableLaterAuthor | None"

    assert NullableReference._meta.get_field("author").null is True


@pytest.mark.skipif(sys.version_info < (3, 14), reason="Requires deferred annotations")
def test_unquoted_self_reference():
    class UnquotedNode(TypedModel, app_label="test_app"):
        name: str
        parent: UnquotedNode | None
        friends: Many[UnquotedNode]

    assert isinstance(UnquotedNode._meta.get_field("name"), models.CharField)
    assert UnquotedNode._meta.get_field("parent").related_model is UnquotedNode
    assert UnquotedNode._meta.get_field("friends").related_model is UnquotedNode


@pytest.mark.skipif(sys.version_info < (3, 14), reason="Requires deferred annotations")
def test_unquoted_undefined_name_raises_error():
    with pytest.raises(TypedModelError, match="'strr' is not defined") as exc_info:

        class UnquotedTypo(TypedModel, app_label="test_app"):
            age: int
            name: strr | None

    assert exc_info.value.model_name == "UnquotedTypo"
    assert exc_info.value.field_name == "name"


@pytest.mark.skipif(sys.version_info < (3, 14), reason="Requires deferred annotations")
def test_undefined_name_in_generic_raises_error():
    with pytest.raises(TypedModelError, match="'strr' is not defined"):

        class GenericTypo(TypedModel, app_label="test_app"):
            data: dict[str, strr]


def test_reference_inside_method_ignores_local_self():
    class Factory:
        def create(self):
            class MethodNode(TypedModel, app_label="test_app"):
                parent: "MethodNode | None"

            return MethodNode

    model = Factory().create()

    assert model._meta.get_field("parent").related_model is model


@pytest.mark.parametrize("annotation", ["Missing[int]", "Missing[int] | None"])
def test_quoted_undefined_generic_raises_error(annotation):
    """An undefined name with arguments can't be a model."""
    with pytest.raises(TypedModelError, match="'Missing' is not defined"):
        type(TypedModel)(
            "UndefinedGeneric",
            (TypedModel,),
            {"__module__": __name__, "__annotations__": {"data": annotation}},
        )
