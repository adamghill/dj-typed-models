"""Resolve class annotations, keeping references to models that don't exist yet as `typing.ForwardRef`.

A model can refer to itself or to a model defined later. Those names can't be evaluated while the class is being
created, so they are kept as `ForwardRef` and handed to Django as lazy relationship targets.

- A quoted name that isn't defined is assumed to be a model that is defined later.
- The name of the model being defined becomes `ForwardRef("self")`, quoted or not.
- Any other name that isn't defined is an error, because it's probably a typo.
"""

import __future__

import ast
import builtins
import sys
import types
import typing
from collections.abc import Callable

from dj_typed_models.errors import TypedModelError
from dj_typed_models.fields import Many

_UNION_ORIGINS = (typing.Union, types.UnionType)


class _Undefined:
    """Base class for the placeholders that stand in for undefined names. The subclass has the missing name."""

    def __class_getitem__(cls, _: typing.Any) -> type["_Undefined"]:
        return type(cls.__name__, (_UndefinedGeneric,), {})


class _UndefinedGeneric(_Undefined):
    """An undefined name with arguments, e.g. `Undefined[int]`, which can't be a model."""


def get_annotations(
    attrs: dict[str, typing.Any],
    *,
    model_name: str,
    frame: types.FrameType | None = None,
) -> dict[str, typing.Any]:
    """Get the resolved annotations for a class that is being created.

    `frame` is the frame that is executing the class statement. String annotations may refer to its local names.
    """

    module = sys.modules.get(attrs.get("__module__", ""))
    # Later entries win
    outer = {**(vars(module) if module else {}), **(frame.f_locals if frame else {})}
    namespace = {**attrs, **outer}

    # With `from __future__ import annotations` every annotation is a string, so that doesn't mean it was quoted
    is_postponed = bool(frame and frame.f_code.co_flags & __future__.annotations.compiler_flag)
    resolved = {}

    for field_name, annotation in _get_raw_annotations(attrs, outer, model_name).items():
        if field_name.startswith("_"):
            resolved[field_name] = annotation
            continue

        try:
            if is_postponed and isinstance(annotation, str):
                annotation = _evaluate_string(annotation, namespace, model_name, is_quoted=False)  # noqa: PLW2901

            resolved[field_name] = _resolve(annotation, namespace, model_name)
        except Exception as e:
            raise TypedModelError(
                f"Field '{model_name}.{field_name}' has an annotation that could not be evaluated: {e}",
                model_name=model_name,
                field_name=field_name,
                annotation=annotation,
            ) from e

    return resolved


def _get_raw_annotations(
    attrs: dict[str, typing.Any], outer: dict[str, typing.Any], model_name: str
) -> dict[str, typing.Any]:
    if "__annotations__" in attrs:
        return attrs["__annotations__"]

    if sys.version_info < (3, 14):
        return {}

    # Python 3.14+ deferred annotations (PEP 649)
    import annotationlib

    annotate = annotationlib.get_annotate_from_class_namespace(attrs)

    if annotate is None:
        return {}

    try:
        return _with_placeholders(
            lambda placeholders: _call_annotate(
                typing.cast(types.FunctionType, annotate), placeholders
            )
        )
    except Exception as e:
        message = f"Annotations for '{model_name}' could not be evaluated: {e}"
        outer = {**vars(builtins), **outer}

        if name := _get_shadowing_name(typing.cast(types.FunctionType, annotate), e, outer):
            message = f"{message}. {get_shadowing_hint(model_name, name, outer[name])}"

        raise TypedModelError(message, model_name=model_name) from e


def _get_shadowing_name(
    annotate: types.FunctionType, error: Exception, outer: dict[str, typing.Any]
) -> str | None:
    """Get the class attribute that caused `error` by hiding something in `outer` with the same name.

    To be sure that it's the cause, evaluate the annotations again without the attribute.
    """

    closure = dict(zip(annotate.__code__.co_freevars, annotate.__closure__ or (), strict=True))

    if "__classdict__" not in closure:
        return None

    # Where Python looks for a name before the globals
    class_dict = closure["__classdict__"].cell_contents

    for name in annotate.__code__.co_names:
        if name not in class_dict or name not in outer:
            continue

        names = {
            "__classdict__": {k: v for k, v in class_dict.items() if k != name},
            name: outer[name],
        }

        try:
            _with_placeholders(
                lambda placeholders, names=names: _call_annotate(
                    annotate, {**names, **placeholders}
                )
            )
        except Exception as e:  # noqa: BLE001 - evaluating the user's annotations can raise anything
            if (type(e), str(e)) == (type(error), str(error)):
                continue

        return name

    return None


