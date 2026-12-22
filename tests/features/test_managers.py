"""Tests for custom managers."""

from typing import ClassVar

import pytest
from django.db import models

from dj_typed_models import TypedModel, TypedModelError
from tests.shop.models import Category, Product, Status


@pytest.mark.django_db
def test_custom_manager():
    category = Category.objects.create(name="Shoes")
    Product.objects.create(name="Boot", category=category)
    clog = Product.objects.create(name="Clog", category=category, status=Status.LIVE)

    assert list(Product.objects.live()) == [clog]


def test_annotated_manager_raises_error():
    with pytest.raises(TypedModelError, match=r"Remove the annotation: objects = Manager\(\)"):

        class ManagerModel(TypedModel, app_label="test_app"):
            name: str
            objects: models.Manager = models.Manager()


def test_manager_can_be_annotated_with_class_var():
    class ClassVarManagerModel(TypedModel, app_label="test_app"):
        name: str
        objects: ClassVar[models.Manager] = models.Manager()

    assert [f.name for f in ClassVarManagerModel._meta.fields] == ["id", "name"]
