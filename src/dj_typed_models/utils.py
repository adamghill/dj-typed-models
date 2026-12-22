import copy
import datetime
import functools
import types
import typing
from decimal import Decimal
from enum import Enum
from uuid import UUID

from django.db import models
from django.utils.functional import Promise

from dj_typed_models.errors import TypedModelError

_UNSET_TO = "__unset__"

# Mapping from Django field classes to expected Python annotation types
_FIELD_TO_PYTYPES: dict[type[models.Field], tuple[type, ...]] = {
    models.CharField: (str,),
    models.TextField: (str,),
    models.EmailField: (str,),
    models.URLField: (str,),
    models.SlugField: (str,),
    models.GenericIPAddressField: (str,),
    models.IntegerField: (int,),
    models.BigIntegerField: (int,),
    models.SmallIntegerField: (int,),
    models.PositiveIntegerField: (int,),
    models.PositiveSmallIntegerField: (int,),
    models.PositiveBigIntegerField: (int,),
    models.BooleanField: (bool,),
    models.FloatField: (float,),
    models.DecimalField: (Decimal,),
    models.DateTimeField: (datetime.datetime,),
    models.DateField: (datetime.date,),
    models.TimeField: (datetime.time,),
    models.DurationField: (datetime.timedelta,),
    models.UUIDField: (UUID,),
    models.BinaryField: (bytes,),
    models.JSONField: (
        dict,
        list,  # TODO: JSONField can be used for lists, if it is explicitly set
    ),
}


# Other types that are safe to use as a default for an annotation
_COMPATIBLE_DEFAULTS: dict[type, tuple[type, ...]] = {
    str: (Promise,),
    float: (int,),
    Decimal: (int, float),
}


