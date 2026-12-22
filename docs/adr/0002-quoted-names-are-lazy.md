# 0002. Only quoted names can refer to models that are defined later

Status: Accepted · 2026-12-21

## Context
A model can refer to one that is defined later. On Python 3.14, annotations are evaluated lazily,
so an undefined name in one can be a later model or a typo.

## Decision
A quoted name that isn't defined becomes a lazy reference, which Django resolves. An undefined name
without quotes raises `TypedModelError`. A model's own name never needs quotes where Python allows
that.

With `from __future__ import annotations` all annotations are strings. The original quotes are
still inside the string, so the rule is the same.

## Consequences
- `name: strr` is an error when the class is created. `name: "strr"` is found by
  `manage.py check`.
- The rule is the same on every Python version.
- Ruff's `UP037` can remove the quotes. The model then raises an error.

## Alternatives considered
- Treat every undefined name as a model: a typo in `str` becomes a foreign key.
- Never allow undefined names: circular relationships would need `ForeignKey("app.Model")` and an
  annotation of `Any`.
