"""Tests for Phase 6 DX features: docstrings as help_text and empty string defaults."""

from dj_typed_models import TypedModel
from dj_typed_models.fields import Char, Text
from dj_typed_models.models import _extract_field_docstrings


class TestDocstringsAsHelpText:
    """Test Phase 6.1: Docstrings as help_text."""

    def test_single_line_docstring(self):
        """Test that single-line docstrings become help_text."""

        class Person(TypedModel):
            name: str
            """The person's full name."""

            age: int
            """Age in years."""

            class Meta:
                app_label = "test_app"

        name_field = Person._meta.get_field("name")
        age_field = Person._meta.get_field("age")

        assert name_field.help_text == "The person's full name."
        assert age_field.help_text == "Age in years."

    def test_multi_line_docstring(self):
        """Test that multi-line docstrings are properly dedented and become help_text."""

        class Article(TypedModel):
            title: str
            """
            The article title.
            This should be catchy and informative.
            """

            content: str = Text()
            """
            The main content of the article.
            Can be multiple paragraphs with rich formatting.
            """

            class Meta:
                app_label = "test_app"

        title_field = Article._meta.get_field("title")
        content_field = Article._meta.get_field("content")

        assert title_field.help_text == "The article title.\nThis should be catchy and informative."
        assert (
            content_field.help_text
            == "The main content of the article.\nCan be multiple paragraphs with rich formatting."
        )

    def test_docstring_with_field_helper(self):
        """Test that docstrings work with field helpers."""

        class Product(TypedModel):
            name: str = Char(max_length=100)
            """Product name as shown to customers."""

            sku: str = Char(max_length=50, unique=True)
            """Internal SKU for inventory tracking."""

            class Meta:
                app_label = "test_app"

        name_field = Product._meta.get_field("name")
        sku_field = Product._meta.get_field("sku")

        assert name_field.help_text == "Product name as shown to customers."
        assert sku_field.help_text == "Internal SKU for inventory tracking."

    def test_no_docstring_no_help_text(self):
        """Test that fields without docstrings don't get help_text."""

        class SimpleModel(TypedModel):
            name: str
            age: int

            class Meta:
                app_label = "test_app"

        name_field = SimpleModel._meta.get_field("name")
        age_field = SimpleModel._meta.get_field("age")

        assert name_field.help_text is None
        assert age_field.help_text is None

    def test_docstring_extraction_silently_fails(self):
        """Test that docstring extraction doesn't crash when source is unavailable."""
        # This tests the fallback behavior for dynamically created classes
        attrs = {
            "__module__": "test_module",
            "__qualname__": "DynamicModel",
            "__annotations__": {"name": str},
        }

        # This should not raise an exception

        _extract_field_docstrings(attrs)

        # Should not have added any docstring attributes
        assert "__name_docstring__" not in attrs


class TestEmptyStringDefaults:
    """Test Phase 6.2: Empty string defaults imply blank=True."""

    def test_empty_string_default_sets_blank_true(self):
        """Test that empty string defaults set blank=True on string fields."""

        class Person(TypedModel):
            name: str = ""
            bio: str | None = ""
            notes: str = Text()

            class Meta:
                app_label = "test_app"

        name_field = Person._meta.get_field("name")
        bio_field = Person._meta.get_field("bio")
        notes_field = Person._meta.get_field("notes")

        assert name_field.blank is True
        assert bio_field.blank is True
        # notes field doesn't have empty string default, so blank should be False
        assert notes_field.blank is False

    def test_empty_string_default_with_explicit_blank(self):
        """Test that explicit blank=False overrides empty string default behavior."""

        class Product(TypedModel):
            name: str = Char(max_length=100, blank=False, default="")
            description: str = Char(max_length=500, blank=True, default="")

            class Meta:
                app_label = "test_app"

        name_field = Product._meta.get_field("name")
        description_field = Product._meta.get_field("description")

        # explicit blank=False should be preserved
        assert name_field.blank is False
        # explicit blank=True should remain True
        assert description_field.blank is True

    def test_non_empty_default_no_blank_change(self):
        """Test that non-empty defaults don't affect blank setting."""

        class Settings(TypedModel):
            site_name: str = "My Site"
            default_status: str = Char(max_length=20, default="active")

            class Meta:
                app_label = "test_app"

        site_name_field = Settings._meta.get_field("site_name")
        default_status_field = Settings._meta.get_field("default_status")

        # Should not have blank=True set
        assert site_name_field.blank is False
        assert default_status_field.blank is False

    def test_empty_string_only_applies_to_string_fields(self):
        """Test that empty string logic only applies to string field types."""

        class MixedModel(TypedModel):
            # String field - should get blank=True
            name: str = ""

            # Non-string fields - should not get blank=True
            count: int = 0
            price: float = 0.0
            active: bool = True

            class Meta:
                app_label = "test_app"

        name_field = MixedModel._meta.get_field("name")
        count_field = MixedModel._meta.get_field("count")
        price_field = MixedModel._meta.get_field("price")
        active_field = MixedModel._meta.get_field("active")

        assert name_field.blank is True
        # Non-string fields don't have blank attribute or it should be False
        assert not hasattr(count_field, "blank") or count_field.blank is False
        assert not hasattr(price_field, "blank") or price_field.blank is False
        assert not hasattr(active_field, "blank") or active_field.blank is False


class TestPhase6Integration:
    """Test integration of Phase 6 features together."""

    def test_docstring_and_empty_string_together(self):
        """Test that docstrings and empty string defaults work together."""

        class UserProfile(TypedModel):
            bio: str = ""
            """User's biography. Can be left blank."""

            website: str = ""
            """Personal website URL."""

            class Meta:
                app_label = "test_app"

        bio_field = UserProfile._meta.get_field("bio")
        website_field = UserProfile._meta.get_field("website")

        # Both features should work
        assert bio_field.blank is True
        assert bio_field.help_text == "User's biography. Can be left blank."

        assert website_field.blank is True
        assert website_field.help_text == "Personal website URL."

    def test_field_helper_docstring_and_empty_string(self):
        """Test field helpers with docstrings and empty string defaults."""

        class Article(TypedModel):
            title: str = Char(max_length=200, default="")
            """Article title for display."""

            subtitle: str = Char(max_length=300, blank=False, default="")
            """Subtitle shown below title."""

            class Meta:
                app_label = "test_app"

        title_field = Article._meta.get_field("title")
        subtitle_field = Article._meta.get_field("subtitle")

        # title: empty string default should set blank=True, plus help_text
        assert title_field.blank is True
        assert title_field.help_text == "Article title for display."

        # subtitle: explicit blank=False should be preserved, plus help_text
        assert subtitle_field.blank is False
        assert subtitle_field.help_text == "Subtitle shown below title."
