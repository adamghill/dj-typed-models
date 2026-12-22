"""Custom exceptions for dj-typed-models."""

import typing


class TypedModelError(TypeError):
    """Raised when there's a problem with a typed model definition.

    Attributes:
        model_name: Name of the model class where the error occurred
        field_name: Name of the field where the error occurred (if applicable)
        annotation: The type annotation that caused the error
        value: The value (field helper) that caused the error
    """

    def __init__(
        self,
        message: str,
        *,
        model_name: str | None = None,
        field_name: str | None = None,
        annotation: typing.Any = None,
        value: object | None = None,
    ) -> None:
        super().__init__(message)
        self.model_name = model_name
        self.field_name = field_name
        self.annotation = annotation
        self.value = value
