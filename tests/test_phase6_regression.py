"""Regression tests for Phase 6.3 - ensure existing patterns continue to work."""

import typing
from typing import ClassVar

import pytest
from django.db import models

from dj_typed_models import TypedModel
from dj_typed_models.errors import TypedModelError
from dj_typed_models.fields import Char, Integer, Text


class TestOptionalParity:
    """Test that typing.Optional[T] parity with T | None."""

    def test_optional_vs_union_none(self):
        """Test that Optional[T] and T | None both produce null=True."""

        class TestModel(TypedModel):
            optional_field1: str | None
            optional_field2: str | None
            regular_field: str

            class Meta:
                app_label = "test_app"

        field1 = TestModel._meta.get_field("optional_field1")
        field2 = TestModel._meta.get_field("optional_field2")
        regular = TestModel._meta.get_field("regular_field")

        # Both Optional[str] and str | None should have null=True
        assert field1.null is True
        assert field2.null is True
        assert regular.null is False


class TestAnnotationIsDjangoField:
    """Test annotation IS a Django Field class."""

    def test_annotation_is_field_class(self):
        """Test that annotation being a Django Field class instantiates with defaults."""

        class TestModel(TypedModel):
            email: models.EmailField
            url: models.URLField
            integer: models.IntegerField

            class Meta:
                app_label = "test_app"

        email_field = TestModel._meta.get_field("email")
        url_field = TestModel._meta.get_field("url")
        integer_field = TestModel._meta.get_field("integer")

        # Should be properly instantiated Django fields
        assert isinstance(email_field, models.EmailField)
        assert isinstance(url_field, models.URLField)
        assert isinstance(integer_field, models.IntegerField)

        # Should have default Django field properties
        assert email_field.max_length == 254  # EmailField default
        assert url_field.max_length == 200  # URLField default
        assert integer_field.null is False


class TestAnnotationIsFieldClassWithValueInstance:
    """Test annotation IS a Django Field class + value is an instance."""

    def test_field_class_annotation_with_instance_value(self):
        """Test that when annotation is field class and value is instance, value wins."""

        class TestModel(TypedModel):
            email: models.EmailField = models.EmailField(max_length=100)
            url: models.URLField = models.URLField(max_length=500)

            class Meta:
                app_label = "test_app"

        email_field = TestModel._meta.get_field("email")
        url_field = TestModel._meta.get_field("url")

        # Should use the instance properties, not annotation defaults
        assert email_field.max_length == 100  # From instance, not 254 default
        assert url_field.max_length == 500  # From instance, not 200 default


class TestUnannotatedBareClassReference:
    """Test unannotated bare class reference auto-instantiation."""

    def test_unannotated_field_class(self):
        """Test that unannotated bare class reference raises error (strict validation)."""

        with pytest.raises(TypedModelError) as exc_info:

            class TestModel(TypedModel):
                email = models.EmailField
                url = models.URLField(max_length=300)

                class Meta:
                    app_label = "test_app"

        # Should raise error about missing type annotation
        assert "is a Django field but has no type annotation" in str(exc_info.value)


class TestMethodPreservation:
    """Test that methods survive class transformation."""

    def test_str_method_preserved(self):
        """Test that __str__ method is preserved."""

        class TestModel(TypedModel):
            name: str

            def __str__(self):
                return f"TestModel: {self.name}"

            class Meta:
                app_label = "test_app"

        # Method should be preserved
        instance = TestModel(name="test")
        assert str(instance) == "TestModel: test"

    def test_custom_methods_preserved(self):
        """Test that custom methods are preserved."""

        class TestModel(TypedModel):
            name: str
            age: int

            def get_display_name(self):
                return f"{self.name} ({self.age})"

            @classmethod
            def create_adult(cls, name):
                return cls(name=name, age=18)

            @property
            def is_adult(self):
                return self.age >= 18

            class Meta:
                app_label = "test_app"

        # All methods should work
        instance = TestModel(name="John", age=25)
        assert instance.get_display_name() == "John (25)"
        assert instance.is_adult is True

        adult = TestModel.create_adult("Jane")
        assert adult.name == "Jane"
        assert adult.age == 18


