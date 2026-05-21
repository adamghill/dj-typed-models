"""Fixed tests for Phase 7 - Class kwargs for Meta options."""

import pytest
from django.db import models

from dj_typed_models import TypedModel
from dj_typed_models.fields import Char, Integer, Text


class TestClassKwargsBasic:
    """Test basic class kwargs functionality."""

    def test_single_meta_option_as_kwarg(self):
        """Test that a single Meta option as class kwarg produces the correct _meta attribute."""

        class Person(TypedModel, db_table="people"):
            name: str
            email: str

            class Meta:
                app_label = "test_app"

        assert Person._meta.db_table == "people"
        assert Person._meta.app_label == "test_app"

    def test_multiple_meta_options_as_kwargs(self):
        """Test that multiple Meta options as class kwargs all work."""

        class Article(
            TypedModel,
            db_table="articles",
            ordering=["-published_date"],
            verbose_name="Article",
            verbose_name_plural="Articles",
        ):
            title: str
            content: str
            published_date: models.DateTimeField

            class Meta:
                app_label = "test_app"

        assert Article._meta.db_table == "articles"
        assert Article._meta.ordering == ["-published_date"]
        assert Article._meta.verbose_name == "Article"
        assert Article._meta.verbose_name_plural == "Articles"


class TestClassKwargsWithMeta:
    """Test interaction between class kwargs and inner Meta class."""

    def test_inner_meta_wins_over_kwargs(self):
        """Test that inner Meta attributes win over class kwargs for the same option."""

        class Person(TypedModel, db_table="people_kwargs", ordering=["name"]):
            name: str
            email: str

            class Meta:
                app_label = "test_app"
                db_table = "people_meta"  # This should win
                # ordering should come from kwargs

        assert Person._meta.db_table == "people_meta"  # Meta wins
        assert Person._meta.ordering == ["name"]  # From kwargs
        assert Person._meta.app_label == "test_app"

    def test_non_conflicting_options_combine(self):
        """Test that class kwargs and inner Meta combine when not conflicting."""

        class Article(TypedModel, db_table="articles", ordering=["-created"]):
            title: str
            content: str

            class Meta:
                app_label = "test_app"
                verbose_name = "Article"  # Only in Meta
                # db_table and ordering come from kwargs

        assert Article._meta.db_table == "articles"  # From kwargs
        assert Article._meta.ordering == ["-created"]  # From kwargs
        assert Article._meta.verbose_name == "Article"  # From Meta
        assert Article._meta.app_label == "test_app"

    def test_kwargs_validation_rejects_unknown_options(self):
        """Test that Django's Meta validation rejects unknown attributes."""

        # Django's Meta validation rejects unknown attributes
        with pytest.raises(TypeError, match="invalid attribute"):

            class CustomModel(TypedModel, custom_option="custom_value", another_option=42):
                name: str

                class Meta:
                    app_label = "test_app"


class TestClassKwargsEdgeCases:
    """Test edge cases and error conditions."""

    def test_empty_kwargs(self):
        """Test that empty kwargs work fine."""

        class SimpleModel(TypedModel):
            name: str

            class Meta:
                app_label = "test_app"

        assert SimpleModel._meta.app_label == "test_app"
        # Django auto-generates db_table when not provided
        assert SimpleModel._meta.db_table == "test_app_simplemodel"

    def test_inheritance_with_kwargs(self):
        """Test that class kwargs work with model inheritance."""

        class BasePerson(TypedModel, abstract=True):
            name: str
            created_at: models.DateTimeField(auto_now_add=True)

            class Meta:
                abstract = True

        class Employee(BasePerson, db_table="employees", ordering=["name"]):
            employee_id: str
            salary: models.DecimalField()

            class Meta:
                app_label = "test_app"

        assert Employee._meta.db_table == "employees"
        assert Employee._meta.ordering == ["name"]
        assert Employee._meta.app_label == "test_app"
        assert Employee._meta.abstract is False


class TestClassKwargsIntegration:
    """Integration tests with other dj-typed-models features."""

    def test_class_kwargs_with_typed_fields(self):
        """Test that class kwargs work with typed field definitions."""

        class Product(TypedModel, db_table="products", ordering=["name"], verbose_name="Product"):
            name: str = Char(max_length=100)
            sku: str = Char(max_length=50, unique=True)
            price: int = Integer()
            description: str = Text()

            class Meta:
                app_label = "test_app"

        assert Product._meta.db_table == "products"
        assert Product._meta.ordering == ["name"]
        assert Product._meta.verbose_name == "Product"

        # Verify fields are properly created
        name_field = Product._meta.get_field("name")
        assert name_field.max_length == 100

    def test_class_kwargs_with_relationships(self):
        """Test that class kwargs work with relationship fields."""

        class Category(TypedModel, db_table="categories"):
            name: str

            class Meta:
                app_label = "test_app"

        class Product(TypedModel, db_table="products", ordering=["name"]):
            name: str
            category: Category = models.ForeignKey(Category, on_delete=models.CASCADE)

            class Meta:
                app_label = "test_app"

        assert Product._meta.db_table == "products"
        assert Product._meta.ordering == ["name"]

        # Verify relationship field works
        category_field = Product._meta.get_field("category")
        assert category_field.related_model == Category


class TestPhase7SuccessCriteria:
    """Tests that verify Phase 7 success criteria."""

    def test_class_kwargs_provide_typed_interface(self):
        """Test that class kwargs provide a typed interface for Meta options."""

        # This should work with IDE autocomplete due to __init_subclass__ signature
        class WellTypedModel(TypedModel, db_table="well_typed", ordering=["name"], verbose_name="Well Typed Model"):
            name: str

            class Meta:
                app_label = "test_app"

        assert WellTypedModel._meta.db_table == "well_typed"
        assert WellTypedModel._meta.ordering == ["name"]
        assert WellTypedModel._meta.verbose_name == "Well Typed Model"

    def test_no_silent_fallbacks_for_invalid_kwargs(self):
        """Test that invalid kwargs raise errors rather than silently failing."""

        # Invalid Meta options should raise TypeError
        with pytest.raises(TypeError, match="invalid attribute"):

            class InvalidModel(TypedModel, definitely_not_a_meta_option="invalid"):
                name: str

                class Meta:
                    app_label = "test_app"
