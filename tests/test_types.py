import datetime
import enum
import uuid
from decimal import Decimal

from django.db import models

from dj_typed_models.decorators import typed_model
from dj_typed_models.fields import Char, Choices
from tests.utils import get_fields


def test():
    class Color(enum.Enum):
        RED = "red"
        BLUE = "blue"

    class Numbers(enum.IntEnum):
        ONE = 1
        TWO = 2

    @typed_model
    class ExampleModel:
        # Standard types
        my_str: str
        my_int: int
        my_bool: bool
        my_float: float
        my_decimal: Decimal
        my_date: datetime.date
        my_datetime: datetime.datetime
        my_time: datetime.time
        my_uuid: uuid.UUID
        my_bytes: bytes
        my_dict: dict
        my_list: list

        # Enum types
        my_enum: Color
        my_int_enum: Numbers

        # Using fields.py helpers
        my_custom_str: Char(max_length=100)
        my_custom_enum: Choices(choices=Color)

        class Meta:
            app_label = "test_app"

    fields = get_fields(ExampleModel)

    assert isinstance(fields["my_str"], models.CharField)
    assert fields["my_str"].max_length == 255

    assert isinstance(fields["my_int"], models.IntegerField)
    assert isinstance(fields["my_bool"], models.BooleanField)
    assert isinstance(fields["my_float"], models.FloatField)
    assert isinstance(fields["my_decimal"], models.DecimalField)
    assert isinstance(fields["my_date"], models.DateField)
    assert isinstance(fields["my_datetime"], models.DateTimeField)
    assert isinstance(fields["my_time"], models.TimeField)
    assert isinstance(fields["my_uuid"], models.UUIDField)
    assert isinstance(fields["my_bytes"], models.BinaryField)
    assert isinstance(fields["my_dict"], models.JSONField)
    assert isinstance(fields["my_list"], models.JSONField)

    assert isinstance(fields["my_enum"], models.CharField)
    assert fields["my_enum"].choices == [("red", "RED"), ("blue", "BLUE")]
    assert fields["my_enum"].max_length == 4

    assert isinstance(fields["my_int_enum"], models.CharField)
    assert fields["my_int_enum"].choices == [(1, "ONE"), (2, "TWO")]
    assert fields["my_int_enum"].max_length == 255

    assert isinstance(fields["my_custom_str"], models.CharField)
    assert fields["my_custom_str"].max_length == 100

    assert isinstance(fields["my_custom_enum"], models.CharField)
    assert fields["my_custom_enum"].choices == Color
