"""Tests for fields that hide a module or type that an annotation uses."""

import datetime
import re
import sys
import uuid
from contextlib import contextmanager
from datetime import date

import pytest

from dj_typed_models import JSON, UUID, Date, TypedModel, TypedModelError


@contextmanager
def raises_with_hint(*hints):
    """Expect an error with these hints.

    Before Python 3.14, Python evaluates annotations in the class body. It raises its own error before the metaclass
    runs, so there can't be a hint.
    """

    if sys.version_info < (3, 14):
        with pytest.raises((AttributeError, TypeError)) as exc_info:
            yield

        assert not isinstance(exc_info.value, TypedModelError)
        return

    with pytest.raises(TypedModelError) as exc_info:
        yield

    for hint in hints:
        assert hint in str(exc_info.value)


def test_field_that_hides_its_own_module():
    with raises_with_hint(
        "'UUIDField' object has no attribute 'UUID'",
        "'uuid' is 'HiddenUuid.uuid' instead of the module 'uuid'",
        "`import uuid as uuid_lib`",
    ):

        class HiddenUuid(TypedModel, app_label="test_app"):
            uuid: uuid.UUID = UUID(default=uuid.uuid4)


def test_default_that_hides_a_module():
    with raises_with_hint("`import datetime as dt`"):

        class HiddenDatetime(TypedModel, app_label="test_app"):
            datetime: datetime.datetime | None = None
            date: datetime.date | None = None


def test_field_that_hides_a_type():
    with raises_with_hint("instead of the type 'date'", "`date_type`"):

        class HiddenDate(TypedModel, app_label="test_app"):
            date: date | None = None


def test_field_that_hides_a_builtin():
    with raises_with_hint("instead of the type 'dict'"):

        class HiddenBuiltin(TypedModel, app_label="test_app"):
            dict: dict[str, int] = JSON()


def test_field_that_hides_a_module_in_a_function():
    # A local name of this function, not a global
    import decimal

    one = decimal.Decimal(1)

    with raises_with_hint("`import decimal as decimal_lib`"):

        class HiddenLocal(TypedModel, app_label="test_app"):
            decimal: decimal.Decimal | None = one


def test_method_that_hides_a_type():
    with raises_with_hint("'date' is 'HiddenByMethod.date'"):

        class HiddenByMethod(TypedModel, app_label="test_app"):
            def date(self):
                return self.created

            created: date | None


def test_first_of_two_errors_is_explained():
    with raises_with_hint("`import uuid as uuid_lib`"):

        class TwoHidden(TypedModel, app_label="test_app"):
            uuid: uuid.UUID = UUID()
            datetime: datetime.datetime | None = None


def test_unrelated_error_has_no_hint():
    """`uuid` hides a module, but the typo is the cause."""

    with pytest.raises(
        (TypedModelError, AttributeError), match="has no attribute 'dat'"
    ) as exc_info:

        class Unrelated(TypedModel, app_label="test_app"):
            created: datetime.dat
            uuid: str = ""

    assert "instead of" not in str(exc_info.value)


def test_annotation_that_is_another_field_raises_error():
    """Both names would be the same field, and Django would lose one of them."""

    match = re.escape("'SharedField.end' is annotated with the field 'date'")

    with pytest.raises(TypedModelError, match=match) as exc_info:

        class SharedField(TypedModel, app_label="test_app"):
            date: date = Date()
            end: date

    assert exc_info.value.field_name == "end"
    assert "`date_type`" in str(exc_info.value)
