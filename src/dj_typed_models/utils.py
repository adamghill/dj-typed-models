"""Turn resolved annotations into Django model fields."""

import copy
import dataclasses
import datetime
import functools
import types
import typing
from collections.abc import Callable
from decimal import Decimal
from enum import Enum
from uuid import UUID

from django.db import models
from django.db.models.fields.files import FieldFile, ImageFieldFile
from django.utils.functional import Promise

from dj_typed_models.annotations import get_shadowing_hint
from dj_typed_models.errors import TypedModelError
from dj_typed_models.fields import Many, create_enum_field, get_enum_choices

_UNSET_TO = "__unset__"

# The field that is created when only a type is given
_TYPE_TO_FIELD: dict[type, Callable[..., models.Field]] = {
    str: functools.partial(models.CharField, max_length=255),
    int: models.IntegerField,
    float: models.FloatField,
    bool: models.BooleanField,
    Decimal: functools.partial(models.DecimalField, max_digits=10, decimal_places=2),
    datetime.datetime: models.DateTimeField,
    datetime.date: models.DateField,
    datetime.time: models.TimeField,
    datetime.timedelta: models.DurationField,
    UUID: models.UUIDField,
    bytes: models.BinaryField,
    dict: models.JSONField,
    FieldFile: models.FileField,
    ImageFieldFile: models.ImageField,
}

# The types that a field can be annotated with. Other fields, e.g. custom ones, aren't checked.
_FIELD_TO_TYPES: dict[type[models.Field], tuple[type, ...]] = {
    models.CharField: (str,),
    models.TextField: (str,),
    models.EmailField: (str,),
    models.URLField: (str,),
    models.SlugField: (str,),
    models.GenericIPAddressField: (str,),
    models.FilePathField: (str,),
    models.AutoField: (int,),
    models.BigAutoField: (int,),
    models.SmallAutoField: (int,),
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
    models.JSONField: (dict, list),
    models.FileField: (FieldFile,),
    models.ImageField: (ImageFieldFile, FieldFile),
}

# Other types that are safe to use as a default for an annotation
_COMPATIBLE_DEFAULTS: dict[type, tuple[type, ...]] = {
    str: (Promise,),
    float: (int,),
    Decimal: (int, float),
    # The name of the file
    FieldFile: (str,),
    ImageFieldFile: (str,),
}


@dataclasses.dataclass(frozen=True)
class FieldAnnotation:
    """What an annotation says about a field."""

    raw: typing.Any
    # The annotation without `None`. More than one member means a union, e.g. `int | str`.
    members: tuple[typing.Any, ...]
    is_nullable: bool
    # The related model, or its name if it isn't defined yet
    relation: type[models.Model] | str | None
    # Whether it's `Many[Model]`
    is_many: bool

    @classmethod
    def parse(cls, annotation: typing.Any) -> "FieldAnnotation":
        members: tuple[typing.Any, ...] = (annotation,)

        if typing.get_origin(annotation) in (typing.Union, types.UnionType):
            members = typing.get_args(annotation)

        is_nullable = type(None) in members
        members = tuple(member for member in members if member is not type(None))

        target = members[0] if len(members) == 1 else None
        is_many = typing.get_origin(target) is Many

        if is_many:
            target = typing.get_args(target)[0]

        relation: type[models.Model] | str | None = None

        if isinstance(target, typing.ForwardRef):
            relation = target.__forward_arg__
        elif isinstance(target, type) and issubclass(target, models.Model):
            relation = target

        return cls(
            raw=annotation,
            members=members,
            is_nullable=is_nullable,
            relation=relation,
            is_many=is_many and relation is not None,
        )

    @property
    def python_types(self) -> tuple[type, ...]:
        """The runtime types, e.g. `dict` for `dict[str, int]`."""

        candidates = (typing.get_origin(member) or member for member in self.members)

        return tuple(candidate for candidate in candidates if isinstance(candidate, type))

    @property
    def enum(self) -> type[Enum] | None:
        return next((t for t in self.python_types if issubclass(t, Enum)), None)

    @property
    def is_django_field(self) -> bool:
        """Whether the annotation is a Django field instead of a Python type."""

        return isinstance(self.raw, models.Field) or any(
            issubclass(t, models.Field) for t in self.python_types
        )


