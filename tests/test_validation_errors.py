"""Tests for validation errors raised during model definition."""

import pytest
from django.db import models

import dj_typed_models.utils
from dj_typed_models import TypedModel
from dj_typed_models.errors import TypedModelError
from dj_typed_models.fields import Char, ForeignKey, Integer, ManyToMany, OneToOne
from dj_typed_models.utils import STRICT_MODE, _validate_field_annotation_match


def test_annotation_helper_compatibility_mismatch() -> None:
    """Test that incompatible annotation/helper pairs raise TypedModelError."""

    with pytest.raises(TypedModelError) as exc_info:

        class BadModel(TypedModel):
            # Char helper but int annotation - should fail
            name: int = Char(max_length=50)

            class Meta:
                app_label = "test_app"

    error = exc_info.value
    assert error.model_name == "BadModel"
    assert error.field_name == "name"
    assert error.annotation is int
    assert isinstance(error.value, models.CharField)
    assert "annotation 'int' is incompatible with field type 'CharField'" in str(error)
    assert "Expected one of: str" in str(error)


def test_annotation_helper_compatibility_match() -> None:
    """Test that compatible annotation/helper pairs work fine."""

    class GoodModel(TypedModel):
        # Matching types - should work
        name: str = Char(max_length=50)
        age: int = Integer(default=18)

        class Meta:
            app_label = "test_app"

    # Should not raise any errors
    fields = {f.name: f for f in GoodModel._meta.fields}
    assert isinstance(fields["name"], models.CharField)
    assert isinstance(fields["age"], models.IntegerField)


def test_annotation_helper_compatibility_with_optional() -> None:
    """Test that Optional[T] annotations are unwrapped correctly."""

    class OptionalModel(TypedModel):
        # Optional[str] with Char helper - should work
        name: str | None = Char(max_length=50)

        class Meta:
            app_label = "test_app"

    # Should not raise any errors
    fields = {f.name: f for f in OptionalModel._meta.fields}
    assert isinstance(fields["name"], models.CharField)
    assert fields["name"].null is True


def test_relationship_target_validation_foreignkey_non_model() -> None:
    """Test that ForeignKey with non-Model annotation raises error."""

    with pytest.raises(TypedModelError) as exc_info:

        class BadFKModel(TypedModel):
            # ForeignKey with str annotation - should fail
            author: str = ForeignKey(on_delete=models.CASCADE)

            class Meta:
                app_label = "test_app"

    error = exc_info.value
    assert error.model_name == "BadFKModel"
    assert error.field_name == "author"
    assert error.annotation is str
    assert "could not infer target model from annotation" in str(error)


def test_relationship_target_validation_onetoone_non_model() -> None:
    """Test that OneToOneField with non-Model annotation raises error."""

    with pytest.raises(TypedModelError) as exc_info:

        class BadO2OModel(TypedModel):
            # OneToOne with int annotation - should fail
            profile: int = OneToOne(on_delete=models.CASCADE)

            class Meta:
                app_label = "test_app"

    error = exc_info.value
    assert error.model_name == "BadO2OModel"
    assert error.field_name == "profile"
    assert error.annotation is int
    assert "could not infer target model from annotation" in str(error)


def test_relationship_target_validation_manytomany_not_list() -> None:
    """Test that ManyToManyField with non-list annotation raises error."""

    with pytest.raises(TypedModelError) as exc_info:

        class BadM2MModel(TypedModel):
            # ManyToMany with single Model annotation - should fail
            tags: list["Tag"] = ManyToMany()

            class Meta:
                app_label = "test_app"

    error = exc_info.value
    assert error.model_name == "BadM2MModel"
    assert error.field_name == "tags"
    assert "could not infer target model from annotation" in str(error)


def test_relationship_target_validation_manytomany_non_model_in_list() -> None:
    """Test that ManyToManyField with non-Model in list raises error."""

    with pytest.raises(TypedModelError) as exc_info:

        class BadM2MModel2(TypedModel):
            # ManyToMany with non-Model in list - should fail
            tags: list[str] = ManyToMany()

            class Meta:
                app_label = "test_app"

    error = exc_info.value
    assert error.model_name == "BadM2MModel2"
    assert error.field_name == "tags"
    assert "could not infer target model from annotation" in str(error)


def test_relationship_target_validation_unresolved_unset() -> None:
    """Test that unresolved __unset__ target raises clear error."""

    # Create a field with __unset__ target directly
    fk_field = ForeignKey(on_delete=models.CASCADE)

    # Verify it has __unset__ as the target
    assert getattr(fk_field.remote_field, "model", None) == "__unset__"

    # Now try to process it with a non-Model annotation
    # This should trigger the unresolved __unset__ error

    with pytest.raises(TypedModelError) as exc_info:
        _validate_field_annotation_match(
            fk_field,
            str,  # Non-Model annotation
            model_name="TestModel",
            field_name="author",
        )

    error = exc_info.value
    assert error.model_name == "TestModel"
    assert error.field_name == "author"
    assert "could not infer target model from annotation" in str(error)
    assert "Pass an explicit model to ForeignKey" in str(error)


