import datetime
import types
import typing
from decimal import Decimal
from enum import Enum
from uuid import UUID

from django.db import models

_UNSET_TO = "__unset__"


def get_django_field(annotation: typing.Any) -> models.Field:
    """Maps Python type hints to Django model fields."""

    # Handle Optional[T] or T | None
    origin = typing.get_origin(annotation)
    args = typing.get_args(annotation)

    field_kwargs: dict[str, typing.Any] = {}

    if origin in (typing.Union, getattr(types, "UnionType", None)) or (
        hasattr(typing, "_UnionGenericAlias") and isinstance(annotation, typing._UnionGenericAlias)
    ):
        if type(None) in args or getattr(types, "NoneType", type(None)) in args:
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
    elif annotation is Decimal:
        return models.DecimalField(max_digits=10, decimal_places=2, **field_kwargs)
    elif annotation is UUID:
        return models.UUIDField(**field_kwargs)
    elif annotation is bytes:
        return models.BinaryField(**field_kwargs)
    elif annotation is dict or annotation is list:
        return models.JSONField(**field_kwargs)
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

    # Fallback to CharField for unknown types
    return models.CharField(max_length=255, **field_kwargs)


def _extract_relation_target(annotation: typing.Any) -> type[models.Model] | None:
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
    return None


def process_annotations(attrs: dict[str, typing.Any], annotations: dict[str, typing.Any]) -> None:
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
            is_nullable_annotation = ann_origin in (typing.Union, getattr(types, "UnionType", None)) and any(
                a in none_types for a in ann_args
            )

            if isinstance(value, models.ManyToManyField | models.ForeignKey | models.OneToOneField):
                # Patch in the target model from annotation when __unset__
                if getattr(value.remote_field, "model", None) == _UNSET_TO:
                    target = _extract_relation_target(annotation)
                    if target is not None:
                        value.remote_field.model = target
                # Propagate null=True from | None for FK/O2O
                if isinstance(value, models.ForeignKey | models.OneToOneField) and is_nullable_annotation:
                    value.null = True
            elif is_nullable_annotation:
                # Propagate null=True from | None onto scalar fields
                value.null = True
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

        # Handle docstring as help_text
        if f"__{name}_docstring__" in attrs:
            django_field.help_text = attrs.pop(f"__{name}_docstring__")

        attrs[name] = django_field


def convert_unannotated_fields(attrs: dict[str, typing.Any], annotations: dict[str, typing.Any]) -> None:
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
            elif isinstance(value, models.DateTimeField):
                annotations[name] = datetime.datetime
            elif isinstance(value, models.DateField):
                annotations[name] = datetime.date
            elif isinstance(value, models.TimeField):
                annotations[name] = datetime.time
            elif isinstance(value, models.DecimalField):
                annotations[name] = Decimal
            elif isinstance(value, models.UUIDField):
                annotations[name] = UUID
            elif isinstance(value, models.BinaryField):
                annotations[name] = bytes
            elif isinstance(value, models.JSONField):
                annotations[name] = dict
            else:
                annotations[name] = str  # Fallback


def inject_meta_options(attrs: dict[str, typing.Any], kwargs: dict[str, typing.Any]) -> None:
    """Handle Meta class and app_label injection."""
    meta = attrs.get("Meta")

    if meta is None:
        # Create a basic Meta class if none exists
        meta = type("Meta", (), {})
        attrs["Meta"] = meta

    # Apply all kwargs to Meta, but do not override options already set on Meta
    for key, value in kwargs.items():
        if not hasattr(meta, key):
            setattr(meta, key, value)
