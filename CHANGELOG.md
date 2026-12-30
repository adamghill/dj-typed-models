# Changelog

## Unreleased

## 0.1.1

- Add support for Python 3.15.

## 0.1.0

The first release. It supports Python 3.11+ and Django 5.2+, and it's experimental: the API may change before 1.0.

- Add `TypedModel`, which creates Django fields from type annotations.
- Add support for ty, pyright and mypy without a plugin: they know the type of each field and check constructor
  arguments.
- Add helpers, such as `Char` and `ForeignKey`, to configure fields.
- Add `Many`, the type of a many-to-many relationship.
- Add `GenericForeignKey`, annotated with the models that it can point to.
- Add `CompositePrimaryKey`, annotated with a tuple.
- Add enum fields, whose values are members of the enum when they are loaded.
- Add `Meta` options as class arguments.
- Add `null=True` from `| None`, and `blank=True` from an empty default such as `None`, `""` or `{}`.
- Add `help_text` from the string after a field.
- Add references to models that are defined later, with quotes.
- Add `TypedModelError` for mistakes in a model, such as a default that doesn't match its annotation, or a field
  that hides the module in its annotation.