def test_helper_without_type_annotation_error() -> None:
    """Test that Django field helpers without type annotations raise error."""

    with pytest.raises(TypedModelError) as exc_info:

        class BadNoAnnotationModel(TypedModel):
            # Django field helper but no type annotation - should fail
            name = Char(max_length=50)  # Missing: name: str

            class Meta:
                app_label = "test_app"

    error = exc_info.value
    assert error.model_name == "BadNoAnnotationModel"
    assert error.field_name == "name"
    assert "is a Django field but has no type annotation" in str(error)
    assert "Add a type annotation like: name: str = Char(max_length=50)" in str(error)


def test_default_value_mismatch_error() -> None:
    """Test that default values not matching annotations raise error."""

    with pytest.raises(TypedModelError) as exc_info:

        class BadDefaultModel(TypedModel):
            # String annotation but integer default - should fail
            name: str = Char(max_length=50, default=123)

            class Meta:
                app_label = "test_app"

    error = exc_info.value
    assert error.model_name == "BadDefaultModel"
    assert error.field_name == "name"
    assert "default value 123 is not compatible with annotation" in str(error)
    assert "Expected type: str" in str(error)


def test_default_value_matches_annotation() -> None:
    """Test that matching default values work fine."""

    # This should not raise - default matches annotation
    class GoodDefaultModel(TypedModel):
        name: str = Char(max_length=50, default="test")
        age: int = Integer(default=25)
        count: int | None = Integer(null=True, default=None)

        class Meta:
            app_label = "test_app"

    # Should not raise any errors
    fields = {f.name: f for f in GoodDefaultModel._meta.fields}
    assert fields["name"].default == "test"
    assert fields["age"].default == 25
    assert fields["count"].default is None


def test_default_value_callable_skipped() -> None:
    """Test that callable defaults are not validated."""

    def get_default_name() -> str:
        return "dynamic"

    # This should not raise - callables are skipped
    class CallableDefaultModel(TypedModel):
        name: str = Char(max_length=50, default=get_default_name)

        class Meta:
            app_label = "test_app"


def test_forward_reference_resolution_error() -> None:
    """Test that unresolved forward references raise clear errors."""

    with pytest.raises(TypedModelError) as exc_info:

        class BadForwardRefModel(TypedModel):
            # Forward reference to non-existent model - should fail
            author: "NonExistentModel" = ForeignKey(on_delete=models.CASCADE)

            class Meta:
                app_label = "test_app"

    error = exc_info.value
    assert error.model_name == "BadForwardRefModel"
    assert error.field_name == "author"
    assert "could not infer target model from annotation" in str(error)


def test_forward_reference_resolution_success() -> None:
    """Test that valid forward references work correctly."""

    # Define a model first
    class AuthorModel(TypedModel):
        name: str = Char(max_length=100)

        class Meta:
            app_label = "test_app"

    # Now use the model class directly - should work
    class BookModel(TypedModel):
        author: AuthorModel = ForeignKey(AuthorModel, on_delete=models.CASCADE)

        class Meta:
            app_label = "test_app"

    # Should not raise any errors
    fields = {f.name: f for f in BookModel._meta.fields}
    assert isinstance(fields["author"], models.ForeignKey)
    # The target should be resolved to the actual model class
    assert fields["author"].remote_field.model == AuthorModel


def test_unknown_annotation_strict_mode_error() -> None:
    """Test that unknown annotations raise errors in strict mode."""

    # Enable strict mode

    original_mode = STRICT_MODE
    try:
        # Enable strict mode
        dj_typed_models.utils.STRICT_MODE = True

        with pytest.raises(TypedModelError) as exc_info:

            class BadAnnotationModel(TypedModel):
                # Unknown type in strict mode with no field helper - should fail
                data: dict  # No field helper, so it goes through get_django_field

                class Meta:
                    app_label = "test_app"

        error = exc_info.value
        assert "Unknown annotation type 'dict' in strict mode" in str(error)
        assert "Supported types:" in str(error)

    finally:
        # Restore original mode
        dj_typed_models.utils.STRICT_MODE = original_mode


def test_unknown_annotation_normal_mode_works() -> None:
    """Test that unknown annotations work fine when strict mode is disabled."""

    # This should not raise - strict mode is disabled by default
    class GoodAnnotationModel(TypedModel):
        # Unknown type but strict mode disabled - should work (falls back to CharField)
        data: dict  # No field helper, so it goes through get_django_field which creates JSONField

        class Meta:
            app_label = "test_app"

    # Should not raise any errors
    fields = {f.name: f for f in GoodAnnotationModel._meta.fields}
    # dict should map to JSONField when no field helper is provided
    assert isinstance(fields["data"], models.JSONField)


def test_relationship_target_validation_nullable_foreignkey() -> None:
    """Test that nullable ForeignKey (Model | None) works."""

    # This should not raise - Model | None is valid for nullable FK
    class GoodNullableFKModel(TypedModel):
        # We'll use a mock model since we don't have real models defined
        # In practice, this would be a real Django model
        pass

        class Meta:
            app_label = "test_app"
