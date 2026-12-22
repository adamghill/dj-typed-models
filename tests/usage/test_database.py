"""Tests that typed models work with migrations and a database."""

import decimal

import pytest
from django.core.management import call_command
from django.db.models import ProtectedError

from tests.shop.models import Barcode, Category, Product, Status, Tag


@pytest.fixture
def product(db):
    category = Category.objects.create(name="Shoes")

    return Product.objects.create(name="Boot", category=category, price=decimal.Decimal("9.50"))


@pytest.mark.django_db
def test_migrations_match_models():
    call_command("makemigrations", "shop", check=True, dry_run=True, verbosity=0)


@pytest.mark.django_db
def test_system_checks_pass():
    call_command("check", "shop", fail_level="WARNING", verbosity=0)


def test_values_are_loaded_from_the_database(product):
    loaded = Product.objects.get(name="Boot")

    assert loaded.price == decimal.Decimal("9.50")
    assert loaded.status == Status.DRAFT
    assert loaded.attributes == {}
    assert loaded.sizes == [1, 2]
    assert loaded.description == ""
    assert loaded.created is not None


def test_enum_can_be_filtered(product):
    Product.objects.create(name="Clog", category=product.category, status=Status.LIVE)

    assert Product.objects.get(status=Status.LIVE).name == "Clog"


def test_foreign_key_reverse_relation(product):
    assert list(product.category.products.all()) == [product]


def test_foreign_key_on_delete(product):
    with pytest.raises(ProtectedError):
        product.category.delete()


def test_self_reference(product):
    child = Category.objects.create(name="Boots", parent=product.category)

    assert product.category.parent is None
    assert list(product.category.children.all()) == [child]


def test_many_to_many(product):
    tag = Tag.objects.create(name="winter")
    product.tags.add(tag)

    assert list(Product.objects.filter(tags__name="winter")) == [product]
    assert list(tag.products.all()) == [product]


def test_one_to_one(product):
    barcode = Barcode.objects.create(product=product)

    assert Product.objects.get(barcode=barcode.id) == product


def test_inherited_ordering(product):
    Product.objects.create(name="Ankle boot", category=product.category)

    assert [p.name for p in Product.objects.all()] == ["Ankle boot", "Boot"]
