from dj_typed_models.decorators import typed_model
from tests.utils import get_fields


def test_model_options_decorator():
    @typed_model(db_table="custom_table", ordering=["name"], app_label="tests")
    class CustomModel:
        name: str

    assert CustomModel._meta.db_table == "custom_table"
    assert CustomModel._meta.ordering == ["name"]


def test_model_options_decorator_with_existing_meta():
    @typed_model(db_table="decorator_table", ordering=["name"])
    class OverriddenModel:
        name: str

        class Meta:
            db_table = "meta_table"
            app_label = "test_app"

    # Meta should override decorator options
    assert OverriddenModel._meta.db_table == "meta_table"
    assert OverriddenModel._meta.ordering == ["name"]
    assert OverriddenModel._meta.app_label == "test_app"


def test_model_decorator_no_parens():
    @typed_model
    class NormalModel:
        name: str

        class Meta:
            app_label = "test_app"

    assert NormalModel._meta.app_label == "test_app"
    fields = get_fields(NormalModel)
    assert "name" in fields


def test_model_explicit_options():
    @typed_model(
        db_table="explicit_table",
        verbose_name="Explicit Model",
        ordering=["-name"],
        abstract=False,
        app_label="tests",
    )
    class ExplicitModel:
        name: str

    assert ExplicitModel._meta.db_table == "explicit_table"
    assert ExplicitModel._meta.verbose_name == "Explicit Model"
    assert ExplicitModel._meta.ordering == ["-name"]
    assert ExplicitModel._meta.abstract is False
