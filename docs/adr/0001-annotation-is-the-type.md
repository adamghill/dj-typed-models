# 0001. The annotation is the type, and the value is configuration

Status: Accepted · 2026-12-21

## Context
Type checkers can't tell the type of `name = models.CharField()` without a plugin, and only mypy
has plugins. The annotation can hold the type, but the field's options need a place too.

## Decision
`name: str = Char(max_length=50)`. The annotation is always the Python type. The value is a default
or a helper, whose declared return type is the Python type even though it returns a Django field.
`dataclass_transform` makes type checkers check the constructor.

## Consequences
- ty, pyright and mypy all understand the fields without a plugin.
- The helpers' return types aren't true, so `src` needs casts, and class attributes such as
  `Person.name` have the wrong type.
- What Django adds by itself (`author_id`, `id` as an argument) is unknown to type checkers.
- A many-to-many attribute is a manager, which has no Python type. See [0004](0004-many.md).

## Alternatives considered
- `name: Annotated[str, FieldParams(max_length=50)]`: true types, but harder to read and write.
- `name: Char(max_length=50)`: a call isn't a valid annotation to type checkers.