def get_django_field(annotation: typing.Any, **field_kwargs: typing.Any) -> models.Field:
    """Maps Python type hints to Django model fields."""

    # Handle Optional[T] or T | None
    origin = typing.get_origin(annotation)
    args = typing.get_args(annotation)

    field_kwargs: dict[str, typing.Any] = {}

    if (
        origin in (typing.Union, getattr(types, "UnionType", None))
        or (
            hasattr(typing, "_UnionGenericAlias")
            and isinstance(annotation, typing._UnionGenericAlias)
        )
    ) and (type(None) in args or getattr(types, "NoneType", type(None)) in args):
        # Strip None from args to find the actual type
        none_types = (type(None), getattr(types, "NoneType", type(None)))
        remaining_args = [arg for arg in args if arg not in none_types]

        if remaining_args:
            annotation = remaining_args[0]
            # Recompute origin and args for the new annotation
            origin = typing.get_origin(annotation)
            args = typing.get_args(annotation)

        # For Union with None, ALWAYS set null=True (| None means optional)
        field_kwargs["null"] = True
        # For blank: default to False unless explicitly True
        field_kwargs["blank"] = False

    # Support for standard django fields as type hints
    if isinstance(annotation, type) and issubclass(annotation, models.Field):
        return annotation(**field_kwargs)
    elif isinstance(annotation, models.Field):
        # Note: if an instantiated field is provided, we return it as is.
        # It's up to the user to configure null/blank on the instance itself.
        return annotation

    # A model that isn't defined yet
    if isinstance(annotation, typing.ForwardRef):
        return models.ForeignKey(
            annotation.__forward_arg__, on_delete=models.CASCADE, **field_kwargs
        )
    elif origin is list and args and isinstance(args[0], typing.ForwardRef):
        return models.ManyToManyField(args[0].__forward_arg__)

    # Check if this is a known type we can handle
    known_types = {
        str,
        int,
        float,
        bool,
        Decimal,
        datetime.datetime,
        datetime.date,
        datetime.time,
        datetime.timedelta,
        UUID,
        bytes,
        dict,
    }

    # Unwrap Optional/Union to get the actual type
    actual_type = annotation

    if origin in (typing.Union, getattr(types, "UnionType", None)):
        none_types = (type(None), getattr(types, "NoneType", type(None)))
        remaining = [arg for arg in args if arg not in none_types]
        if remaining:
            actual_type = remaining[0]

    # Check if the type is known
    if (
        isinstance(actual_type, type)
        and actual_type not in known_types
        and not issubclass(actual_type, models.Model)
    ):  # assume that a Model subclass is a ForeignKey
        raise TypedModelError(
            f"Unknown annotation type '{actual_type.__name__}' in strict mode. "
            f"Supported types: {', '.join(sorted(t.__name__ for t in known_types))}",
            model_name="<unknown>",
            field_name="<unknown>",
            annotation=annotation,
            value=None,
        )

    # Map Python types to Django fields
    if annotation is str:
        return models.CharField(max_length=255, **field_kwargs)
    elif annotation is int:
        return models.IntegerField(**field_kwargs)
    elif annotation is float:
        return models.FloatField(**field_kwargs)
    elif annotation is bool:
        return models.BooleanField(**field_kwargs)
    elif annotation is datetime.datetime:
        return models.DateTimeField(**field_kwargs)
    elif annotation is datetime.date:
        return models.DateField(**field_kwargs)
    elif annotation is datetime.time:
        return models.TimeField(**field_kwargs)
    elif annotation is datetime.timedelta:
        return models.DurationField(**field_kwargs)
    elif annotation is Decimal:
        return models.DecimalField(max_digits=10, decimal_places=2, **field_kwargs)
    elif annotation is UUID:
        return models.UUIDField(**field_kwargs)
    elif annotation is bytes:
        return models.BinaryField(**field_kwargs)
    elif annotation is dict or (origin and origin is dict):  # Support typing.Dict
        return models.JSONField(**field_kwargs)
    elif origin and origin is list and args and not issubclass(args[0], models.Model):
        raise TypedModelError(
            f"Cannot determine Django field type for annotation '{annotation}'. "
            f"List args must be a Django Model class, not {args[0]}. ",
            model_name="<unknown>",
            field_name="<unknown>",
            annotation=annotation,
            value=None,
        )
    elif isinstance(annotation, type) and issubclass(annotation, Enum):
        str_values = [v for v in (choice.value for choice in annotation) if isinstance(v, str)]
        max_len = max((len(v) for v in str_values), default=255)
        return models.CharField(
            max_length=max_len,
            choices=[(choice.value, choice.name) for choice in annotation],
            **field_kwargs,
        )

    # Auto-infer ForeignKey when annotation is a Model subclass
    elif isinstance(annotation, type) and issubclass(annotation, models.Model):
        return models.ForeignKey(annotation, on_delete=models.CASCADE, **field_kwargs)

    # Auto-infer ManyToManyField when annotation is list[SomeModel]
    elif origin is list:
        list_args = typing.get_args(annotation)
        if list_args and isinstance(list_args[0], type) and issubclass(list_args[0], models.Model):
            return models.ManyToManyField(list_args[0])

    # No fallback for unknown types - always raise an error
    raise TypedModelError(
        f"Cannot determine Django field type for annotation '{annotation}'. "
        f"Add explicit field assignment or use a supported type. "
        f"Supported types include: str, int, float, bool, datetime, date, time, "
        f"decimal.Decimal, uuid.UUID, bytes, dict, list, and Django Model classes.",
        model_name="<unknown>",
        field_name="<unknown>",
        annotation=annotation,
        value=None,
    )


