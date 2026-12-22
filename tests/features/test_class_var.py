"""Tests for ClassVar annotations."""

from typing import ClassVar

from dj_typed_models import TypedModel


def test_class_var_is_not_a_field():
    class ClassVarModel(TypedModel, app_label="test_app"):
        LIMIT: ClassVar[int] = 3
        name: str

    assert ClassVarModel.LIMIT == 3
    assert [field.name for field in ClassVarModel._meta.fields] == ["id", "name"]
