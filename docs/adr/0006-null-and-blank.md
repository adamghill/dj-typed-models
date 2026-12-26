# 0006. `| None` sets `null`, and an empty default sets `blank`

Status: Accepted · 2026-12-25

## Context
`null` (the database can store NULL) and `blank` (a form can be left empty) are separate options.
Only `= ""` set `blank`, so `year: int | None = None` was still required in forms and the admin.
A form with the default of `settings: dict = {}` didn't validate, because Django counts `{}` as empty.

## Decision
The annotation decides `null`, and the default decides `blank`:

| | Required in forms | Optional in forms |
| --- | --- | --- |
| Never NULL | `name: str` | `name: str = ""` |
| Can be NULL | `year: int \| None` | `year: int \| None = None` |

A default is empty if it's in the field's `empty_values`, or is `dict` or `list`. `blank` in a helper
always wins.

## Consequences
- All four combinations can be written without a helper.
- `0` and `False` aren't empty, so `rating: int = 0` is required in forms.
- `= None` isn't added to migrations as `default=None`, because Django already uses None.
- `year: int | None = Integer()` stays required in forms, because it has no default.

## Alternatives considered
- `| None` sets both: shorter, but then a field that is nullable and required needs a helper, and
  the annotation decides more than the type.
- Never set `blank`: explicit, but most optional fields would need a helper.
