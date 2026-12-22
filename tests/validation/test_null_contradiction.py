"""Tests for null=False contradiction with | None annotation."""

import pytest

from dj_typed_models import TypedModel
from dj_typed_models.errors import TypedModelError
from dj_typed_models.fields import Char, ForeignKey, Integer, OneToOne


def test_null_false_with_optional_annotation_raises_error():
    """Explicitly setting null=False while annotating str | None raises TypedModelError."""
    with pytest.raises(TypedModelError) as exc_info:

        class BadModel(TypedModel):
            name: str | None = Char(null=False)

            class Meta:
                app_label = "test_app"

    assert "null=False" in str(exc_info.value)
    assert "includes None" in str(exc_info.value)


def test_null_false_with_optional_int_annotation_raises_error():
    """Explicitly setting null=False while annotating int | None raises TypedModelError."""
    with pytest.raises(TypedModelError):

        class BadModel(TypedModel):
            count: int | None = Integer(null=False)

            class Meta:
                app_label = "test_app"


def test_null_not_set_with_optional_annotation_sets_null_true():
    """Not setting null with | None annotation silently sets null=True."""

    class NullInferredModel(TypedModel):
        name: str | None = Char()

        class Meta:
            app_label = "test_app"

    assert NullInferredModel._meta.get_field("name").null is True


def test_null_true_with_optional_annotation_is_fine():
    """Explicitly null=True with | None annotation is consistent — no error."""

    class NullTrueConsistentModel(TypedModel):
        name: str | None = Char(null=True)

        class Meta:
            app_label = "test_app"

    assert NullTrueConsistentModel._meta.get_field("name").null is True


def test_null_false_without_optional_annotation_is_fine():
    """Explicitly null=False with non-optional annotation is valid."""

    class NullFalseNonOptionalModel(TypedModel):
        name: str = Char(null=False)

        class Meta:
            app_label = "test_app"

    assert NullFalseNonOptionalModel._meta.get_field("name").null is False


@pytest.mark.parametrize("helper", [ForeignKey, OneToOne])
def test_null_false_with_optional_relationship_raises_error(helper):
    """Explicitly setting null=False while annotating Model | None raises TypedModelError."""

    class NullContradictionTarget(TypedModel, app_label="test_app"):
        name: str

    with pytest.raises(TypedModelError, match="null=False"):

        class BadModel(TypedModel, app_label="test_app"):
            target: NullContradictionTarget | None = helper(null=False)
