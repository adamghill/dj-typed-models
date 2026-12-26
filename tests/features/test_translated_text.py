"""Tests for text from `gettext_lazy`."""

import pytest
from django.core.exceptions import ValidationError
from django.db import models
from django.db.migrations.state import ModelState
from django.db.migrations.writer import MigrationWriter
from django.utils.functional import Promise
from django.utils.translation import gettext_lazy as _
from django.utils.translation import override

from dj_typed_models import Char, TypedModel

# Django has translations for these
OPTIONS = {
    "verbose_name": _("Email address"),
    "help_text": _("Enter a number."),
    "error_messages": {"blank": _("This field is required.")},
}


class Translated(
    TypedModel, app_label="test_app", verbose_name=_("Yes"), verbose_name_plural=_("No")
):
    name: str = Char(**OPTIONS)


def test_field_migrates_like_the_django_field():
    field = Translated._meta.get_field("name")
    expected = models.CharField(max_length=255, **OPTIONS)

    assert MigrationWriter.serialize(field) == MigrationWriter.serialize(expected)


def test_class_arguments_migrate_like_meta():
    class PlainTranslated(models.Model):
        class Meta:
            app_label = "test_app"
            verbose_name = _("Yes")
            verbose_name_plural = _("No")

    options = ModelState.from_model(Translated).options
    expected = ModelState.from_model(PlainTranslated).options

    # Still translated later, instead of once when the class is created
    assert isinstance(options["verbose_name"], Promise)
    assert MigrationWriter.serialize(options) == MigrationWriter.serialize(expected)


def test_text_is_translated_when_it_is_used():
    field = Translated._meta.get_field("name")

    with override("de"):
        assert str(field.help_text) == "Bitte eine Zahl eingeben."
        assert str(Translated._meta.verbose_name) == "Ja"

        with pytest.raises(ValidationError, match="Dieses Feld ist zwingend erforderlich"):
            field.clean("", None)
