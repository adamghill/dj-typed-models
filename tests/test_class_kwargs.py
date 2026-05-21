"""Tests for Phase 7 - Class kwargs for Meta options."""

from django.db import models
from django.db.models import Index, UniqueConstraint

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

    def test_complex_meta_options(self):
        """Test complex Meta options like indexes and constraints."""

        class Product(
            TypedModel,
            db_table="products",
            ordering=["name"],
            indexes=[Index(fields=["sku"], name="product_sku_idx")],
            constraints=[UniqueConstraint(fields=["sku"], name="unique_sku")],
        ):
            name: str
            sku: str
            price: models.DecimalField

            class Meta:
                app_label = "test_app"

        assert Product._meta.db_table == "products"
        assert Product._meta.ordering == ["name"]
        assert len(Product._meta.indexes) == 1
        assert Product._meta.indexes[0].name == "product_sku_idx"
        assert len(Product._meta.constraints) == 1
        assert Product._meta.constraints[0].name == "unique_sku"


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

    def test_kwargs_escape_hatch(self):
        """Test that **kwargs escape hatch passes through unknown options."""

        class CustomModel(TypedModel, custom_option="custom_value", another_option=42):
            name: str

            class Meta:
                app_label = "test_app"

        # Custom options should be accessible as attributes
        assert hasattr(CustomModel._meta, "custom_option")
        assert CustomModel._meta.custom_option == "custom_value"
        assert hasattr(CustomModel._meta, "another_option")
        assert CustomModel._meta.another_option == 42


class TestClassKwargsTypes:
    """Test type validation for class kwargs."""

    def test_string_options(self):
        """Test string-type options."""

        class Model(
            TypedModel,
            db_table="test_table",
            verbose_name="Test Model",
            verbose_name_plural="Test Models",
            app_label="test_app",
        ):
            name: str

        assert Model._meta.db_table == "test_table"
        assert Model._meta.verbose_name == "Test Model"
        assert Model._meta.verbose_name_plural == "Test Models"

    def test_boolean_options(self):
        """Test boolean-type options."""

        class Model(TypedModel, abstract=True, managed=False):
            name: str

            class Meta:
                app_label = "test_app"

        # Note: abstract is handled specially by Django, but should be set
        assert Model._meta.managed is False

    def test_list_options(self):
        """Test list-type options."""

        class Model(TypedModel, ordering=["name", "-created"], default_permissions=["add", "change", "view", "delete"]):
            name: str
            created: models.DateTimeField

            class Meta:
                app_label = "test_app"

        assert Model._meta.ordering == ["name", "-created"]
        assert Model._meta.default_permissions == ["add", "change", "view", "delete"]


class TestClassKwargsEdgeCases:
    """Test edge cases and error conditions."""

    def test_empty_kwargs(self):
        """Test that empty kwargs work fine."""

        class SimpleModel(TypedModel):
            name: str

            class Meta:
                app_label = "test_app"

        assert SimpleModel._meta.app_label == "test_app"
        # Should not have db_table since no kwargs were provided
        assert getattr(SimpleModel._meta, "db_table", None) is None

    def test_none_values(self):
        """Test that None values are handled correctly."""

        class Model(TypedModel, db_table=None, ordering=None, verbose_name=None):
            name: str

            class Meta:
                app_label = "test_app"

        assert Model._meta.db_table is None
        assert Model._meta.ordering is None
        assert Model._meta.verbose_name is None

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

    def test_class_kwargs_with_phase6_features(self):
        """Test that class kwargs work with Phase 6 features."""

        class Item(TypedModel, db_table="items", ordering=["name"]):
            name: str = Char(max_length=100, default="")  # Phase 6.2: empty string default
            """Item name."""

            class Meta:
                app_label = "test_app"

        assert Item._meta.db_table == "items"
        assert Item._meta.ordering == ["name"]

        # Verify Phase 6 features still work
        name_field = Item._meta.get_field("name")
        assert name_field.blank is True  # From empty string default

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
