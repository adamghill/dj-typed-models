"""Tests that an enum field gives you the enum, wherever its value comes from."""

import json

import pytest
from django.core import serializers
from django.db.models import Max
from django.forms import modelform_factory

from tests.shop.models import Category, Product, Size, Status

pytestmark = pytest.mark.django_db


@pytest.fixture
def product():
    category = Category.objects.create(name="Shoes")
    return Product.objects.create(
        name="Boot", category=category, status=Status.LIVE, size=Size.LARGE
    )


@pytest.fixture
def form_class():
    return modelform_factory(Product, fields=["status", "size"])


def test_loaded_value_is_the_enum(product):
    loaded = Product.objects.get()

    assert loaded.status is Status.LIVE
    assert loaded.status.label == "Live"
    assert loaded.size is Size.LARGE


def test_values_and_aggregates_are_the_enum(product):
    assert Product.objects.values_list("status", flat=True).get() is Status.LIVE
    assert Product.objects.aggregate(last=Max("status")) == {"last": Status.LIVE}


def test_unknown_value_is_loaded_unchanged(product):
    Product.objects.update(status="old")

    assert Product.objects.get().status == "old"


def test_loaded_value_can_be_saved(product):
    Product.objects.get().save()

    assert Product.objects.filter(status="live", size="l").count() == 1


def test_display_value(product):
    loaded = Product.objects.get()

    assert loaded.get_status_display() == "Live"
    assert loaded.get_size_display() == "LARGE"


def test_form_sets_the_enum(product, form_class):
    form = form_class({"status": "draft", "size": "s"}, instance=product)

    assert form.is_valid(), form.errors
    assert form.save().status is Status.DRAFT
    assert product.size is Size.SMALL


def test_form_rejects_an_unknown_value(product, form_class):
    form = form_class({"status": "old", "size": "s"}, instance=product)

    assert list(form.errors) == ["status"]


def test_form_selects_the_current_value(product, form_class):
    html = str(form_class(instance=Product.objects.get())["size"])

    assert 'value="l" selected' in html


def test_full_clean_converts_a_plain_value(product):
    product.status = "draft"
    product.full_clean(exclude=["attributes"])

    assert product.status is Status.DRAFT


@pytest.mark.parametrize("format_", ["json", "xml"])
def test_serializer_round_trip(product, format_):
    data = serializers.serialize(format_, Product.objects.all())
    restored = next(iter(serializers.deserialize(format_, data))).object

    assert restored.size is Size.LARGE
    assert restored.status is Status.LIVE


def test_serialized_value_is_the_stored_value(product):
    fields = json.loads(serializers.serialize("json", Product.objects.all()))[0]["fields"]

    assert fields["status"] == "live"
    assert fields["size"] == "l"
