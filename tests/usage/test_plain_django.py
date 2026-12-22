"""Tests that typed models are the same as the plain Django models they replace."""

import pytest
from django.db.migrations.state import ModelState

from tests.shop import models as typed_models
from tests.shop import plain_models

NAMES = ["Category", "Tag", "Product", "Barcode"]


def get_fields(model):
    """Describe each field the way a migration does."""

    fields = {}

    for field in [*model._meta.local_fields, *model._meta.local_many_to_many]:
        _, path, args, kwargs = field.deconstruct()

        if callable(kwargs.get("default")):
            # Equal functions aren't the same object
            kwargs["default"] = type(field.get_default())

        fields[field.name] = (path, args, kwargs)

    return fields


@pytest.mark.parametrize("name", NAMES)
def test_fields_are_the_same(name):
    typed = get_fields(getattr(typed_models, name))
    plain = get_fields(getattr(plain_models, name))

    assert typed == plain


@pytest.mark.parametrize("name", NAMES)
def test_field_order_is_the_same(name):
    typed = getattr(typed_models, name)
    plain = getattr(plain_models, name)

    assert [f.name for f in typed._meta.fields] == [f.name for f in plain._meta.fields]


@pytest.mark.parametrize("name", NAMES)
def test_migration_options_are_the_same(name):
    typed = ModelState.from_model(getattr(typed_models, name)).options
    plain = ModelState.from_model(getattr(plain_models, name)).options
    plain.pop("apps", None)
    # Only there because the plain Tag extends Named.Meta explicitly
    typed.pop("abstract", None)
    plain.pop("abstract", None)

    assert typed == plain
