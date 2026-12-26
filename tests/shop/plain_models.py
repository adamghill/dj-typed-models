"""The models in `models.py`, written with plain Django. They aren't part of the app's registry."""

import uuid

from django.apps.registry import Apps
from django.db import models

from tests.shop.models import Size, Status

registry = Apps()


class Named(models.Model):
    name = models.CharField(max_length=100, help_text="Shown to customers.")

    class Meta:
        abstract = True
        app_label = "shop"
        apps = registry
        ordering = ["name"]


class Category(Named):
    parent = models.ForeignKey("self", null=True, on_delete=models.CASCADE, related_name="children")


class Tag(Named):
    class Meta(Named.Meta):
        db_table = "shop_labels"


class Product(Named):
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="products")
    status = models.CharField(max_length=5, choices=Status.choices, default=Status.DRAFT)
    size = models.CharField(
        max_length=1, choices=[("s", "SMALL"), ("l", "LARGE")], default=Size.SMALL
    )
    photo = models.FileField(upload_to="photos", blank=True)
    price = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    tags = models.ManyToManyField(Tag, related_name="products")
    attributes = models.JSONField(blank=True, default=dict)
    sizes = models.JSONField(default=lambda: [1, 2])
    description = models.CharField(max_length=255, null=True, blank=True, default="")
    weight = models.IntegerField(null=True, blank=True)
    created = models.DateTimeField(auto_now_add=True)


class Barcode(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    product = models.OneToOneField(Product, on_delete=models.CASCADE, related_name="barcode")

    class Meta:
        app_label = "shop"
        apps = registry
