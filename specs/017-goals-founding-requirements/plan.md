# Implementation Plan: GOALS.md states what the system is for, and nothing of how far it has got

**Branch**: `feature/017-goals-founding-requirements` | **Date**: 2026-12-04 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/017-goals-founding-requirements/spec.md`

## Summary

`GOALS.md` loses its status table and keeps its founding body word for
word; its opening says what it is and points to `docs/DESIGN.md` §1 and
"Known limits". Before the table goes, §1 gains the rows it never took
(debugging and local admin access, upgrades are intentional, base
images define the types, modifications, the purpose pointing to "Known
limits") and widens two (image access by group with the artifact's
access deferred; configuration sources other than git deferred), each
citing the section that holds its ruling (research R1). The
constitution's Principle I names `GOALS.md` as the founding
requirements and requires each later specification to name the
requirement it advances, or say it advances none and why: version
1.4.0, the operator's amendment (R4,
[contracts/constitution-amendment.md](contracts/constitution-amendment.md));
`specs/README.md`'s opening says the same, and 017 carries the line
first.

## Technical Context

**Language/Version**: Markdown only
**Primary Dependencies**: none
**Storage**: none
**Testing**: the documentation tests (`tests/test_docs_contract.py`,
`tests/test_docs_parity.py`) and `just lint`; the quickstart's commands
**Target Platform**: the repository's documents
**Project Type**: documents and the constitution
**Performance Goals**: none
**Constraints**: the founding body verbatim; no code, test, emission or
version of a package changes; the amendment is the operator's
*(2026-12-09: held in the first round (T014). The body is the
operator's own text, changed only by the operator, who has since
amended it (T022); the second round, following T022 (a), changed three
docstrings that cite `GOALS.md` by number (T024), with no change in
behaviour.)*
**Scale/Scope**: `GOALS.md`, `docs/DESIGN.md` §1, `docs/OPERATIONS.md`
(one line), the constitution (Principle I and its report),
`specs/README.md` (its opening), 017's spec (its line)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | How the plan meets it | Result |
| --- | --- | --- |
| I. Purpose first | Serves a plugin author, an adopting team and operators; maintainers with the reason stated (Principle VIII). After the amendment it carries its own **Advances** line: none, and why | Pass |
| II. Acceptance is executable | The quickstart's four commands and the documentation tests and lint | Pass |
| III. Nothing irreversible by default | Documents only | Pass |
| IV. The emission is the contract with the past | No emission changes | Pass |
| V. Public by construction | No secret | Pass |
| VI. Layers and no interference | No code | Pass |
| VII. Budget, subtraction | Below | Pass |
| VIII. One source per fact | The point of the feature: one owner per requirement's progress | Pass |
| IX. Tests guard behaviour | No test asserts a document's prose; none added | Pass |
| X. What a change makes false | Listed below | Pass |

**Re-check after design**: still passes. The amendment changes
Principle I itself; the Governance section's process (the operator's,
a version bump, the report) is followed.

### Budget (Principle VII)

| Measure | Today | Expected | Reason for any growth |
| --- | --- | --- | --- |
| Source lines | unchanged | 0 | documents only |
| Workspace packages | 18 | 18 | none |
| Contract protocol members | unchanged | 0 | none |
| Test lines | unchanged | 0 | none |
| `GOALS.md` | 203 lines | about -20 | the table and its preface leave |
| `docs/DESIGN.md` §1 | 11 rows | +5 rows, 2 widened | the rows the table held and §1 lacked |

### Statements this change makes false (Principle X)

- `docs/OPERATIONS.md` (~5111): `GOALS.md` as "the target goals the
  system is measured against" (R3).
- Any document that sends a reader to `GOALS.md` for what is
  implemented or deferred (a search at implementation; none found
  beyond the line above).
- `docs/DESCRIPTION.md`'s "Known limits" wherever it restates a
  requirement's state that §1 now states (Azure, the purpose): one keeps
  it, the other links (tasks T006).
- The constitution's Principle I and its version line; its Sync Impact
  Report gains the entry.

## Decisions in this plan

Each is the operator's to change; the default is taken unless said.

- **D1. Where the progress moves** (R1). **Default**: `docs/DESIGN.md`
  §1 gains the missing rows; "Known limits" keeps the purpose.
- **D2. The plugin-based caveat** (R2). **Default**: carried to §1 only
  if a search of the core shows it still true; dropped otherwise.
- **D3. The amendment's text and place** (R4). **Default**: a paragraph
  in Principle I and the rationale's "and a named requirement", as the
  contract drafts it; the line a specification carries is
  `**Advances (GOALS.md)**: ...` after **Users served**. Applied only on
  the operator's word.
- **D4. The spec template** (R5). **Default**: unchanged.

## Project Structure

### Documentation (this feature)

```text
specs/017-goals-founding-requirements/
├── spec.md
├── plan.md              # this file
├── research.md          # R1-R6
├── data-model.md        # the founding statement, the owners of progress, the line
├── quickstart.md        # the proof
├── contracts/
│   └── constitution-amendment.md
├── checklists/requirements.md
└── tasks.md             # /speckit-tasks
```

### Files changed

```text
GOALS.md                          # the opening rewritten, the table gone, the body left alone
docs/DESIGN.md                    # §1: five rows gained, two widened
docs/DESCRIPTION.md               # "Known limits": where it meets §1, one states and the other links
docs/OPERATIONS.md                # the GOALS.md line
.specify/memory/constitution.md   # Principle I, 1.4.0, the report (the operator's word)
specs/README.md                   # the opening's sentence
specs/017-goals-founding-requirements/spec.md   # its Advances line
```

**Structure Decision**: documents only; no package, test or template
changes. *(2026-12-09: held in the first round (T014); the second
round, following T022 (a), changed three docstrings that cite
`GOALS.md` by number (T024), with no change in behaviour.)*

## Delivery order

1. `docs/DESIGN.md` §1 gains and widens its rows (R1), the caveat
   decided by the search (R2).
1a. §1 read against `docs/DESCRIPTION.md`'s "Known limits": where both
   state one requirement's state, one keeps it and the other links
   (tasks T006).
2. `GOALS.md`'s opening rewritten and its table removed; the body
   compared word for word.
3. `docs/OPERATIONS.md`'s line; `specs/README.md`'s sentence; 017's
   **Advances** line.
4. The constitution amendment, on the operator's word.
5. The documentation tests, lint, the quickstart; converge; merge.

No release is named: nothing published changes (the definition of
done's item 5 is recorded as not applying, with this reason).

## Complexity Tracking

No violation to justify.

## Definition of done (constitution 1.4.0 once amended)

`/speckit-tasks` ends the task list with these, each with a record:

1. `/speckit-converge` after the last implementation task, and every
   task it appends done.
2. The quickstart walked on the final documents, each result recorded.
3. The squash-merge of `feature/017-goals-founding-requirements` into
   `develop`, the branch kept, its CI passing.
4. No release (nothing published changes), recorded as not applying.
5. `spec.md`'s status line and row 017 of `specs/README.md` say
   **complete**, with the date.