def process_annotations(
    attrs: dict[str, typing.Any], annotations: dict[str, typing.Any], *, model_name: str
) -> None:
    """Replace the annotated attributes of a class that is being created with Django fields."""

    for name, raw_annotation in annotations.items():
        if name.startswith("_") or _is_class_var(raw_annotation):
            continue

        annotation = FieldAnnotation.parse(raw_annotation)
        value = attrs.get(name)
        fail = functools.partial(_fail, model_name, name, annotation.raw)

        if annotation.is_many and annotation.is_nullable:
            fail(
                "is a many-to-many relationship, which can be empty but not None. Remove '| None'."
            )

        if annotation.is_nullable and any(
            issubclass(t, FieldFile) for t in annotation.python_types
        ):
            fail(
                "is a file, which can be empty but not None: Django always returns a "
                "FieldFile. Remove '| None', and use blank=True for an optional file."
            )

        if isinstance(value, models.Manager):
            fail(
                f"is a manager, not a field. Remove the annotation: "
                f"{name} = {type(value).__name__}()",
                value=value,
            )

        if isinstance(value, models.Field):
            field = value
            _check_field_matches(field, annotation, fail)
            _set_relation_target(field, annotation)
            _set_null(field, annotation, fail)
            _set_choices(field, annotation)
        else:
            _check_not_another_field(attrs, annotation, model_name, fail)
            field = _create_field(annotation, fail)

            if value is not None:
                field.default = value

        _convert_to_enum(field, annotation)
        _check_default(field, annotation, fail)
        _set_blank(field, is_none=field.null and name in attrs and value is None)
        _replace_mutable_default(field)

        if docstring := attrs.pop(f"__{name}_docstring__", None):
            field.help_text = docstring

        # Django orders fields by when they were created, and helpers run before the others
        field.creation_counter = models.Field.creation_counter
        models.Field.creation_counter += 1

        attrs[name] = field


def _is_class_var(annotation: typing.Any) -> bool:
    return annotation is typing.ClassVar or typing.get_origin(annotation) is typing.ClassVar


def _fail(
    model_name: str,
    field_name: str,
    annotation: typing.Any,
    message: str,
    *,
    value: typing.Any = None,
) -> typing.NoReturn:
    raise TypedModelError(
        f"Field '{model_name}.{field_name}' {message}",
        model_name=model_name,
        field_name=field_name,
        annotation=annotation,
        value=value,
    )


def _get_name(annotation: typing.Any) -> str:
    """Get a readable name, e.g. `int` instead of `<class 'int'>`."""

    if isinstance(annotation, type) and not typing.get_args(annotation):
        return annotation.__name__

    return str(annotation)


def get_python_type_name(field: models.Field) -> str:
    """Get the annotation to suggest for a field."""

    if isinstance(field, models.ManyToManyField):
        return "Many[Model]"

    if isinstance(field, models.ForeignKey):
        return "Model"

    if field.is_relation and field.many_to_one:
        # A GenericForeignKey
        return "Model | None"

    if isinstance(field, models.CompositePrimaryKey):
        return "tuple"

    return _FIELD_TO_TYPES.get(type(field), (typing.Any,))[0].__name__


def _check_not_another_field(
    attrs: dict[str, typing.Any],
    annotation: FieldAnnotation,
    model_name: str,
    fail: Callable[..., typing.NoReturn],
) -> None:
    """Fail if the annotation is another field of the model, e.g. after `date: date = Date()`.

    Both attributes would be the same field, so Django would lose one of them.
    """

    if not isinstance(annotation.raw, models.Field):
        return

    for name, value in attrs.items():
        if value is annotation.raw:
            fail(
                f"is annotated with the field '{name}', not a type. "
                f"{get_shadowing_hint(model_name, name)}"
            )


