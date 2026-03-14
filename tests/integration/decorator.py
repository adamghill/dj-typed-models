import typing

from dj_typed_models.decorators import typed_model


@typed_model
class DecoratedModel:
    name: str
    age: int = 10
    bio: typing.Optional[str] = None  # noqa: UP045


reveal_type(DecoratedModel.__init__)  # noqa: F821
