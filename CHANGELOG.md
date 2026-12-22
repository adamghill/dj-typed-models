# Changelog

## Unreleased

The first release.

- Add `TypedModel`, which creates Django fields from type annotations.
- Add helpers, such as `Char` and `ForeignKey`, to configure fields.
- Add `Meta` options as class arguments.
- Add `help_text` from the string after a field.
- Add references to models that are defined later, with quotes.
- Add `TypedModelError` for mistakes in a model, such as a default that doesn't match its annotation.
