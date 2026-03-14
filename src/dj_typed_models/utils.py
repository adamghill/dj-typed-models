import ast
import inspect
import textwrap
import types
import typing
from datetime import date, datetime, time
from decimal import Decimal
from enum import Enum
from uuid import UUID

from django.db import models

from dj_typed_models.fields import FieldParams


def get_django_field(name: str, annotation: typing.Any) -> models.Field:
    """Maps Python type hints to Django model fields."""

    # Handle Optional[T] or T | None
    origin = typing.get_origin(annotation)
    args = typing.get_args(annotation)

    field_kwargs: dict[str, typing.Any] = {}
    explicit_kwargs: set[str] = set()

    def extract_field_params(anno: typing.Any) -> typing.Any:
        """Extracts FieldParams from an Annotated type and updates kwargs."""
        if typing.get_origin(anno) is typing.Annotated:
            anno_args = typing.get_args(anno)
            base = anno_args[0]
            for arg in anno_args[1:]:
                if FieldParams is not None and isinstance(arg, FieldParams):
                    field_kwargs.update(arg.kwargs)
                    explicit_kwargs.update(arg.kwargs.keys())
            return base
        return anno

    annotation = extract_field_params(annotation)
    origin = typing.get_origin(annotation)
    args = typing.get_args(annotation)

    if origin in (typing.Union, getattr(types, "UnionType", None)) or (
        hasattr(typing, "_UnionGenericAlias") and isinstance(annotation, typing._UnionGenericAlias)
    ):
        if type(None) in args or getattr(types, "NoneType", type(None)) in args:
            if "null" not in explicit_kwargs:
                field_kwargs["null"] = True
            if "blank" not in explicit_kwargs:
                field_kwargs["blank"] = False
            # Strip None from args to find the actual type
            none_types = (type(None), getattr(types, "NoneType", type(None)))
            remaining_args = [arg for arg in args if arg not in none_types]
            if remaining_args:
                annotation = remaining_args[0]
                # Re-extract in case the inner type is Annotated (e.g., Union[Annotated[str], None])
                annotation = extract_field_params(annotation)
            else:
                annotation = str  # Fallback for Union[None] though unlikely

    # Support for standard django fields as type hints
    if isinstance(annotation, type) and issubclass(annotation, models.Field):
        return annotation(**field_kwargs)
    elif isinstance(annotation, models.Field):
        # Note: if an instantiated field is provided, we return it as is.
        # It's up to the user to configure null/blank on the instance itself.
        return annotation

    if annotation is str:
        max_length = field_kwargs.pop("max_length", 255)
        return models.CharField(max_length=max_length, **field_kwargs)
    elif annotation is int:
        return models.IntegerField(**field_kwargs)
    elif annotation is bool:
        return models.BooleanField(**field_kwargs)
    elif annotation is float:
        return models.FloatField(**field_kwargs)
    elif annotation is datetime:
        return models.DateTimeField(**field_kwargs)
    elif annotation is date:
        return models.DateField(**field_kwargs)
    elif annotation is time:
        return models.TimeField(**field_kwargs)
    elif annotation is Decimal:
        max_digits = field_kwargs.pop("max_digits", 10)
        decimal_places = field_kwargs.pop("decimal_places", 2)
        return models.DecimalField(max_digits=max_digits, decimal_places=decimal_places, **field_kwargs)
    elif annotation is UUID:
        return models.UUIDField(**field_kwargs)
    elif annotation is bytes:
        return models.BinaryField(**field_kwargs)
    elif annotation is dict or origin is dict:
        return models.JSONField(**field_kwargs)
    elif annotation is list or origin is list:
        # TODO: For Postgres, use ArrayField?
        return models.JSONField(**field_kwargs)
    elif isinstance(annotation, type) and issubclass(annotation, Enum):
        if "choices" not in field_kwargs:
            field_kwargs["choices"] = [(choice.value, choice.name) for choice in annotation]
        if "max_length" not in field_kwargs:
            # If it's a string enum, calculate max_length
            if all(isinstance(choice.value, str) for choice in annotation):
                field_kwargs["max_length"] = max(len(str(choice.value)) for choice in annotation)
            else:
                field_kwargs["max_length"] = 255
        return models.CharField(**field_kwargs)

    # Default to CharField if unknown
    # Pop known but incompatible kwargs if it's a CharField fallback
    field_kwargs.pop("max_digits", None)
    field_kwargs.pop("decimal_places", None)
    return models.CharField(max_length=field_kwargs.pop("max_length", 255), **field_kwargs)


