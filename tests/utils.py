from django.db.models import Field

from dj_typed_models.models import TypedModel


def get_fields(model: type[TypedModel] | TypedModel) -> dict[str, Field]:
    return {f.name: f for f in model._meta.fields}