def _create_field(
    annotation: FieldAnnotation, fail: Callable[..., typing.NoReturn]
) -> models.Field:
    """Create a field when there is only an annotation, or an annotation and a default value."""

    if isinstance(annotation.raw, models.Field):
        return annotation.raw

    options: dict[str, typing.Any] = {"null": True} if annotation.is_nullable else {}

    if annotation.relation is not None:
        if annotation.is_many:
            return models.ManyToManyField(annotation.relation)

        return models.ForeignKey(annotation.relation, on_delete=models.CASCADE, **options)

    if len(annotation.members) == 1 and annotation.python_types:
        python_type = annotation.python_types[0]

        if issubclass(python_type, models.Field):
            return python_type(**options)

        if issubclass(python_type, Enum):
            return _create_enum_field(python_type, options, fail)

        if python_type in _TYPE_TO_FIELD:
            return _TYPE_TO_FIELD[python_type](**options)

        if python_type is list:
            fail(
                f"has annotation '{_get_name(annotation.raw)}'. Use Many[Model] for a many-to-many "
                f"relationship, or assign JSON(default=list) to store a list as JSON."
            )

    supported = ", ".join(sorted(t.__name__ for t in _TYPE_TO_FIELD))
    fail(
        f"has unsupported annotation '{_get_name(annotation.raw)}'. Assign a field, or use one of "
        f"the supported types: {supported}, a str or int enum, a model, or Many[Model]."
    )


def _create_enum_field(
    enum: type[Enum], options: dict[str, typing.Any], fail: Callable[..., typing.NoReturn]
) -> models.Field:
    if field := create_enum_field(enum, **options):
        return field

    fail(
        f"has annotation '{enum.__name__}', but only enums with str or int members can be stored. "
        f"Use Django's TextChoices or IntegerChoices, or Python's StrEnum or IntEnum."
    )


def _check_field_matches(
    field: models.Field, annotation: FieldAnnotation, fail: Callable[..., typing.NoReturn]
) -> None:
    field_name = type(field).__name__

    if annotation.is_django_field:
        return

    if isinstance(field, models.ForeignKey | models.ManyToManyField):
        is_many = isinstance(field, models.ManyToManyField)

        if annotation.relation is None or annotation.is_many != is_many:
            expected = "Many[Model]" if is_many else "Model or Model | None"
            fail(
                f"is a {field_name}, but could not infer target model from annotation "
                f"'{_get_name(annotation.raw)}'. Expected {expected}.",
                value=field,
            )

        return

    expected_types = _FIELD_TO_TYPES.get(type(field))

    if expected_types is None or any(t in expected_types for t in annotation.python_types):
        return

    if annotation.enum and issubclass(annotation.enum, expected_types):
        return

    fail(
        f"annotation '{_get_name(annotation.raw)}' is incompatible with field type '{field_name}'. "
        f"Expected {' or '.join(t.__name__ for t in expected_types)}.",
        value=field,
    )


def _set_relation_target(field: models.Field, annotation: FieldAnnotation) -> None:
    """Set the related model from the annotation if the helper wasn't given one."""

    remote_field = typing.cast(typing.Any, field.remote_field)

    if remote_field is None or remote_field.model != _UNSET_TO:
        return

    remote_field.model = annotation.relation

    if (
        annotation.relation == "self"
        and isinstance(field, models.ManyToManyField)
        and not getattr(field, "_symmetrical_explicitly_set", False)
    ):
        # Django sets this in the constructor, before the target is known
        remote_field.symmetrical = True


def _set_null(
    field: models.Field, annotation: FieldAnnotation, fail: Callable[..., typing.NoReturn]
) -> None:
    if not annotation.is_nullable or isinstance(field, models.ManyToManyField):
        return

    if getattr(field, "_null_explicitly_set", False) and not field.null:
        fail(
            f"has null=False but annotation '{_get_name(annotation.raw)}' includes None. Either "
            f"remove '| None' from the annotation or set null=True.",
            value=field,
        )

    field.null = True


