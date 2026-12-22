"""Tests for docstrings as help_text feature."""

from dj_typed_models import TypedModel
from dj_typed_models.fields import Char, Text
from dj_typed_models.models import _extract_field_docstrings


def test_single_line_docstring_becomes_help_text():
    """Single-line docstrings become help_text."""

    class DocstringPerson(TypedModel):
        name: str
        """The person's full name."""

        age: int
        """Age in years."""

        class Meta:
            app_label = "test_app"

    name_field = DocstringPerson._meta.get_field("name")
    age_field = DocstringPerson._meta.get_field("age")

    assert name_field.help_text == "The person's full name."
    assert age_field.help_text == "Age in years."


def test_multi_line_docstring_becomes_help_text():
    """Multi-line docstrings are properly dedented and become help_text."""

    class DocstringArticle(TypedModel):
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

    title_field = DocstringArticle._meta.get_field("title")
    content_field = DocstringArticle._meta.get_field("content")

    assert title_field.help_text == "The article title.\nThis should be catchy and informative."
    assert (
        content_field.help_text
        == "The main content of the article.\nCan be multiple paragraphs with rich formatting."
    )


def test_docstring_with_field_helper():
    """Docstrings work with field helpers."""

    class DocstringProduct(TypedModel):
        name: str = Char(max_length=100)
        """Product name as shown to customers."""

        sku: str = Char(max_length=50, unique=True)
        """Internal SKU for inventory tracking."""

        class Meta:
            app_label = "test_app"

    name_field = DocstringProduct._meta.get_field("name")
    sku_field = DocstringProduct._meta.get_field("sku")

    assert name_field.help_text == "Product name as shown to customers."
    assert sku_field.help_text == "Internal SKU for inventory tracking."


def test_no_docstring_means_empty_help_text():
    """Fields without docstrings have empty help_text."""

    class NoDocstringModel(TypedModel):
        name: str
        age: int

        class Meta:
            app_label = "test_app"

    name_field = NoDocstringModel._meta.get_field("name")
    age_field = NoDocstringModel._meta.get_field("age")

    # Django's default help_text is empty string, not None
    assert name_field.help_text == ""
    assert age_field.help_text == ""


def test_docstring_extraction_silently_fails():
    """Docstring extraction doesn't crash when source is unavailable."""
    attrs = {
        "__module__": "test_module",
        "__qualname__": "DynamicModel",
        "__annotations__": {"name": str},
    }

    _extract_field_docstrings(attrs)

    assert "__name_docstring__" not in attrs


def test_docstring_with_duplicate_class_names():
    """Classes with the same name each use their own docstrings."""

    def define_first():
        class DuplicateNameModel(TypedModel, app_label="first_app"):
            name: str
            """First."""

        return DuplicateNameModel

    def define_second():
        class DuplicateNameModel(TypedModel, app_label="second_app"):
            name: str
            """Second."""

        return DuplicateNameModel

    assert define_first()._meta.get_field("name").help_text == "First."
    assert define_second()._meta.get_field("name").help_text == "Second."


def test_docstring_with_redefined_class():
    """A redefined class uses the docstring from the definition being executed."""

    class RedefinedModel(TypedModel, app_label="first_app"):
        name: str
        """First."""

    first = RedefinedModel

    class RedefinedModel(TypedModel, app_label="second_app"):
        name: str
        """Second."""

    assert first._meta.get_field("name").help_text == "First."
    assert RedefinedModel._meta.get_field("name").help_text == "Second."
