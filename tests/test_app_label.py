import pytest

from dj_typed_models import TypedModel


def test_not_set_by_default():
    """Verify that app_label is not set by default."""
    with pytest.raises(RuntimeError, match="doesn't declare an explicit app_label"):

        class NoAppLabelModel(TypedModel):
            name: str


def test_from_meta():
    """Verify that app_label can be set via Meta class."""

    class MetaAppModel(TypedModel):
        name: str

        class Meta:
            app_label = "meta_app"

    assert MetaAppModel._meta.app_label == "meta_app"
