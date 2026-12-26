"""An app that uses the library the way a project would."""

import datetime
import decimal
import uuid
from enum import Enum

from django.db import models
from django.db.models.fields.files import FieldFile

from dj_typed_models import (
    JSON,
    UUID,
    Char,
    DateTime,
    Decimal,
    File,
    ForeignKey,
    Many,
    ManyToMany,
    OneToOne,
    TypedModel,
)


class Status(models.TextChoices):
    DRAFT = "draft"
    LIVE = "live"


class Size(str, Enum):  # noqa: UP042 - `str()` of a member is "Size.SMALL", unlike a StrEnum
    SMALL = "s"
    LARGE = "l"


class ProductManager(models.Manager["Product"]):
    def live(self) -> "models.QuerySet[Product]":
        return self.filter(status=Status.LIVE)


class Named(TypedModel, abstract=True, ordering=["name"]):
    name: str = Char(max_length=100)
    """Shown to customers."""


class Category(Named):
    parent: "Category | None" = ForeignKey(related_name="children")


class Product(Named):
    category: Category = ForeignKey(on_delete=models.PROTECT, related_name="products")
    status: Status = Status.DRAFT
    size: Size = Size.SMALL
    photo: FieldFile = File(upload_to="photos", blank=True)
    price: decimal.Decimal = Decimal(max_digits=8, decimal_places=2, default=0)
    tags: "Many[Tag]" = ManyToMany(related_name="products")
    attributes: dict[str, str] = {}
    sizes: list[int] = JSON(default=[1, 2])
    description: str | None = ""
    weight: int | None = None
    created: datetime.datetime = DateTime(auto_now_add=True)

    objects = ProductManager()


class Tag(Named, db_table="shop_labels"):
    pass


class Barcode(TypedModel):
    id: uuid.UUID = UUID(primary_key=True, default=uuid.uuid4)
    product: Product = OneToOne(related_name="barcode")
