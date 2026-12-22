# 0003. Meta options are class arguments, not a decorator

Status: Accepted · 2026-12-21

## Context
An inner `Meta` class isn't checked or completed by editors. An earlier version of this library
used a decorator: `@model(db_table="people")`.

## Decision
`class Person(TypedModel, db_table="people")`. An inner `Meta` still works, and its own options win.

## Consequences
- Editors can complete the options from `TypedModel.__init_subclass__`.
- Only ty reports a wrong value. pyright and mypy don't check them.

## Alternatives considered
- A decorator that adds the `Model` base class: Python has no intersection types, so type checkers
  lose `Person.objects` and `person.save()`.
- A decorator on a `TypedModel` subclass: it runs after Django has already read `Meta`.
