"""Integration tests for static typing improvements in Phase 2."""

import datetime
import decimal
import uuid

from django.db import models

from dj_typed_models import TypedModel
from dj_typed_models.fields import (
    JSON,
    URL,
    UUID,
    Binary,
    Boolean,
    Char,
    Date,
    DateTime,
    Decimal,
    Duration,
    Email,
    Float,
    Integer,
    IPAddress,
    NotProvided,
    Slug,
    Time,
)


class TestModel(TypedModel):
    """Test model for reveal_type tests."""

    # Basic scalar fields with proper defaults
    name: str = Char(default="test")
    age: int = Integer(default=25)
    rating: float = Float(default=4.5)
    active: bool = Boolean(default=True)
    price: decimal.Decimal = Decimal(default=decimal.Decimal("9.99"))

    # String-based fields
    email: str = Email(default="test@example.com")
    website: str = URL(default="https://example.com")
    slug: str = Slug(default="test-slug")
    ip: str = IPAddress(protocol="IPv4", default="127.0.0.1")

    # DateTime fields with callable defaults
    created_at: datetime.datetime = DateTime(default=datetime.datetime.now)
    updated_at: datetime.datetime = DateTime(auto_now=True)
    birth_date: datetime.date = Date(default=datetime.date.today)
    start_time: datetime.time = Time(default=datetime.time(12, 0))
    duration: datetime.timedelta = Duration(default=datetime.timedelta(hours=1))

    # UUID and Binary fields
    identifier: uuid.UUID = UUID(default=uuid.uuid4)
    data: bytes = Binary(default=b"test data")

    # JSON field
    metadata: dict = JSON(default={"key": "value"})

    # Relationship fields with explicit models
    # Note: These would need actual model classes in practice
    # parent: "TestModel" = ForeignKey("self", on_delete=models.CASCADE)
    # related: list["TestModel"] = ManyToMany("self")

    class Meta:
        app_label = "test_app"


def test_reveal_types():
    """Use reveal_type to verify static typing improvements."""

    # Test relationship helpers with explicit models
    # In practice, these would be actual model classes
    # reveal_type(ForeignKey(TestModel, on_delete=models.CASCADE))  # Should be TestModel
    # reveal_type(ForeignKey(on_delete=models.CASCADE))  # Should be Any

    # Test scalar field helpers return correct types
    char_field = Char(default="test")
    assert isinstance(char_field, models.CharField)

    int_field = Integer(default=42)
    assert isinstance(int_field, models.IntegerField)

    float_field = Float(default=3.14)
    assert isinstance(float_field, models.FloatField)

    bool_field = Boolean(default=True)
    assert isinstance(bool_field, models.BooleanField)

    decimal_field = Decimal(default=decimal.Decimal("1.0"))
    assert isinstance(decimal_field, models.DecimalField)

    # Test string-based fields
    email_field = Email(default="test@example.com")
    assert isinstance(email_field, models.EmailField)

    url_field = URL(default="https://example.com")
    assert isinstance(url_field, models.URLField)

    slug_field = Slug(default="test-slug")
    assert isinstance(slug_field, models.SlugField)

    ip_field = IPAddress(protocol="IPv4", default="127.0.0.1")
    assert isinstance(ip_field, models.GenericIPAddressField)

    # Test datetime fields
    datetime_field = DateTime(default=datetime.datetime.now)
    assert isinstance(datetime_field, models.DateTimeField)

    date_field = Date(default=datetime.date.today)
    assert isinstance(date_field, models.DateField)

    time_field = Time(default=datetime.time(12, 0))
    assert isinstance(time_field, models.TimeField)

    duration_field = Duration(default=datetime.timedelta(hours=1))
    assert isinstance(duration_field, models.DurationField)

    # Test specialized fields
    uuid_field = UUID(default=uuid.uuid4)
    assert isinstance(uuid_field, models.UUIDField)

    binary_field = Binary(default=b"test")
    assert isinstance(binary_field, models.BinaryField)

    json_field = JSON(default={"key": "value"})
    assert isinstance(json_field, models.JSONField)

    # Test NotProvided sentinel
    sentinel = NotProvided()
    assert isinstance(sentinel, NotProvided)
    assert repr(sentinel) == "NotProvided"

    # Test model construction
    model = TestModel(
        name="Test",
        age=30,
        rating=4.8,
        active=True,
        price=decimal.Decimal("19.99"),
        email="user@example.com",
        website="https://example.org",
        slug="test-slug-2",
        ip="192.168.1.1",
        metadata={"nested": "data"},
    )

    # Test model instance properties
    assert model.name == "Test"
    assert model.age == 30
    assert model.rating == 4.8
    assert model.active is True
    assert model.price == decimal.Decimal("19.99")

    return model


def test_literal_types():
    """Test that Literal types work correctly for enum-like kwargs."""

    # This should type check correctly
    ip_field = IPAddress(protocol="IPv4", default="127.0.0.1")
    assert isinstance(ip_field, models.GenericIPAddressField)

    # This should also type check correctly
    ip_field_both = IPAddress(protocol="both", default="::1")
    assert isinstance(ip_field_both, models.GenericIPAddressField)

    # This should cause a type error if uncommented:
    # bad_ip = IPAddress(protocol="invalid", default="127.0.0.1")


def test_callable_defaults():
    """Test that callable defaults work with proper typing."""

    # These should all type check correctly
    uuid_field = UUID(default=uuid.uuid4)
    datetime_field = DateTime(default=datetime.datetime.now)
    date_field = Date(default=datetime.date.today)
    time_field = Time(default=lambda: datetime.time(12, 0))

    assert isinstance(uuid_field, models.UUIDField)
    assert isinstance(datetime_field, models.DateTimeField)
    assert isinstance(date_field, models.DateField)
    assert isinstance(time_field, models.TimeField)


if __name__ == "__main__":
    # Run the tests
    model = test_reveal_types()
    test_literal_types()
    test_callable_defaults()
