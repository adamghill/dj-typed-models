import ast
import inspect
import logging
import sys
import textwrap
import typing

from django.db import models
from django.db.models.base import ModelBase as DjangoModelBase

from dj_typed_models.errors import TypedModelError
from dj_typed_models.utils import (
    convert_unannotated_fields,
    inject_meta_options,
    process_annotations,
)


def _extract_field_docstrings(attrs: dict[str, typing.Any]) -> None:
    """Extract docstrings after field annotations and store them as __<field>_docstring__."""
    try:
        # Get the calling frame to extract source code
        frame = sys._getframe(2)
        module = inspect.getmodule(frame)
        if not module or not hasattr(module, "__file__"):
            return

        source_file = module.__file__
        if not source_file.endswith(".py"):
            return

        # Read and parse the source file
        with open(source_file, encoding="utf-8") as f:
            source = f.read()

        tree = ast.parse(source)

        # Find the class definition matching our model
        class_name = attrs.get("__qualname__", "").split(".")[-1]
        if not class_name:
            return

        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef) and node.name == class_name:
                _extract_docstrings_from_class_body(node, attrs)
                break

    except Exception as e:
        # Log docstring extraction failures for debugging
        # This is expected for dynamically generated classes
        logger = logging.getLogger(__name__)
        logger.debug(f"Docstring extraction failed: {e}")


def _extract_docstrings_from_class_body(class_node: ast.ClassDef, attrs: dict[str, typing.Any]) -> None:
    """Extract docstrings from a class body and populate attrs with __<field>_docstring__ entries."""
    statements = class_node.body

    for i, stmt in enumerate(statements):
        if isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
            field_name = stmt.target.id

            # Look at the next statement for a docstring
            if i + 1 < len(statements):
                next_stmt = statements[i + 1]
                if isinstance(next_stmt, ast.Expr) and isinstance(next_stmt.value, ast.Constant):
                    if isinstance(next_stmt.value.value, str):
                        docstring = textwrap.dedent(next_stmt.value.value).strip()
                        attrs[f"__{field_name}_docstring__"] = docstring


class TypedModelBase(DjangoModelBase):
    """Metaclass that converts type hints to Django fields before ModelBase processes them."""

    def __new__(cls, name, bases, attrs, **kwargs):
        # Skip for the base Model class itself to avoid recursion/infinite loop
        if name == "Model" and attrs.get("__module__") == "dj_typed_models.models":
            return super().__new__(cls, name, bases, attrs, **kwargs)

        annotations = attrs.get("__annotations__", {})

        # Handle Python 3.14+ deferred annotations (PEP 649)
        if not annotations and "__annotate_func__" in attrs:
            try:
                # format 1 (VALUE) returns the evaluated annotations
                annotations = attrs["__annotate_func__"](1)
            except Exception:  # noqa: S110
                pass

        # Phase 1.4: Check for Django fields without type annotations
        for field_name, value in attrs.items():
            if field_name.startswith("_"):
                continue
            if isinstance(value, models.Field) and field_name not in annotations:
                raise TypedModelError(
                    f"Field '{field_name}' is a Django field but has no type annotation. "
                    f"Add a type annotation like: {field_name}: str = Char(max_length=50)",
                    model_name=name,
                    field_name=field_name,
                    value=value,
                )

        # Extract docstrings from field annotations (Phase 6.1)
        _extract_field_docstrings(attrs)

        # Convert unannotated field assignments to annotations
        convert_unannotated_fields(attrs, annotations)

        # Create Django fields from annotations
        process_annotations(attrs, annotations, model_name=name)

        # Handle Meta class and app_label
        inject_meta_options(attrs, kwargs)

        return super().__new__(cls, name, bases, attrs, **kwargs)


@typing.dataclass_transform(kw_only_default=True)
class TypedModel(models.Model, metaclass=TypedModelBase):
    """Base class for Django models with type annotations."""

    def __init_subclass__(
        cls,
        *,
        abstract: bool | None = None,
        app_label: str | None = None,
        db_table: str | None = None,
        db_table_comment: str | None = None,
        db_tablespace: str | None = None,
        ordering: list[str] | None = None,
        verbose_name: str | None = None,
        verbose_name_plural: str | None = None,
        indexes: list[models.Index] | None = None,
        constraints: list[models.BaseConstraint] | None = None,
        unique_together: list[str] | list[list[str]] | None = None,
        permissions: list[tuple[str, str]] | None = None,
        default_permissions: list[str] | None = None,
        managed: bool | None = None,
        get_latest_by: str | list[str] | None = None,
        base_manager_name: str | None = None,
        default_manager_name: str | None = None,
        default_related_name: str | None = None,
        select_on_save: bool | None = None,
        **kwargs: typing.Any,
    ) -> None:
        super().__init_subclass__()

    class Meta:
        abstract = True


# Simple alias for convenience
Model = TypedModel