def _validate_field_annotation_match(
    field: models.Field,
    annotation: typing.Any,
    model_name: str,
    field_name: str,
) -> None:
    """Validate that a Django field matches its type annotation."""

    # Validate relationship fields have Model annotations
    if isinstance(field, models.ForeignKey | models.OneToOneField | models.ManyToManyField):
        # First check if we have an __unset__ target that needs resolution
        if getattr(field.remote_field, "model", None) == _UNSET_TO:
            target = _extract_relation_target(annotation)
            if target is None:
                # Could not resolve target from annotation
                field_type_name = type(field).__name__
                raise TypedModelError(
                    f"{field_type_name} '{model_name}.{field_name}' could not infer target model "
                    f"from annotation '{annotation}'. Pass an explicit model to "
                    f"{field_type_name}(Model, ...) or use a proper Model annotation.",
                    model_name=model_name,
                    field_name=field_name,
                    annotation=annotation,
                    value=field,
                )

        # Now validate the annotation structure for relationship fields
        target = _extract_relation_target(annotation)

        if target is None:
            # Try to get a more descriptive error
            origin = typing.get_origin(annotation)
            args = typing.get_args(annotation)
            if isinstance(field, models.ManyToManyField):
                if origin is not list or not args:
                    raise TypedModelError(
                        f"Field '{model_name}.{field_name}' is a ManyToManyField but "
                        f"annotation '{annotation}' must be list[Model]. "
                        f"Example: tags: list[Tag] = ManyToMany(...)",
                        model_name=model_name,
                        field_name=field_name,
                        annotation=annotation,
                        value=field,
                    )
                else:
                    raise TypedModelError(
                        f"Field '{model_name}.{field_name}' is a ManyToManyField but "
                        f"annotation list[{args[0].__name__}] is not a Model subclass. "
                        f"Expected a Django Model class inside the list.",
                        model_name=model_name,
                        field_name=field_name,
                        annotation=annotation,
                        value=field,
                    )
            else:
                # ForeignKey or OneToOneField
                raise TypedModelError(
                    f"Field '{model_name}.{field_name}' is a {type(field).__name__} but "
                    f"annotation '{annotation}' is not a Model subclass. "
                    f"Expected a Django Model class (or Model | None for nullable relationships).",
                    model_name=model_name,
                    field_name=field_name,
                    annotation=annotation,
                    value=field,
                )
        return

    # Skip validation if annotation is a Django field class
    if isinstance(annotation, type) and issubclass(annotation, models.Field):
        return  # Django field class annotations are valid

    # Get expected types for this field class
    expected_types = _FIELD_TO_PYTYPES.get(type(field))

    if not expected_types:
        return  # Unknown field type, skip validation

    # Unwrap Optional/Union to get the actual type
    origin = typing.get_origin(annotation)
    args = typing.get_args(annotation)
    none_types = (type(None), getattr(types, "NoneType", type(None)))

    actual_type = annotation

    if origin in (typing.Union, getattr(types, "UnionType", None)):
        # Remove None from Union to get the actual type
        remaining = [arg for arg in args if arg not in none_types]
        if remaining:
            actual_type = remaining[0]

    # Check if the actual type matches expected types
    if actual_type not in expected_types:
        # Always raise an error for type mismatches
        expected_names = " or ".join(t.__name__ for t in expected_types)
        raise TypedModelError(
            f"Field '{model_name}.{field_name}' annotation '{getattr(actual_type, '__name__', actual_type)}' "
            f"is incompatible with field type '{type(field).__name__}'. "
            f"Expected one of: {expected_names}",
            model_name=model_name,
            field_name=field_name,
            annotation=actual_type,
            value=field,
        )


def _validate_default_value(
    field: models.Field,
    annotation: typing.Any,
    model_name: str,
    field_name: str,
) -> None:
    """Validate that default value matches the field annotation."""

    default_value = field.default

    # Relationship defaults are primary keys, and Django field annotations don't have a Python type
    if (
        field.is_relation
        or isinstance(annotation, models.Field)
        or (isinstance(annotation, type) and issubclass(annotation, models.Field))
    ):
        return

    # Skip validation for callables (common pattern for dynamic defaults)
    if callable(default_value):
        return

    # Get the expected type from annotation
    expected_type = annotation
    origin = typing.get_origin(annotation)
    args = typing.get_args(annotation)
    none_types = (type(None), getattr(types, "NoneType", type(None)))

    # Unwrap Optional/Union to get the actual type
    if origin in (typing.Union, getattr(types, "UnionType", None)):
        # For Optional[T], allow None or T
        if any(arg in none_types for arg in args):
            # It's Optional[T], None is always allowed
            if default_value is None:
                return
            # Find the non-None type and validate against it
            remaining = [arg for arg in args if arg not in none_types]
            if remaining:
                expected_type = remaining[0]
            else:
                return  # Just None type, nothing to validate
        else:
            # Regular Union, check against any of the types
            if not isinstance(default_value, args):
                type_names = " or ".join(t.__name__ for t in args)
                raise TypedModelError(
                    f"Field '{model_name}.{field_name}' default value {default_value!r} "
                    f"is not compatible with annotation {annotation}. "
                    f"Expected one of: {type_names}",
                    model_name=model_name,
                    field_name=field_name,
                    annotation=annotation,
                    value=default_value,
                )
            return

    # For list[T] annotations (ManyToMany), skip validation since defaults are rare
    if origin is list:
        return

    # Unwrap generics, e.g. dict[str, int]
    expected_type = typing.get_origin(expected_type) or expected_type

    if not isinstance(expected_type, type):
        return

    # Check if the default value matches the expected type
    if not isinstance(default_value, (expected_type, *_COMPATIBLE_DEFAULTS.get(expected_type, ()))):
        raise TypedModelError(
            f"Field '{model_name}.{field_name}' default value {default_value!r} "
            f"is not compatible with annotation {annotation}. "
            f"Expected type: {expected_type.__name__}",
            model_name=model_name,
            field_name=field_name,
            annotation=annotation,
            value=default_value,
        )


