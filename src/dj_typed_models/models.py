import typing

from django.db import models
from django.db.models.base import ModelBase as DjangoModelBase

from dj_typed_models.errors import TypedModelError
from dj_typed_models.utils import (
    convert_unannotated_fields,
    inject_meta_options,
    process_annotations,
)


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

    class Meta:
        abstract = True


# Simple alias for convenience
Model = TypedModel