class TestMetaOptionsPassThrough:
    """Test that Meta options pass through unmodified."""

    def test_standard_meta_options(self):
        """Test that standard Meta options are preserved."""

        class TestModel(TypedModel):
            name: str
            age: int

            class Meta:
                app_label: ClassVar[str] = "test_app"
                db_table: ClassVar[str] = "test_custom_table"
                ordering: ClassVar[list[str]] = ["name", "-age"]
                verbose_name: ClassVar[str] = "Test Model"
                verbose_name_plural: ClassVar[str] = "Test Models"
                db_table_comment: ClassVar[str] = "Test table comment"

        # Meta options should be preserved
        assert TestModel._meta.db_table == "test_custom_table"
        assert TestModel._meta.ordering == ["name", "-age"]
        assert TestModel._meta.verbose_name == "Test Model"
        assert TestModel._meta.verbose_name_plural == "Test Models"
        assert TestModel._meta.db_table_comment == "Test table comment"


class TestJSONFieldTypeMapping:
    """Test that metadata: dict / tags: list → JSONField."""

    def test_dict_and_list_to_jsonfield(self):
        """Test that dict and list annotations become JSONField."""

        class TestModel(TypedModel):
            metadata: dict
            tags: list
            config: dict[str, typing.Any]
            items: list[str]

            class Meta:
                app_label = "test_app"

        metadata_field = TestModel._meta.get_field("metadata")
        tags_field = TestModel._meta.get_field("tags")
        config_field = TestModel._meta.get_field("config")
        items_field = TestModel._meta.get_field("items")

        # All should be JSONField instances
        assert isinstance(metadata_field, models.JSONField)
        assert isinstance(tags_field, models.JSONField)
        assert isinstance(config_field, models.JSONField)
        assert isinstance(items_field, models.JSONField)


class TestFieldHelperCompatibility:
    """Test that field helpers continue to work as before."""

    def test_field_helpers_work_normally(self):
        """Test that field helpers work normally with Phase 6 changes."""

        class TestModel(TypedModel):
            name: str = Char(max_length=100)
            age: int = Integer(default=0)
            bio: str = Text()

            class Meta:
                app_label = "test_app"

        name_field = TestModel._meta.get_field("name")
        age_field = TestModel._meta.get_field("age")
        bio_field = TestModel._meta.get_field("bio")

        # Should work as before
        assert isinstance(name_field, models.CharField)
        assert name_field.max_length == 100

        assert isinstance(age_field, models.IntegerField)
        assert age_field.default == 0

        assert isinstance(bio_field, models.TextField)


class TestPhase6FeaturesDontBreakExisting:
    """Test that Phase 6 features don't break existing functionality."""

    def test_empty_string_defaults_with_field_helpers(self):
        """Test that empty string defaults work with field helpers."""

        class TestModel(TypedModel):
            name: str = Char(max_length=100, default="")
            description: str = Text(default="")

            class Meta:
                app_label = "test_app"

        name_field = TestModel._meta.get_field("name")
        description_field = TestModel._meta.get_field("description")

        # Should set blank=True due to empty string default
        assert name_field.blank is True
        assert description_field.blank is True
        assert name_field.default == ""
        assert description_field.default == ""

    def test_explicit_blank_overrides_empty_string(self):
        """Test that explicit blank=False overrides empty string default."""

        class TestModel(TypedModel):
            name: str = Char(max_length=100, blank=False, default="")

            class Meta:
                app_label = "test_app"

        name_field = TestModel._meta.get_field("name")

        # explicit blank=False should be preserved
        assert name_field.blank is False
        assert name_field.default == ""
