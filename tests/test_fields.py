import uuid

from django.db import models

from dj_typed_models import TypedModel
from dj_typed_models.fields import UUID, Boolean, Char, Decimal, ForeignKey, Integer, ManyToMany, OneToOne


def test_scalar_field_sentinels() -> None:
    class ScalarModel(TypedModel):
        name: str = Char(max_length=150)
        age: int = Integer(default=18)
        is_active: bool = Boolean(default=True)
        price: float = Decimal(max_digits=10, decimal_places=2)
        uid: uuid.UUID = UUID(primary_key=True, default=uuid.uuid4)

        class Meta:
            app_label = "test_app"

    fields = {f.name: f for f in ScalarModel._meta.fields}

    assert isinstance(fields["name"], models.CharField)
    assert fields["name"].max_length == 150

    assert isinstance(fields["age"], models.IntegerField)
    assert fields["age"].default == 18

    assert isinstance(fields["is_active"], models.BooleanField)
    assert fields["is_active"].default is True

    assert isinstance(fields["price"], models.DecimalField)
    assert fields["price"].max_digits == 10
    assert fields["price"].decimal_places == 2

    assert isinstance(fields["uid"], models.UUIDField)
    assert fields["uid"].primary_key is True
    assert fields["uid"].default == uuid.uuid4


def test_nullable_sentinel() -> None:
    class NullableModel(TypedModel):
        bio: str | None = Char(max_length=50)

        class Meta:
            app_label = "test_app"

    fields = {f.name: f for f in NullableModel._meta.fields}

    assert isinstance(fields["bio"], models.CharField)
    assert fields["bio"].null is True
    assert fields["bio"].max_length == 50


def test_foreign_key_auto_infer() -> None:
    class FKAuthor(TypedModel):
        name: str

        class Meta:
            app_label = "test_app"

    class FKPost(TypedModel):
        author: FKAuthor

        class Meta:
            app_label = "test_app"

    fields = {f.name: f for f in FKPost._meta.get_fields()}
    assert isinstance(fields["author"], models.ForeignKey)
    assert fields["author"].remote_field.model is FKAuthor


def test_foreign_key_sentinel() -> None:
    class FKSentinelCategory(TypedModel):
        name: str

        class Meta:
            app_label = "test_app"

    class FKSentinelArticle(TypedModel):
        category: FKSentinelCategory = ForeignKey(on_delete=models.PROTECT, related_name="articles")

        class Meta:
            app_label = "test_app"

    fields = {f.name: f for f in FKSentinelArticle._meta.get_fields()}
    assert isinstance(fields["category"], models.ForeignKey)
    assert fields["category"].remote_field.on_delete is models.PROTECT


def test_nullable_foreign_key() -> None:
    class NullableFKTag(TypedModel):
        name: str

        class Meta:
            app_label = "test_app"

    class NullableFKItem(TypedModel):
        tag: NullableFKTag | None = ForeignKey(on_delete=models.SET_NULL)

        class Meta:
            app_label = "test_app"

    fields = {f.name: f for f in NullableFKItem._meta.get_fields()}
    assert isinstance(fields["tag"], models.ForeignKey)
    assert fields["tag"].null is True


def test_many_to_many_auto_infer() -> None:
    class M2MAutoLabel(TypedModel):
        name: str

        class Meta:
            app_label = "test_app"

    class M2MAutoDocument(TypedModel):
        labels: list[M2MAutoLabel]

        class Meta:
            app_label = "test_app"

    fields = {f.name: f for f in M2MAutoDocument._meta.get_fields()}
    assert isinstance(fields["labels"], models.ManyToManyField)


def test_many_to_many_sentinel() -> None:
    class M2MSentinelSkill(TypedModel):
        name: str

        class Meta:
            app_label = "test_app"

    class M2MSentinelPerson(TypedModel):
        skills: list[M2MSentinelSkill] = ManyToMany(related_name="people")

        class Meta:
            app_label = "test_app"

    fields = {f.name: f for f in M2MSentinelPerson._meta.get_fields()}
    assert isinstance(fields["skills"], models.ManyToManyField)


def test_one_to_one_sentinel() -> None:
    class O2OProfile(TypedModel):
        bio: str

        class Meta:
            app_label = "test_app"

    class O2OUser(TypedModel):
        profile: O2OProfile = OneToOne(on_delete=models.CASCADE)

        class Meta:
            app_label = "test_app"

    fields = {f.name: f for f in O2OUser._meta.get_fields()}
    assert isinstance(fields["profile"], models.OneToOneField)