def _replace_mutable_default(field: models.Field) -> None:
    """Give each model instance its own copy of a mutable default. The replacement can be used in migrations."""

    default_value = field.default

    if isinstance(default_value, dict | list | set):
        field.default = (
            functools.partial(copy.deepcopy, default_value)
            if default_value
            else type(default_value)
        )


def _extract_relation_target(annotation: typing.Any) -> type[models.Model] | str | None:
    """Extract the Model class from an annotation for relationship fields.

    Handles: Model, Model | None, list[Model]
    """

    none_types = (type(None), getattr(types, "NoneType", type(None)))
    origin = typing.get_origin(annotation)
    args = typing.get_args(annotation)

    # Unwrap Union/Optional
    if origin in (typing.Union, getattr(types, "UnionType", None)):
        remaining = [a for a in args if a not in none_types]
        if remaining:
            annotation = remaining[0]
            origin = typing.get_origin(annotation)
            args = typing.get_args(annotation)

    # Unwrap list[Model] for ManyToMany
    if origin is list and args:
        annotation = args[0]

    if isinstance(annotation, type) and issubclass(annotation, models.Model):
        return annotation

    # Not defined yet, so let Django resolve it lazily
    if isinstance(annotation, typing.ForwardRef):
        return annotation.__forward_arg__

    return None


def process_annotations(
    attrs: dict[str, typing.Any],
    annotations: dict[str, typing.Any],
    *,
    model_name: str = "<unknown>",
) -> None:
    """Convert type annotations to Django model fields."""

    for name, annotation in annotations.items():
        # Skip special attributes
        if name.startswith("_"):
            continue

        # Check if field already exists (explicitly defined Django field)
        if name in attrs and isinstance(attrs[name], models.Field):
            value = attrs[name]
            none_types = (type(None), getattr(types, "NoneType", type(None)))
            ann_origin = typing.get_origin(annotation)
            ann_args = typing.get_args(annotation)
            is_nullable_annotation = ann_origin in (
                typing.Union,
                getattr(types, "UnionType", None),
            ) and any(a in none_types for a in ann_args)

            # Validate annotation matches field type (Phase 1.1)
            _validate_field_annotation_match(value, annotation, model_name, name)

            # Phase 6.2: Empty string defaults imply blank=True for existing fields
            # Only set blank=True if blank wasn't explicitly set by the user
            if (
                hasattr(value, "default")
                and value.default == ""
                and isinstance(
                    value,
                    models.CharField
                    | models.TextField
                    | models.EmailField
                    | models.URLField
                    | models.SlugField,
                )
                and not getattr(value, "_blank_explicitly_set", False)
            ):
                value.blank = True

            if isinstance(value, models.ManyToManyField | models.ForeignKey | models.OneToOneField):
                # Patch in the target model from annotation when __unset__
                if getattr(value.remote_field, "model", None) == _UNSET_TO:
                    target = _extract_relation_target(annotation)
                    if target is not None:
                        value.remote_field.model = target

                        if (
                            target == "self"
                            and isinstance(value, models.ManyToManyField)
                            and not getattr(value, "_symmetrical_explicitly_set", False)
                        ):
                            # Django sets this in the constructor, before the target is known
                            value.remote_field.symmetrical = True
                    else:
                        # Couldn't resolve target - raise clear error
                        field_type_name = type(value).__name__
                        raise TypedModelError(
                            f"{field_type_name} '{model_name}.{name}' could not infer target model "
                            f"from annotation '{annotation}'. Pass an explicit model to "
                            f"{field_type_name}(Model, ...) or use a proper Model annotation.",
                            model_name=model_name,
                            field_name=name,
                            annotation=annotation,
                            value=value,
                        )
                # Propagate null=True from | None for FK/O2O
                if (
                    isinstance(value, models.ForeignKey | models.OneToOneField)
                    and is_nullable_annotation
                ):
                    if getattr(value, "_null_explicitly_set", False) and not value.null:
                        raise TypedModelError(
                            f"Field '{model_name}.{name}' has null=False but annotation '{annotation}' "
                            f"includes None. Either remove '| None' from the annotation or set null=True.",
                            model_name=model_name,
                            field_name=name,
                            annotation=annotation,
                            value=value,
                        )
                    value.null = True
            elif is_nullable_annotation:
                # Propagate null=True from | None onto scalar fields
                if getattr(value, "_null_explicitly_set", False) and not value.null:
                    raise TypedModelError(
                        f"Field '{model_name}.{name}' has null=False but annotation '{annotation}' "
                        f"includes None. Either remove '| None' from the annotation or set null=True.",
                        model_name=model_name,
                        field_name=name,
                        annotation=annotation,
                        value=value,
                    )
                value.null = True

            # Phase 1.5: Validate default value matches annotation
            if value.default is not models.NOT_PROVIDED:
                _validate_default_value(value, annotation, model_name, name)
                _replace_mutable_default(value)

            # Handle docstring as help_text for existing fields
            if f"__{name}_docstring__" in attrs:
                value.help_text = attrs.pop(f"__{name}_docstring__")

            continue

        value = attrs.get(name)

        # Check if there's a default value in attrs (plain Python literal)
        field_kwargs: dict[str, typing.Any] = {}
        if value is not None and not isinstance(value, models.Field):
            field_kwargs["default"] = value

        # Create Django field from annotation
        django_field = get_django_field(annotation)

        # Apply default value if it exists
        if "default" in field_kwargs:
            django_field.default = field_kwargs["default"]
            _validate_default_value(django_field, annotation, model_name, name)
            _replace_mutable_default(django_field)

        # Phase 6.2: Empty string defaults imply blank=True for string fields
        default_value = field_kwargs.get("default", getattr(django_field, "default", None))
        if default_value == "" and isinstance(
            django_field,
            models.CharField
            | models.TextField
            | models.EmailField
            | models.URLField
            | models.SlugField,
        ):
            # Empty string default should always set blank=True
            django_field.blank = True

        # Handle docstring as help_text
        if f"__{name}_docstring__" in attrs:
            django_field.help_text = attrs.pop(f"__{name}_docstring__")

        attrs[name] = django_field


