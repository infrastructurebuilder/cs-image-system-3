# Research: GOALS.md states what the system is for, and nothing of how far it has got

Measured on `feature/017-goals-founding-requirements` at `e834ab4a`,
2026-12-04.

## R1. What the status table says that its two owners do not

`GOALS.md`'s table ("How the goals stand", lines 14-31) has 16 rows.
`docs/DESIGN.md` §1 has 11 rows reading the same requirements against
the design, and `docs/DESCRIPTION.md`'s "Known limits" lists what the
system does not do. Row by row:

| `GOALS.md` row | Stated today in | Gap |
| --- | --- | --- |
| Purpose: an image correct for an HPC model, formally released (**not done**) | "Known limits", "No model image exists yet" | none: Known limits owns it |
| Debugging an image: an instance someone logs in to | nowhere in §1 (§2c, §2d N9, §3F1 hold the rulings) | **missing from §1** |
| Storage of various types | §1 "Storage lifecycle" | none |
| Images for AWS, GCP, Azure, containers; base distinct from instance | §1 "Base vs instance images" (Azure a future plugin) | none |
| Base images: local administrative access | nowhere in §1 (§2d) | **missing from §1** (one row with "Debugging" covers both) |
| Instance images belong to a group; image-artifact access deferred | §1 "launching instances" names group ownership; the artifact's read/write/execute deferral is in §2 (~59) and §3H, not §1 | **partial** |
| Lifecycles in order, each state-managed, applies gated | §1 "Meta-workflow" | none |
| CLI, headless, CI/CD | §1 "CLI-only" | none |
| Entirely plugin-based; "the core still knows the built-in providers by name in a few modules" | §1 "Entirely plugin-based" (no such caveat) | **to verify**: carry the caveat to §1 only if a search of the core shows it is still true |
| YAML config in its own repository; other configuration sources deferred | §1 two rows; the deferral is in §3B (~593, "sources are deferred (§H)") | **partial**: §1 does not say other sources are deferred |
| Users and groups, each a plugin; LDAP, AD, local files deferred | §1 "Identity lifecycle" ("Other providers are future plugins") | none |
| IaC formats; CloudFormation deferred | §1 "IaC output" | none |
| Idempotency; meta-workflow; clean slate | §1 "Full + lifecycle idempotency", "Meta-workflow" | none |
| Upgrades are intentional (the pin file) | nowhere in §1 (§3F5) | **missing from §1** |
| Base images define the identity types | nowhere in §1 (§3F1) | **missing from §1** |
| Modifications: shell and ansible | nowhere in §1 (§3M2) | **missing from §1** |

**Decision**: `docs/DESIGN.md` §1 gains four rows (debugging and local
admin access; upgrades are intentional; base images define the types;
modifications) and two widened rows (image access by group, with the
artifact's access deferred; configuration from a git repository, other
sources deferred), each citing the section that holds its ruling, as
the table's evidence column did. The purpose row stays with "Known
limits", and §1 gains one row pointing there, so §1 reads every
requirement `GOALS.md` states. The plugin-based caveat is carried only
if true (R2).

**Rationale**: §1 already is the table of each requirement against the
design; it lacks only the rows the founding body states and §1 never
took. One owner per requirement's progress (Principle VIII).

**Alternatives rejected**: keeping the table in `GOALS.md` and dropping
§1's (§1 is cited by the code and by `GOALS.md` itself as "in more
detail"); moving everything into "Known limits" (it lists only what is
not done, for a reader deciding whether to use the system).

## R2. The "core knows the providers by name" caveat

To verify at implementation by a search of the core (contract, kit,
engine, system) for provider names in code rather than docstrings: if
the core still names a provider, §1's plugin row says where; if not, the
caveat is dropped with the table (it was a status, and it would be
false). Specification 011 and the stage that made the core name no
runtime suggest it no longer holds; the search decides.

## R3. Where `GOALS.md` is described elsewhere

- `README.md:21`: "what it is for and the properties it keeps": true
  after the change; unchanged.
- `docs/OPERATIONS.md` (~5111): "the target goals the system is measured
  against": reads as progress; becomes "what the system is for: its
  founding requirements, kept verbatim; how far each stands is
  `DESIGN.md` §1".
- `docs/DESIGN.md:5`, "It is derived from GOALS.md", and §1's opening:
  true; unchanged.
- Code and test comments citing `GOALS.md` by section ("5.5",
  "Meta-workflow"): they cite the body, which does not change.

## R4. The constitution amendment (FR-004, clarified "C with B2")

**Decision**: Principle I gains a paragraph, and the version moves
1.3.0 -> 1.4.0 (MINOR: a principle materially expanded), with a new
entry at the head of the Sync Impact Report. The text is in
[contracts/constitution-amendment.md](contracts/constitution-amendment.md).
The line a specification carries is a header line beside **Users
served**, in the form given there.

**Rationale**: Principle I already holds the parallel rule for the user
served ("Every specification MUST name the user it serves ... Work that
serves none of them MUST state its reason"); the new rule has the same
shape, so it sits beside it.

**Alternatives rejected**: a new principle XI (the rule is an aspect of
"Purpose first", not a principle of its own); the Development Workflow
section (it governs how work flows, not what a specification states).

## R5. The spec template

**Decision**: the spec template (`.specify/templates/spec-template.md`)
is not changed. **Rationale**: Spec Kit owns the template and may
replace it when it is upgraded; the constitution is read at run time by
`/speckit-specify`, `/speckit-plan` and `/speckit-analyze`, and Review
(Governance) already checks a specification against Principle I before
it is planned. **Alternative**: a placeholder line in the template, at
the cost of re-applying it after every Spec Kit upgrade.

## R6. Acceptance

A documents-only change: the documentation tests and the lint (the
operator's rule for markdown-only changes), plus three commands: no
status statement left in `GOALS.md`, its body identical to the body at
`develop`, and every requirement found in `docs/DESIGN.md` §1
(quickstart). No test asserts a document's prose (Constitution IX), so
no test is added.
