"""Tests for method preservation through class transformation."""

from dj_typed_models import TypedModel


def test_str_method_preserved():
    """__str__ method is preserved."""

    class StrMethodModel(TypedModel):
        name: str

        def __str__(self):
            return f"StrMethodModel: {self.name}"

        class Meta:
            app_label = "test_app"

    instance = StrMethodModel(name="test")
    assert str(instance) == "StrMethodModel: test"


def test_custom_methods_preserved():
    """Custom methods are preserved."""

    class CustomMethodModel(TypedModel):
        name: str
        age: int

        def get_display_name(self):
            return f"{self.name} ({self.age})"

        @classmethod
        def create_adult(cls, name):
            return cls(name=name, age=18)

        @property
        def is_adult(self):
            return self.age >= 18

        class Meta:
            app_label = "test_app"

    instance = CustomMethodModel(name="John", age=25)
    assert instance.get_display_name() == "John (25)"
    assert instance.is_adult is True

    adult = CustomMethodModel.create_adult("Jane")
    assert adult.name == "Jane"
    assert adult.age == 18
