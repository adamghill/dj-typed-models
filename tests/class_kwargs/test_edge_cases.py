"""Tests for edge cases with class kwargs."""

from django.db import models

from dj_typed_models import TypedModel


def test_inheritance_with_kwargs():
    """Class kwargs work with model inheritance."""
    class BasePerson(TypedModel, abstract=True):
        name: str
        created_at: models.DateTimeField(auto_now_add=True)

        class Meta:
            abstract = True

    class Employee(BasePerson, db_table="employees", ordering=["name"]):
        employee_id: str
        salary: models.DecimalField()

        class Meta:
            app_label = "test_app"

    assert Employee._meta.db_table == "employees"
    assert Employee._meta.ordering == ["name"]
    assert Employee._meta.app_label == "test_app"
    assert Employee._meta.abstract is False


def test_inheritance_preserves_base_fields():
    """Inheritance with kwargs preserves base class fields."""
    class BasePerson(TypedModel, abstract=True):
        name: str

        class Meta:
            abstract = True

    class Employee(BasePerson, db_table="employees"):
        employee_id: str

        class Meta:
            app_label = "test_app"

    field_names = {f.name for f in Employee._meta.get_fields()}
    assert "name" in field_names
    assert "employee_id" in field_names
