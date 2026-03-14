from django.db import models

from dj_typed_models import TypedModel


class ExampleModel(TypedModel):
    name: str
    age: int = 10

    class Meta:
        app_label = "tests"


def test_fields():
    # Force creation of the model to ensure metaclass runs
    # (Django models are created upon definition, but we just want to check fields)
    fields = {f.name: f for f in ExampleModel._meta.get_fields()}

    assert "name" in fields
    assert isinstance(fields["name"], models.CharField)
    assert fields["name"].max_length == 255

    assert "age" in fields
    assert isinstance(fields["age"], models.IntegerField)
    assert fields["age"].default == 10


def test_instantiation():
    instance = ExampleModel(name="test", age=20)
    assert instance.name == "test"
    assert instance.age == 20


def test_default():
    instance = ExampleModel(name="test")
    assert instance.name == "test"
    assert instance.age == 10
