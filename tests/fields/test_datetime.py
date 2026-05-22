"""Tests for datetime field types: DateTime, Date, Time, Duration."""

import datetime
from datetime import date, time, timedelta
from datetime import datetime as dt

from django.db import models

from dj_typed_models import TypedModel
from dj_typed_models.fields import Date, DateTime, Duration, Time


def test_datetime_field_creates_datetimefield():
    class DateTimeModel(TypedModel):
        created_at: dt = DateTime()

        class Meta:
            app_label = "test_app"

    field = DateTimeModel._meta.get_field("created_at")
    assert isinstance(field, models.DateTimeField)


def test_datetime_field_with_callable_default():
    class DateTimeCallableModel(TypedModel):
        created_at: dt = DateTime(default=dt.now)

        class Meta:
            app_label = "test_app"

    field = DateTimeCallableModel._meta.get_field("created_at")
    assert field.default == dt.now


def test_datetime_field_with_auto_now():
    class DateTimeAutoNowModel(TypedModel):
        updated_at: dt = DateTime(auto_now=True)

        class Meta:
            app_label = "test_app"

    field = DateTimeAutoNowModel._meta.get_field("updated_at")
    assert field.auto_now is True


def test_datetime_field_with_auto_now_add():
    class DateTimeAutoNowAddModel(TypedModel):
        created_at: dt = DateTime(auto_now_add=True)

        class Meta:
            app_label = "test_app"

    field = DateTimeAutoNowAddModel._meta.get_field("created_at")
    assert field.auto_now_add is True


def test_date_field_creates_datefield():
    class DateFieldModel(TypedModel):
        birth_date: date = Date()

        class Meta:
            app_label = "test_app"

    field = DateFieldModel._meta.get_field("birth_date")
    assert isinstance(field, models.DateField)


def test_date_field_with_callable_default():
    class DateCallableModel(TypedModel):
        birth_date: date = Date(default=date.today)

        class Meta:
            app_label = "test_app"

    field = DateCallableModel._meta.get_field("birth_date")
    assert field.default == date.today


def test_time_field_creates_timefield():
    class TimeFieldModel(TypedModel):
        start_time: time = Time()

        class Meta:
            app_label = "test_app"

    field = TimeFieldModel._meta.get_field("start_time")
    assert isinstance(field, models.TimeField)


def test_time_field_with_default():
    class TimeDefaultModel(TypedModel):
        start_time: time = Time(default=time(12, 0))

        class Meta:
            app_label = "test_app"

    field = TimeDefaultModel._meta.get_field("start_time")
    assert field.default == time(12, 0)


def test_duration_field_creates_durationfield():
    class DurationFieldModel(TypedModel):
        duration: timedelta = Duration()

        class Meta:
            app_label = "test_app"

    field = DurationFieldModel._meta.get_field("duration")
    assert isinstance(field, models.DurationField)


def test_duration_field_with_default():
    class DurationDefaultModel(TypedModel):
        duration: timedelta = Duration(default=timedelta(hours=1))

        class Meta:
            app_label = "test_app"

    field = DurationDefaultModel._meta.get_field("duration")
    assert field.default == timedelta(hours=1)
