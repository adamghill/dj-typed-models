# 0005. Enum fields return members of the enum

Status: Accepted · 2026-12-22

## Context
Django loads a field with `choices` as a plain `str` or `int`. With `status: Status`, type checkers
accept `product.status.label`, which then fails. That breaks
[0001](0001-annotation-is-the-type.md).

## Decision
Values from the database, forms, `full_clean` and fixtures become members of the enum. This is done
by setting `from_db_value`, `to_python` and `value_from_object` on the field instance.

## Consequences
- This differs from plain Django, but migrations and stored values are the same.
- `values()`, `values_list()` and aggregates return members too.
- A stored value that isn't in the enum is returned unchanged, so an old row can still be loaded.
- Assigning a plain value, `product.status = "live"`, doesn't convert it. Type checkers report it.
- Migrations use the plain field, so `RunPython` code gets a `str` or an `int`.

## Alternatives considered
- A subclass of the field: it would end up in migrations, or have to hide itself from them.
- A descriptor that converts on assignment: slower for every access, and `values()` skips it.
- Annotating with `str`: accurate, but loses the enum.
