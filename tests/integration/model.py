import typing

from dj_typed_models import TypedModel


class BaseClassModel(TypedModel):
    title: str
    description: typing.Optional[str] = "No description"  # noqa: UP045


reveal_type(BaseClassModel.__init__)  # noqa: F821
