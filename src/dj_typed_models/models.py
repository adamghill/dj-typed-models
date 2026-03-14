import typing

from django.db import models
from django.db.models.base import ModelBase as DjangoModelBase

from dj_typed_models.utils import (
    convert_unannotated_fields,
    inject_meta_options,
    process_annotations,
)

try:
    from typing_extensions import dataclass_transform
except ImportError:
    from typing import dataclass_transform  # type: ignore[assignment]


class TypedModelBase(DjangoModelBase):
    """Metaclass that converts type hints to Django fields before ModelBase processes them."""

    def __new__(cls, name, bases, attrs, **kwargs):
        # Skip for the base Model class itself to avoid recursion/infinite loop
        # We check both name and the presence of TypedModelBase in bases (via super().__new__)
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

        # Convert unannotated field assignments to annotations
        convert_unannotated_fields(attrs, annotations)

        # Create Django fields from annotations
        process_annotations(attrs, annotations)

        # Handle Meta class and app_label
        inject_meta_options(attrs, kwargs)

        return super().__new__(cls, name, bases, attrs, **kwargs)


@typing.dataclass_transform(kw_only_default=True)
class TypedModel(models.Model, metaclass=TypedModelBase):
    """Base class for Django models with kwarg intellisense."""

    class Meta:
        abstract = True
