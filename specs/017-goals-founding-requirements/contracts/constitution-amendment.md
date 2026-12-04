# Contract: the constitution amendment, 1.3.0 -> 1.4.0

The operator makes this amendment (Governance); the text below is the
draft the implementation applies on the operator's word.

## Principle I, after the change

> ### I. Purpose first
>
> The system exists to deliver machine images that are correct for a given
> HPC model and formally released. Every specification MUST name the user
> it serves from the list above. Work that serves none of them MUST state
> its reason in its specification.
>
> The system's founding requirements are [GOALS.md](../../GOALS.md): what
> the system is for and the properties it keeps, kept verbatim; how far
> each stands is recorded in `docs/DESIGN.md` §1. Every specification
> written from version 1.4.0 on MUST name the `GOALS.md` requirement
> it advances, or say that it advances none and why; those written
> before are not changed for it.
>
> Rationale: the platform's mechanisms were built and proven long before
> its first real payload; a named user and a named requirement keep work
> pointed at the payload.

The first paragraph is unchanged. The second is new. The rationale gains
"and a named requirement".

## The line a specification carries

A header line, after **Users served**:

```markdown
**Advances (GOALS.md)**: <the requirement, by its heading in GOALS.md>
```

or, when it advances none:

```markdown
**Advances (GOALS.md)**: none: <why the work is still done>
```

The rule applies to specifications written after the amendment
(017 is the first); 001 to 016 are not changed.

## The version and the report

- `**Version**: 1.4.0 | **Ratified**: 2026-11-16 | **Last Amended**: <the amendment's date>`
- A new entry at the head of the Sync Impact Report: version change
  1.3.0 -> 1.4.0; bump MINOR (a principle materially expanded); the
  operator's words ("C with B2"); modified principle: I; added
  sections: none; templates: none modified (they read the constitution
  at run time; research R5); deferred items: none. The previous entry
  moves under "Earlier amendments".

## specs/README.md

Its opening gains, after its first paragraph:

> Specifications draw from the system's founding requirements,
> [GOALS.md](../GOALS.md); each names the requirement it advances, or
> says it advances none and why (the constitution's Principle I).
