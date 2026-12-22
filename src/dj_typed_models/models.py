import ast
import functools
import logging
import sys
import textwrap
import types
import typing

from django.db import models
from django.db.models.base import ModelBase as DjangoModelBase

from dj_typed_models.annotations import get_annotations
from dj_typed_models.errors import TypedModelError
from dj_typed_models.utils import (
    convert_unannotated_fields,
    inject_meta_options,
    process_annotations,
)


@functools.lru_cache(maxsize=32)
def _get_class_nodes(source_file: str) -> dict[str, list[ast.ClassDef]]:
    """Get the class definitions in a file, grouped by qualified name."""

    with open(source_file, encoding="utf-8") as f:
        tree = ast.parse(f.read())

    nodes: dict[str, list[ast.ClassDef]] = {}

    def collect(parent: ast.AST, prefix: str) -> None:
        for child in ast.iter_child_nodes(parent):
            if isinstance(child, ast.ClassDef):
                nodes.setdefault(f"{prefix}{child.name}", []).append(child)
                collect(child, f"{prefix}{child.name}.")
            elif isinstance(child, ast.FunctionDef | ast.AsyncFunctionDef):
                collect(child, f"{prefix}{child.name}.<locals>.")
            else:
                collect(child, prefix)

    collect(tree, "")

    return nodes


def _extract_field_docstrings(
    attrs: dict[str, typing.Any], frame: types.FrameType | None = None
) -> None:
    """Extract docstrings after field annotations and store them as __<field>_docstring__.

    `frame` is the frame that is executing the class statement.
    """

    if frame is None or not frame.f_code.co_filename.endswith(".py"):
        return

    try:
        nodes = _get_class_nodes(frame.f_code.co_filename).get(attrs.get("__qualname__", ""), [])

        # The same name can be defined more than once, so use the definition that is being executed
        for node in nodes:
            first_line = min(
                [node.lineno, *(decorator.lineno for decorator in node.decorator_list)]
            )

            if first_line <= frame.f_lineno <= (node.end_lineno or node.lineno):
                _extract_docstrings_from_class_body(node, attrs)
                break

    except Exception as e:  # noqa: BLE001 - help text is optional, so unreadable source is fine
        logging.getLogger(__name__).debug(f"Docstring extraction failed: {e}")


def _extract_docstrings_from_class_body(
    class_node: ast.ClassDef, attrs: dict[str, typing.Any]
) -> None:
    """Extract docstrings from a class body and populate attrs with __<field>_docstring__ entries."""

    statements = class_node.body

    for i, stmt in enumerate(statements):
        if isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
            field_name = stmt.target.id

            # Look at the next statement for a docstring
            if i + 1 < len(statements):
                next_stmt = statements[i + 1]

                if (
                    isinstance(next_stmt, ast.Expr)
                    and isinstance(next_stmt.value, ast.Constant)
                    and isinstance(next_stmt.value.value, str)
                ):
                    docstring = textwrap.dedent(next_stmt.value.value).strip()
                    attrs[f"__{field_name}_docstring__"] = docstring


class TypedModelBase(DjangoModelBase):
    """Metaclass that converts type hints to Django fields before ModelBase processes them."""

    def __new__(cls, name, bases, attrs, **kwargs):
        # Skip for the base Model class itself to avoid recursion/infinite loop
        if name == "Model" and attrs.get("__module__") == "dj_typed_models.models":
            return super().__new__(cls, name, bases, attrs, **kwargs)

        # The frame that is executing the class statement, unless a subclassed metaclass is in between
        frame = sys._getframe(1)

        if frame.f_globals.get("__name__") != attrs.get("__module__"):
            frame = None

        annotations = get_annotations(attrs, model_name=name, frame=frame)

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
        _extract_field_docstrings(attrs, frame)

        # Convert unannotated field assignments to annotations
        convert_unannotated_fields(attrs, annotations)

        # Create Django fields from annotations
        process_annotations(attrs, annotations, model_name=name)

        # Handle Meta class and app_label
        inject_meta_options(attrs, kwargs, bases)

        return super().__new__(cls, name, bases, attrs, **kwargs)


@typing.dataclass_transform(kw_only_default=True)
class TypedModel(models.Model, metaclass=TypedModelBase):
    """Base class for Django models with type annotations."""

    if typing.TYPE_CHECKING:
        # Django adds this unless a model has its own primary key. `Any` lets a model redeclare it.
        id: typing.Any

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
