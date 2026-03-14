import typing

from django.db import models

from dj_typed_models.models import TypedModelBase
from dj_typed_models.utils import (
    convert_unannotated_fields,
    extract_field_docstrings,
    inject_meta_options,
    process_annotations,
)

try:
    from typing_extensions import dataclass_transform
except ImportError:
    from typing import dataclass_transform  # type: ignore[assignment]

T = typing.TypeVar("T")


@dataclass_transform(kw_only_default=True)
def typed_model(
    cls: type[T] | None = None,
    *,
    abstract: bool | None = None,
    app_label: str | None = None,
    base_manager_name: str | None = None,
    db_table: str | None = None,
    db_table_comment: str | None = None,
    db_tablespace: str | None = None,
    default_manager_name: str | None = None,
    default_related_name: str | None = None,
    get_latest_by: str | list[str] | None = None,
    managed: bool | None = None,
    ordering: list[str] | None = None,
    permissions: list[tuple[str, str]] | None = None,
    default_permissions: list[str] | None = None,
    select_on_save: bool | None = None,
    indexes: list[models.Index] | None = None,
    constraints: list[models.BaseConstraint] | None = None,
    unique_together: list[str] | list[list[str]] | None = None,
    index_together: list[str] | list[list[str]] | None = None,
    verbose_name: str | None = None,
    verbose_name_plural: str | None = None,
    **kwargs: typing.Any,
) -> type[T] | typing.Callable[[type[T]], type[T]]:
    """Decorator to convert a class with type hints into a Django Model.

    Args:
        cls: The class to decorate.
        abstract: Whether the model is abstract.
        app_label: The app label for the model.
        base_manager_name: The name of the base manager.
        db_table: The database table name.
        db_table_comment: The database table comment.
        db_tablespace: The database tablespace.
        default_manager_name: The name of the default manager.
        default_related_name: The default related name.
        get_latest_by: The field to use for get_latest.
        managed: Whether the table is managed by Django.
        ordering: The default ordering.
        permissions: Extra permissions.
        default_permissions: Default permissions.
        select_on_save: Whether to select on save.
        indexes: Database indexes.
        constraints: Database constraints.
        unique_together: Unique together constraints.
        index_together: Index together constraints (deprecated).
        verbose_name: Human-readable name.
        verbose_name_plural: Plural human-readable name.
        **kwargs: Additional Meta options.
    """

    if cls is None:
        # Construct kwargs to pass back to model()
        all_kwargs = {
            "abstract": abstract,
            "app_label": app_label,
            "base_manager_name": base_manager_name,
            "db_table": db_table,
            "db_table_comment": db_table_comment,
            "db_tablespace": db_tablespace,
            "default_manager_name": default_manager_name,
            "default_related_name": default_related_name,
            "get_latest_by": get_latest_by,
            "managed": managed,
            "ordering": ordering,
            "permissions": permissions,
            "default_permissions": default_permissions,
            "select_on_save": select_on_save,
            "indexes": indexes,
            "constraints": constraints,
            "unique_together": unique_together,
            "index_together": index_together,
            "verbose_name": verbose_name,
            "verbose_name_plural": verbose_name_plural,
            **kwargs,
        }
        # Filter out None values for explicit arguments
        filtered_kwargs = {k: v for k, v in all_kwargs.items() if v is not None}
        return lambda c: typed_model(c, **typing.cast(dict[str, typing.Any], filtered_kwargs))

    annotations = getattr(cls, "__annotations__", {})
    attrs = {"__module__": cls.__module__}

    # Copy existing attributes (excluding internals)
    for key, value in cls.__dict__.items():
        if not key.startswith("__"):
            attrs[key] = value

    # Convert unannotated field assignments to annotations
    convert_unannotated_fields(attrs, annotations)

    field_docstrings = extract_field_docstrings(cls)

    # Create Django fields from annotations
    process_annotations(attrs, annotations, field_docstrings)

    # Merge explicit arguments into kwargs for easier iteration
    model_opts = {
        "abstract": abstract,
        "app_label": app_label,
        "base_manager_name": base_manager_name,
        "db_table": db_table,
        "db_table_comment": db_table_comment,
        "db_tablespace": db_tablespace,
        "default_manager_name": default_manager_name,
        "default_related_name": default_related_name,
        "get_latest_by": get_latest_by,
        "managed": managed,
        "ordering": ordering,
        "permissions": permissions,
        "default_permissions": default_permissions,
        "select_on_save": select_on_save,
        "indexes": indexes,
        "constraints": constraints,
        "unique_together": unique_together,
        "index_together": index_together,
        "verbose_name": verbose_name,
        "verbose_name_plural": verbose_name_plural,
        **kwargs,
    }

    # Handle Meta class and app_label
    inject_meta_options(attrs, model_opts)

    new_cls = TypedModelBase(cls.__name__, (models.Model, cls), attrs)

    return typing.cast(type[T], new_cls)
