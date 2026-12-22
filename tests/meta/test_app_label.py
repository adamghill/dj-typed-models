"""Tests for app_label configuration."""

import pytest

from dj_typed_models import TypedModel


def test_missing_app_label_raises_error():
    """Verify that app_label is required."""
    with pytest.raises(RuntimeError, match="doesn't declare an explicit app_label"):

        class NoAppLabelModel(TypedModel):
            name: str


def test_app_label_from_meta_class():
    """Verify that app_label can be set via Meta class."""

    class MetaAppModel(TypedModel):
        name: str

        class Meta:
            app_label = "meta_app"

    assert MetaAppModel._meta.app_label == "meta_app"
