"""Tests for string-based field types: Email, URL, Slug, IPAddress, Text."""

from django.db import models

from dj_typed_models import TypedModel
from dj_typed_models.fields import URL, Email, IPAddress, Slug, Text


def test_email_field_creates_emailfield():
    class EmailFieldModel(TypedModel):
        email: str = Email()

        class Meta:
            app_label = "test_app"

    field = EmailFieldModel._meta.get_field("email")
    assert isinstance(field, models.EmailField)


def test_email_field_with_default():
    class EmailDefaultModel(TypedModel):
        email: str = Email(default="test@example.com")

        class Meta:
            app_label = "test_app"

    field = EmailDefaultModel._meta.get_field("email")
    assert field.default == "test@example.com"


def test_url_field_creates_urlfield():
    class URLFieldModel(TypedModel):
        website: str = URL()

        class Meta:
            app_label = "test_app"

    field = URLFieldModel._meta.get_field("website")
    assert isinstance(field, models.URLField)


def test_url_field_with_max_length():
    class URLMaxLengthModel(TypedModel):
        website: str = URL(max_length=500)

        class Meta:
            app_label = "test_app"

    field = URLMaxLengthModel._meta.get_field("website")
    assert field.max_length == 500


def test_slug_field_creates_slugfield():
    class SlugFieldModel(TypedModel):
        slug: str = Slug()

        class Meta:
            app_label = "test_app"

    field = SlugFieldModel._meta.get_field("slug")
    assert isinstance(field, models.SlugField)


def test_slug_field_with_default():
    class SlugDefaultModel(TypedModel):
        slug: str = Slug(default="default-slug")

        class Meta:
            app_label = "test_app"

    field = SlugDefaultModel._meta.get_field("slug")
    assert field.default == "default-slug"


def test_ipaddress_field_creates_generic_ipaddressfield():
    class IPAddressFieldModel(TypedModel):
        ip: str = IPAddress()

        class Meta:
            app_label = "test_app"

    field = IPAddressFieldModel._meta.get_field("ip")
    assert isinstance(field, models.GenericIPAddressField)


def test_ipaddress_field_with_ipv4_protocol():
    class IPAddressIPv4Model(TypedModel):
        ip: str = IPAddress(protocol="IPv4", default="127.0.0.1")

        class Meta:
            app_label = "test_app"

    field = IPAddressIPv4Model._meta.get_field("ip")
    assert field.protocol == "IPv4"
    assert field.default == "127.0.0.1"


def test_ipaddress_field_with_ipv6_protocol():
    class IPAddressIPv6Model(TypedModel):
        ip: str = IPAddress(protocol="IPv6", default="::1")

        class Meta:
            app_label = "test_app"

    field = IPAddressIPv6Model._meta.get_field("ip")
    assert field.protocol == "IPv6"
    assert field.default == "::1"


def test_ipaddress_field_with_both_protocol():
    class IPAddressBothModel(TypedModel):
        ip: str = IPAddress(protocol="both", default="127.0.0.1")

        class Meta:
            app_label = "test_app"

    field = IPAddressBothModel._meta.get_field("ip")
    assert field.protocol == "both"


def test_text_field_creates_textfield():
    class TextFieldModel(TypedModel):
        content: str = Text()

        class Meta:
            app_label = "test_app"

    field = TextFieldModel._meta.get_field("content")
    assert isinstance(field, models.TextField)


def test_text_field_with_default():
    class TextDefaultModel(TypedModel):
        content: str = Text(default="default content")

        class Meta:
            app_label = "test_app"

    field = TextDefaultModel._meta.get_field("content")
    assert field.default == "default content"