def get_shadowing_hint(model_name: str, name: str, hidden: typing.Any = None) -> str:
    """Explain that a class attribute hides something with the same name, e.g. an imported module."""

    if isinstance(hidden, types.ModuleType):
        alias = "dt" if hidden.__name__ == "datetime" else f"{name}_lib"
        kind = "module"
        fix = f"Import the module under another name: `import {hidden.__name__} as {alias}`."
    else:
        kind = "type"
        fix = f"Use another name for the type, such as `{name}_type`, or rename the attribute."

    return f"In the annotations, '{name}' is '{model_name}.{name}' instead of the {kind} '{name}'. {fix}"


def _call_annotate(
    annotate: types.FunctionType, placeholders: dict[str, typing.Any]
) -> dict[str, typing.Any]:
    """Call a compiler-generated `__annotate__` function with placeholders for names that don't exist yet."""

    closure = tuple(
        types.CellType(placeholders[name]) if name in placeholders else cell
        for name, cell in zip(
            annotate.__code__.co_freevars, annotate.__closure__ or (), strict=True
        )
    )
    global_names = {**annotate.__globals__, **placeholders}

    return types.FunctionType(annotate.__code__, global_names, annotate.__name__, None, closure)(1)


def _with_placeholders(evaluate: Callable[[dict[str, typing.Any]], typing.Any]) -> typing.Any:
    """Call `evaluate`, adding a placeholder for each undefined name until it succeeds."""

    placeholders: dict[str, typing.Any] = {}

    while True:
        try:
            return evaluate(placeholders)
        except NameError as e:
            if not e.name or e.name in placeholders:
                raise

            placeholders[e.name] = type(e.name, (_Undefined,), {})


def _is_undefined(annotation: typing.Any) -> bool:
    return isinstance(annotation, type) and issubclass(annotation, _Undefined)


def _resolve(
    annotation: typing.Any,
    namespace: dict[str, typing.Any],
    model_name: str,
    *,
    is_quoted: bool = False,
) -> typing.Any:
    if _is_undefined(annotation):
        name = annotation.__name__

        if issubclass(annotation, _UndefinedGeneric):
            raise NameError(f"'{name}' is not defined.")

        if name == model_name:
            return typing.ForwardRef("self")

        if is_quoted:
            return typing.ForwardRef(name)

        raise NameError(
            f"'{name}' is not defined. If it is a model that is defined later, put the annotation in quotes."
        )

    if isinstance(annotation, str | typing.ForwardRef):
        source = annotation if isinstance(annotation, str) else annotation.__forward_arg__
        evaluated = _evaluate_string(source, namespace, model_name, is_quoted=True)

        # Already a lazy reference
        if isinstance(evaluated, typing.ForwardRef):
            return evaluated

        return _resolve(evaluated, namespace, model_name, is_quoted=True)

    origin = typing.get_origin(annotation)
    args = typing.get_args(annotation)

    if origin in _UNION_ORIGINS:
        return typing.Union[  # noqa: UP007
            tuple(_resolve(arg, namespace, model_name, is_quoted=is_quoted) for arg in args)
        ]

    if origin is typing.ClassVar:
        # Not a field, so it doesn't matter whether the names exist
        return annotation

    if origin is Many:
        return Many[_resolve(args[0], namespace, model_name, is_quoted=is_quoted)]

    for arg in args:
        # Only relationships can be lazy, so this is an error in any other generic, e.g. dict[str, Undefined]
        if _is_undefined(arg):
            raise NameError(f"'{arg.__name__}' is not defined.")

    return annotation


def _evaluate_string(
    source: str, namespace: dict[str, typing.Any], model_name: str, *, is_quoted: bool
) -> typing.Any:
    # These names always mean the class being defined, even if something else has the same name
    self_reference = typing.ForwardRef("self")
    names = {**namespace, "self": self_reference, model_name: self_reference}
    tree = ast.parse(source.strip(), mode="eval")

    if is_quoted:
        tree = typing.cast(ast.Expression, _LazyModelLabels(names).visit(tree))

    code = compile(ast.fix_missing_locations(tree), "<annotation>", "eval")

    # The source is an annotation from the model's own class body, i.e. code that is already being run
    return _with_placeholders(lambda placeholders: eval(code, {**names, **placeholders}))  # noqa: S307


class _LazyModelLabels(ast.NodeTransformer):
    """Replace Django's `app_label.ModelName` labels, which aren't Python names, with a forward reference."""

    def __init__(self, names: dict[str, typing.Any]) -> None:
        self.names = names

    def visit_Attribute(self, node: ast.Attribute) -> ast.AST:
        if not isinstance(node.value, ast.Name):
            return node

        if hasattr(self.names.get(node.value.id), node.attr):
            return node

        label = f"{node.value.id}.{node.attr}"
        self.names[label] = typing.ForwardRef(label)

        return ast.Name(id=label, ctx=ast.Load())
