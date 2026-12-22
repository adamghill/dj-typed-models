"""Tests for models that refer to themselves."""

from dj_typed_models import TypedModel
from dj_typed_models.fields import ForeignKey, Many, ManyToMany


def test_quoted_self_reference():
    class QuotedNode(TypedModel, app_label="test_app"):
        name: str
        parent: "QuotedNode | None"

    field = QuotedNode._meta.get_field("parent")

    assert field.related_model is QuotedNode
    assert field.null is True


def test_self_reference_with_explicit_target():
    class ExplicitNode(TypedModel, app_label="test_app"):
        parent: "ExplicitNode" = ForeignKey("self")

    assert ExplicitNode._meta.get_field("parent").related_model is ExplicitNode


def test_self_reference_with_inferred_many_to_many_is_symmetrical():
    class SymmetricalNode(TypedModel, app_label="test_app"):
        friends: "Many[SymmetricalNode]" = ManyToMany()

    field = SymmetricalNode._meta.get_field("friends")

    assert field.related_model is SymmetricalNode
    assert field.remote_field.symmetrical is True


def test_self_reference_respects_explicit_symmetrical():
    class AsymmetricalNode(TypedModel, app_label="test_app"):
        following: "Many[AsymmetricalNode]" = ManyToMany(symmetrical=False)

    assert AsymmetricalNode._meta.get_field("following").remote_field.symmetrical is False