def convert_unannotated_fields(
    attrs: dict[str, typing.Any], annotations: dict[str, typing.Any]
) -> None:
    """Convert unannotated field assignments to annotations."""

    for name, value in attrs.items():
        # Skip special attributes and methods
        if name.startswith("_") or callable(value):
            continue

        # Skip if already annotated
        if name in annotations:
            continue

        # If it's a Django field instance, add annotation based on field type
        if isinstance(value, models.Field):
            # Try to infer the Python type from the Django field type
            if isinstance(value, models.CharField):
                annotations[name] = str
            elif isinstance(value, models.IntegerField):
                annotations[name] = int
            elif isinstance(value, models.FloatField):
                annotations[name] = float
            elif isinstance(value, models.BooleanField):
                annotations[name] = bool
            elif isinstance(value, models.DecimalField):
                annotations[name] = Decimal
            elif isinstance(value, models.DateTimeField):
                annotations[name] = datetime.datetime
            elif isinstance(value, models.DateField):
                annotations[name] = datetime.date
            elif isinstance(value, models.TimeField):
                annotations[name] = datetime.time
            elif isinstance(value, models.DurationField):
                annotations[name] = datetime.timedelta
            elif isinstance(value, models.UUIDField):
                annotations[name] = UUID
            elif isinstance(value, models.BinaryField):
                annotations[name] = bytes
            elif isinstance(value, models.JSONField):
                annotations[name] = dict
            else:
                known_types = {
                    str,
                    int,
                    float,
                    bool,
                    Decimal,
                    datetime.datetime,
                    datetime.date,
                    datetime.time,
                    datetime.timedelta,
                    UUID,
                    bytes,
                }
                field_type_name = type(value).__name__
                raise TypedModelError(
                    f"Unknown field type '{field_type_name}' in strict mode. "
                    f"Supported field types: {', '.join(sorted(t.__name__ for t in known_types))}",
                    model_name="<unknown>",
                    field_name=name,
                    annotation=None,
                    value=value,
                )
            # Default to str for unknown field types
            annotations[name] = str  # Fallback


def inject_meta_options(
    attrs: dict[str, typing.Any], kwargs: dict[str, typing.Any], bases: tuple[type, ...] = ()
) -> None:
    """Merge class kwargs into Meta. Options set directly on the class's own Meta win."""

    if not kwargs:
        # Leave Meta alone so that Django's own inheritance from abstract parents applies
        return

    meta = attrs.get("Meta")

    if meta is None:
        # Without its own Meta, a model uses the one it inherits
        parent_metas = [getattr(base, "Meta") for base in bases if hasattr(base, "Meta")]  # noqa: B009
        meta = type("Meta", tuple(parent_metas[:1]), {})
        attrs["Meta"] = meta

    for key, value in kwargs.items():
        if key not in vars(meta):
            setattr(meta, key, value)
