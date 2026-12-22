"""Tests for inheriting Meta options from abstract parents."""

from dj_typed_models import TypedModel


class OrderedBase(TypedModel):
    name: str

    class Meta:
        abstract = True
        app_label = "test_app"
        ordering = ["name"]


def test_meta_is_inherited_from_abstract_parent():
    class InheritedMeta(OrderedBase):
        age: int

    assert InheritedMeta._meta.ordering == ["name"]
    assert InheritedMeta._meta.app_label == "test_app"
    assert InheritedMeta._meta.abstract is False


def test_class_kwargs_extend_inherited_meta():
    class ExtendedMeta(OrderedBase, db_table="extended"):
        age: int

    assert ExtendedMeta._meta.db_table == "extended"
    assert ExtendedMeta._meta.ordering == ["name"]


def test_class_kwargs_override_inherited_meta():
    class OverriddenMeta(OrderedBase, ordering=["-name"]):
        age: int

    assert OverriddenMeta._meta.ordering == ["-name"]


def test_class_kwargs_override_explicitly_inherited_meta():
    class ExplicitMeta(OrderedBase, ordering=["-name"]):
        class Meta(OrderedBase.Meta):
            db_table = "explicit"

    assert ExplicitMeta._meta.ordering == ["-name"]
    assert ExplicitMeta._meta.db_table == "explicit"
