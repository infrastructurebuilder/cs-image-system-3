# Data model: GOALS.md and where progress lives

## The founding statement

`GOALS.md` from "## Purpose" to the end: the operator's own text,
changed only by the operator. This feature kept it word for word,
typos included (FR-001). *(2026-12-09: the operator has since amended
it (T022).)* Its opening, before "## Purpose", says what the
document is and links to the two owners of progress; it holds no table
or line of implemented, deferred or not done (FR-002).

## A requirement's progress

| Owner | Holds | For |
| --- | --- | --- |
| `docs/DESIGN.md` §1 | one row per requirement `GOALS.md` states: how the design meets it, what is deferred, with the section holding its ruling | a reader asking how far the system has got |
| `docs/DESCRIPTION.md` "Known limits" | what the system does not do, the purpose among it | a reader deciding whether to use the system |

Each requirement's progress is stated once. Where the two meet (Azure,
the purpose), one states it and the other links to it. The rows §1
gains are in [research.md](research.md) R1.

## A specification's line

`**Advances (GOALS.md)**: <requirement> | none: <why>`, a header line
after **Users served**, required of specifications written after the
amendment
([contracts/constitution-amendment.md](contracts/constitution-amendment.md)).
