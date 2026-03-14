import typing

from django.db import models

from dj_typed_models.decorators import typed_model
from tests.utils import get_fields


def test_model_basic_fields():
    @typed_model
    class BasicModel:
        name: str
        age: int
        is_active: bool

        class Meta:
            app_label = "test_app"

    assert issubclass(BasicModel, models.Model)
    fields = get_fields(BasicModel)

    assert isinstance(fields["name"], models.CharField)
    assert fields["name"].max_length == 255  # default str to 255 max_length?
    assert isinstance(fields["age"], models.IntegerField)
    assert isinstance(fields["is_active"], models.BooleanField)


def test_model_help_text():
    @typed_model
    class HelpTextModel:
        bio: str
        """
        The bio
        """

        notes: str
        """
        The notes
        """

        class Meta:
            app_label = "test_app"

    fields = get_fields(HelpTextModel)

    assert fields["bio"].help_text == "The bio"
    assert fields["notes"].help_text == "The notes"


def test_model_modern_union_type() -> None:
    @typed_model
    class ModernModel:
        bio: str | None
        notes: typing.Optional[str]
        age: int | None

        class Meta:
            app_label = "test_app"

    print(issubclass(ModernModel, models.Model))  # Should be True
    print(ModernModel.__mro__)  # Should include Model in the chain

    fields = get_fields(ModernModel)

    assert isinstance(fields["bio"], models.CharField)
    assert fields["bio"].null is True
    assert fields["bio"].blank is False

    assert isinstance(fields["notes"], models.CharField)
    assert fields["notes"].null is True
    assert fields["notes"].blank is False

    assert isinstance(fields["age"], models.IntegerField)
    assert fields["age"].null is True
    assert fields["age"].blank is False


def test_model_complex_fields() -> None:
    @typed_model
    class ComplexModel:
        metadata: dict
        tags: list

        class Meta:
            app_label = "test_app"

    fields = get_fields(ComplexModel)

    assert isinstance(fields["metadata"], models.JSONField)

    # TODO: For Postgres, use ArrayField?
    assert isinstance(fields["tags"], models.JSONField)


def test_model_existing_attributes() -> None:
    @typed_model
    class AttrModel:
        name: str = "default"
        custom_field = models.EmailField()

        class Meta:
            app_label = "test_app"

    fields = get_fields(AttrModel)

    # name should be a CharField from annotation
    assert isinstance(fields["name"], models.CharField)

    # custom_field should remain an EmailField
    assert isinstance(fields["custom_field"], models.EmailField)

    # Methods should be preserved
    instance = AttrModel(name="test")
    assert instance.name == "test"


def test_model_meta_preserved() -> None:
    @typed_model
    class MetaModel:
        name: str

        class Meta:
            db_table = "custom_table"
            app_label = "test_app"

    assert MetaModel._meta.db_table == "custom_table"
    assert MetaModel._meta.app_label == "test_app"


def test_model_blank_true_with_explicit_default() -> None:
    @typed_model
    class BlankModel:
        bio: str | None = ""
        notes: str = ""

        class Meta:
            app_label = "test_app"

    fields = get_fields(BlankModel)

    assert isinstance(fields["bio"], models.CharField)
    assert fields["bio"].null is True
    assert fields["bio"].blank is True

    assert isinstance(fields["notes"], models.CharField)
    assert fields["notes"].null is False
    assert fields["notes"].blank is True


def test_annotated_django_fields() -> None:
    @typed_model
    class NormalFieldsModel:
        email: models.EmailField
        username: models.CharField = models.CharField(max_length=50)

        class Meta:
            app_label = "test_app"

    fields = get_fields(NormalFieldsModel)

    assert isinstance(fields["email"], models.EmailField)
    # The max_length of standard email field is 254
    assert fields["email"].max_length == 254

    assert isinstance(fields["username"], models.CharField)
    assert fields["username"].max_length == 50


def test_unannotated_django_fields() -> None:
    @typed_model
    class AssignmentModel:
        email = models.EmailField
        username = models.CharField(max_length=50)

        class Meta:
            app_label = "test_app"

    fields = get_fields(AssignmentModel)

    assert isinstance(fields["email"], models.EmailField)
    assert fields["email"].max_length == 254

    assert isinstance(fields["username"], models.CharField)
    assert fields["username"].max_length == 50