def _set_choices(field: models.Field, annotation: FieldAnnotation) -> None:
    if annotation.enum and type(field) in _FIELD_TO_TYPES and not field.choices:
        field.choices = get_enum_choices(annotation.enum)


def _convert_to_enum(field: models.Field, annotation: FieldAnnotation) -> None:
    """Make loaded and cleaned values members of the enum, instead of the plain str or int.

    These are set on the instance because a subclass of the field would end up in migrations.
    """

    if annotation.enum is None or type(field) not in _FIELD_TO_TYPES:
        return

    methods: dict[str, Callable[..., typing.Any]] = {
        # Rows from the database
        "from_db_value": functools.partial(_enum_from_db, annotation.enum),
        # Forms, `full_clean` and fixtures
        "to_python": functools.partial(_enum_to_python, annotation.enum, field.to_python),
        # Form widgets and serializers use `str()`, which is "Color.RED" for some enums
        "value_from_object": functools.partial(_enum_value_from_object, field.value_from_object),
    }

    for name, method in methods.items():
        setattr(field, name, method)


def _get_member(enum: type[Enum], value: typing.Any) -> typing.Any:
    if value is None:
        return None

    try:
        return enum(value)
    except ValueError:
        # Like Django, don't fail on e.g. an old row with a value that is no longer a choice
        return value


def _enum_from_db(enum: type[Enum], value: typing.Any, *_: typing.Any) -> typing.Any:
    return _get_member(enum, value)


def _enum_to_python(
    enum: type[Enum], to_python: Callable[..., typing.Any], value: typing.Any
) -> typing.Any:
    return _get_member(enum, to_python(value))


def _enum_value_from_object(
    value_from_object: Callable[..., typing.Any], obj: models.Model
) -> typing.Any:
    value = value_from_object(obj)

    return value.value if isinstance(value, Enum) else value


def _set_blank(field: models.Field, *, is_none: bool) -> None:
    """An empty value as the default means that the field can be left empty in forms.

    `is_none` is for `= None`, which isn't set as the default because Django already uses None.
    """

    if getattr(field, "_blank_explicitly_set", False):
        return

    # `empty_values` is what Django's own validation counts as empty, so 0 and False aren't
    if is_none or field.default in field.empty_values or field.default in (dict, list):
        field.blank = True


def _check_default(
    field: models.Field, annotation: FieldAnnotation, fail: Callable[..., typing.NoReturn]
) -> None:
    default = field.default

    if (
        default is models.NOT_PROVIDED
        or callable(default)
        or (default is None and annotation.is_nullable)
        # Relationship defaults are primary keys
        or field.is_relation
        or annotation.is_django_field
        or not annotation.python_types
    ):
        return

    allowed = [*annotation.python_types]

    for python_type in annotation.python_types:
        allowed.extend(_COMPATIBLE_DEFAULTS.get(python_type, ()))

    if not isinstance(default, tuple(allowed)):
        fail(
            f"default value {default!r} is not compatible with annotation "
            f"'{_get_name(annotation.raw)}'. "
            f"Expected type: {' or '.join(t.__name__ for t in annotation.python_types)}",
            value=default,
        )


def _replace_mutable_default(field: models.Field) -> None:
    """Give each model instance its own copy of a mutable default.

    The replacement can be used in migrations.
    """

    default = field.default

    if isinstance(default, dict | list | set):
        field.default = functools.partial(copy.deepcopy, default) if default else type(default)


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
        parent_metas = [getattr(base, "Meta") for base in bases if hasattr(base, "Meta")]  # noqa: B009 - ty doesn't narrow `base.Meta`
        meta = type("Meta", tuple(parent_metas[:1]), {})
        attrs["Meta"] = meta

    for key, value in kwargs.items():
        if key not in vars(meta):
            setattr(meta, key, value)
