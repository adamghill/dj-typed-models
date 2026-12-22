"""Tests for file fields."""

import pytest
from django.db import models
from django.db.models.fields.files import FieldFile, ImageFieldFile

from dj_typed_models import File, FilePath, Image, TypedModel, TypedModelError


def test_file_helper():
    class FileModel(TypedModel, app_label="test_app"):
        file: FieldFile = File(upload_to="files", blank=True)

    field = FileModel._meta.get_field("file")

    assert type(field) is models.FileField
    assert field.upload_to == "files"
    assert field.blank


def test_image_helper():
    class ImageModel(TypedModel, app_label="test_app"):
        image: ImageFieldFile = Image(upload_to="images", width_field="width")
        width: int = 0

    field = ImageModel._meta.get_field("image")

    assert type(field) is models.ImageField
    assert field.width_field == "width"


def test_file_path_helper():
    class FilePathModel(TypedModel, app_label="test_app"):
        path: str = FilePath(path="/files", recursive=True)

    field = FilePathModel._meta.get_field("path")

    assert type(field) is models.FilePathField
    assert field.recursive


def test_annotation_only():
    class BareFileModel(TypedModel, app_label="test_app"):
        file: FieldFile
        image: ImageFieldFile

    assert type(BareFileModel._meta.get_field("file")) is models.FileField
    assert type(BareFileModel._meta.get_field("image")) is models.ImageField


def test_nullable_file_raises_error():
    with pytest.raises(TypedModelError, match="can be empty but not None"):

        class NullableFileModel(TypedModel, app_label="test_app"):
            file: FieldFile | None = File()


def test_file_annotated_as_str_raises_error():
    with pytest.raises(TypedModelError, match="Expected FieldFile"):

        class StrFileModel(TypedModel, app_label="test_app"):
            file: str = File()