def is_type_hint(val: typing.Any) -> bool:
    """Checks if a value is a type hint."""
    if isinstance(val, type):
        return True
    if typing.get_origin(val) is not None:
        return True
    if hasattr(typing, "_UnionGenericAlias") and isinstance(val, getattr(typing, "_UnionGenericAlias")):
        return True
    if hasattr(types, "UnionType") and isinstance(val, getattr(types, "UnionType", type(None))):
        return True
    return False


def extract_field_docstrings(cls: type) -> dict[str, str]:
    """Extracts field docstrings from a class."""
    try:
        source = inspect.getsource(cls)
        source = textwrap.dedent(source)
        tree = ast.parse(source)
    except (TypeError, OSError, SyntaxError):
        return {}

    docstrings = {}
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == cls.__name__:
            for i, stmt in enumerate(node.body):
                if isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
                    if i + 1 < len(node.body):
                        next_stmt = node.body[i + 1]
                        if (
                            isinstance(next_stmt, ast.Expr)
                            and isinstance(next_stmt.value, ast.Constant)
                            and isinstance(next_stmt.value.value, str)
                        ):
                            docstrings[stmt.target.id] = textwrap.dedent(next_stmt.value.value).strip()
            break
    return docstrings


def process_annotations(
    attrs: dict[str, typing.Any],
    annotations: dict[str, typing.Any],
    field_docstrings: dict[str, str] | None = None,
) -> None:
    """Processes annotations and converts them to Django fields in attrs."""
    if field_docstrings is None:
        field_docstrings = {}

    for name, annotation in annotations.items():
        field_kwargs: dict[str, typing.Any] = {}
        if name in attrs:
            # If the attribute is already defined, it might be a default value
            # but we only use it if it's NOT already a Django field
            if not isinstance(attrs[name], models.Field):
                field_kwargs["default"] = attrs[name]

        # Always create the field from annotation if it's not already a Django field
        if not isinstance(attrs.get(name), models.Field):
            attrs[name] = get_django_field(name, annotation)
            if "default" in field_kwargs:
                attrs[name].default = field_kwargs["default"]
                # For CharField, if default is provided, it might affect blank=True
                if isinstance(attrs[name], models.CharField) and field_kwargs["default"] == "":
                    attrs[name].blank = True

            # Apply docstring as help_text if not already explicitly set
            if name in field_docstrings:
                if not getattr(attrs[name], "help_text", None):
                    attrs[name].help_text = field_docstrings[name]


def inject_meta_options(attrs: dict[str, typing.Any], options: dict[str, typing.Any]) -> None:
    """Injects Meta options into the Meta class in attrs."""
    meta_cls = attrs.get("Meta")
    if meta_cls is None or not inspect.isclass(meta_cls):

        class Meta:
            pass

        meta_cls = Meta
        attrs["Meta"] = meta_cls

    # Inject options into Meta class if not already defined there
    for key, value in options.items():
        if value is not None and not hasattr(meta_cls, key):
            setattr(meta_cls, key, value)


def convert_unannotated_fields(attrs: dict[str, typing.Any], annotations: dict[str, typing.Any]) -> None:
    """Converts unannotated field assignments to annotations."""
    for key, value in list(attrs.items()):
        if not key.startswith("__") and key not in annotations and key != "Meta":
            if isinstance(value, models.Field):
                annotations[key] = value
            elif is_type_hint(value):
                annotations[key] = value


class DjangoModelProtocol(typing.Protocol):
    objects: models.Manager

    def save(
        self,
        force_insert: bool = False,
        force_update: bool = False,
        using: str | None = None,
        update_fields: typing.Iterable[str] | None = None,
    ) -> None: ...
