# Architecture decision records

An ADR records a choice between alternatives. Bug fixes live in commit messages, and the rules they
left behind live in `AGENTS.md`.

| # | Decision | Status |
| --- | --- | --- |
| 0001 | [The annotation is the type, and the value is configuration](0001-annotation-is-the-type.md) | Accepted |
| 0002 | [Only quoted names can refer to models that are defined later](0002-quoted-names-are-lazy.md) | Accepted |
| 0003 | [Meta options are class arguments, not a decorator](0003-class-arguments-for-meta.md) | Accepted |
| 0004 | [Many-to-many relationships are annotated with `Many`](0004-many.md) | Accepted |
| 0005 | [Enum fields return members of the enum](0005-enum-values.md) | Accepted |
| 0006 | [`\| None` sets `null`, and an empty default sets `blank`](0006-null-and-blank.md) | Accepted |
