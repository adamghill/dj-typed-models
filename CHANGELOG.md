# Changelog

## Unreleased

The first release.

- Add `TypedModel`, which creates Django fields from type annotations.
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
