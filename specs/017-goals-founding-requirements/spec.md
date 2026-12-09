# Feature Specification: GOALS.md states what the system is for, and nothing of how far it has got

**Feature Directory**: `specs/017-goals-founding-requirements`

**Feature Branch**: `feature/017-goals-founding-requirements` (from `develop` at `00a4e71e`)

**Created**: 2026-12-04

**Status**: Drafted, 2026-12-04; its one question answered the same day (C with B2: the constitution, as a rule, and `specs/README.md`); planned the same day ([plan.md](plan.md)); clarified after the plan (one question: the rule applies from the amendment on); tasks ready the same day ([tasks.md](tasks.md), 19 tasks, after the analysis's edits); implemented the same day, the constitution at 1.4.0; its converge run appended two tasks (T020-T021), done ([tasks.md](tasks.md), 21 tasks); no release applies; squash-merged into `develop` (`d9d37dbe`); complete 2026-12-04 under the constitution's definition of done ([tasks.md](tasks.md), 21 of 21). In progress again from 2026-12-07, when the second converge run appended T022 to T028; all seven done on `feature/017-second-converge`, the constitution at 1.4.1, and squash-merged into `develop` (`56a74f15`) 2026-12-09, the branch kept. **Complete, 2026-12-09**, under the constitution's definition of done, shown a second time after the second converge round (the record "Done, second round" in [tasks.md](tasks.md), 28 of 28)

**Input**: User description: "specify GOALS.md as founding requirements only" (the operator, 2026-12-04), after asking whether `GOALS.md` is superseded by the specifications and `docs/DESIGN.md` or still relevant, and hearing: it is not superseded (no specification says what the system is for; `docs/DESIGN.md` is derived from it; its deferred requirements are where future specifications come from), but its table of what is implemented and what is deferred repeats what `docs/DESIGN.md` §1 and `docs/DESCRIPTION.md`'s "Known limits" also keep, three copies by hand of one set of facts.

**Users served**: a plugin author and an adopting team, who read
`GOALS.md` to learn what the system is for and `docs/DESIGN.md` to learn
how far it has got, and should find one answer to each; operators, who
write the next specification and draw it from the founding requirements.
Also maintainers (not one of the constitution's users: the reason is
Principle VIII, one source per fact, which every change that implements
or retires a requirement now pays three times).

**Advances (GOALS.md)**: none: it removes a second copy of the
requirements' progress (Constitution VIII) and names the founding
requirements for the specifications after it.

## Clarifications

### Session 2026-12-04

- Q: Where is `GOALS.md` named as the founding requirements future specifications draw from? → A: C with B2 (the operator): both the constitution and `specs/README.md`; in the constitution as a rule, a MINOR amendment (1.3.0 to 1.4.0): every specification MUST name the `GOALS.md` requirement it advances, or say that it advances none and why.
- Q: Should the specifications already written (001 to 016) also carry the new line, or only those written after the amendment? → A: Only those written after the amendment; 001 to 016 stay as they are, 017 the first to carry it.

## Why

`GOALS.md` has two parts. Its body, from "Purpose" down, is the founding
statement of what the system is for, kept verbatim: the purpose (an
image correct for a given HPC model, formally released), the properties
the system keeps, and the rule that a discrepancy between a goal and the
code is settled by asking the stakeholder. Nothing else says these
things: a specification describes changes only (the constitution), and
`docs/DESIGN.md` opens by saying it is derived from `GOALS.md`.

Its opening part, "How the goals stand", is a table of each requirement
against the system as built: implemented, deferred, or not done, with
evidence. `docs/DESIGN.md` §1 reads the same requirements against the
design, and `docs/DESCRIPTION.md`'s "Known limits" lists what the system
does not do. The three are kept by hand, so a specification that
implements or retires a requirement must find and correct all three, and
one of them drifts when it does not (Constitution VIII and X).

This feature keeps the founding statement and removes the copy:
`GOALS.md` says what the system is for and points to where its progress
is kept; each requirement's progress is stated once.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - One answer to "how far has the system got?" (Priority: P1)

A reader asks whether a requirement of `GOALS.md` (Azure images, LDAP,
CloudFormation, image-artifact access) is built. They find the answer in
one place, and `GOALS.md` sends them there.

**Why this priority**: it is the defect: three copies of one set of
facts, one of which drifts.

**Independent Test**: `GOALS.md` holds no statement of what is
implemented, deferred or not done; every requirement it states has its
progress stated in exactly one of `docs/DESIGN.md` §1 or
`docs/DESCRIPTION.md`'s "Known limits", and `GOALS.md` links to both.

**Acceptance Scenarios**:

1. **Given** `GOALS.md` after this feature, **When** it is read, **Then**
   it opens with what it is (the founding statement, kept verbatim) and
   links to where each requirement's progress is kept, and holds no
   table or line saying what is implemented, deferred or not done.
2. **Given** every requirement the former table listed, **When** its
   progress is looked for, **Then** `docs/DESIGN.md` §1 or
   `docs/DESCRIPTION.md`'s "Known limits" states it, and nothing that
   the former table said and those two did not is lost.
3. **Given** the body of `GOALS.md` from "Purpose" down, **When** it is
   compared with the body before this feature, **Then** it is unchanged,
   word for word.

---

### User Story 2 - The next specification starts from the founding requirements (Priority: P2)

An operator deciding what to specify next finds `GOALS.md` named as the
founding requirements that specifications draw from, beside the
specifications' own index.

**Why this priority**: the link from `GOALS.md` to the specifications is
implicit today (the constitution's Principle I restates its purpose
without naming it); naming it costs a sentence and keeps the deferred
requirements visible.

**Independent Test**: the constitution, at 1.4.0, names `GOALS.md` as
the founding requirements and requires every specification to name the
requirement it advances or say it advances none and why;
`specs/README.md`'s opening names `GOALS.md` and points to that rule.

**Acceptance Scenarios**:

1. **Given** the constitution after this feature, **When** Principle I is
   read, **Then** it names `GOALS.md` (with a link) as the system's
   founding requirements, and requires each specification to name the
   requirement it advances, or to say that it advances none and why.
2. **Given** `specs/README.md` after this feature, **When** its opening
   is read, **Then** it names `GOALS.md` as the founding requirements
   specifications draw from, and points to the constitution's rule.
3. **Given** a specification written after the amendment, **When** it is
   reviewed before planning (the constitution's Review), **Then** it is
   checked for the line naming its requirement, as for its user.

---

### Edge Cases

- **A requirement the former table named that neither document states**
  (for example, debugging an image by logging into an instance of it,
  or image access belonging to a group): its progress is added to
  `docs/DESIGN.md` §1 before the table is removed, so nothing is lost.
- **`docs/DESIGN.md` §1 and "Known limits" saying the same thing about
  one requirement** (Azure is both a "future plugin" in §1 and "a goal
  without a plugin" in the limits): `docs/DESIGN.md` §1 says where each
  requirement stands; "Known limits" says what the system does not do
  for a reader deciding whether to use it. Two readers, two purposes;
  one statement of progress per requirement, the other linking to it
  where they meet.
- **The founding body's own wording** (typos such as "admininstrative"
  and "configuraiton"): kept verbatim, as the document says of itself.
- **Code and test comments citing `GOALS.md` by section** ("GOALS.md
  5.5", "Meta-workflow"): unaffected, since the body they cite does not
  change.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: `GOALS.md` MUST keep its body, from "Purpose" down,
  unchanged word for word.
- **FR-002**: `GOALS.md` MUST NOT state what is implemented, deferred or
  not done; its opening MUST say what the document is (the founding
  statement of what the system is for, kept verbatim) and link to
  `docs/DESIGN.md` §1 and `docs/DESCRIPTION.md`'s "Known limits" for how
  far the system has got.
- **FR-003**: Every requirement the former table listed MUST have its
  progress stated in `docs/DESIGN.md` §1 or in "Known limits", once;
  what the former table said and neither stated MUST be added there
  before the table is removed.
- **FR-004**: The constitution's Principle I MUST name `GOALS.md` as the
  system's founding requirements, with a link, and MUST require every
  specification to name the `GOALS.md` requirement it advances, or to
  say that it advances none and why (clarified 2026-12-04). The
  amendment is the operator's, made under the constitution's
  Governance: a MINOR bump, 1.3.0 to 1.4.0, recorded in its Sync Impact
  Report with what changed and why.
- **FR-004a**: `specs/README.md`'s opening MUST name `GOALS.md` as the
  founding requirements specifications draw from, with a link, and point
  to the constitution's rule.
- **FR-004b**: This specification itself MUST carry the line the rule
  asks for (it advances none of `GOALS.md`'s requirements: it removes a
  copy of their progress, Constitution VIII), as the first specification
  written under it.
- **FR-004c**: The amendment MUST say the rule applies to
  specifications written after it; specifications 001 to 016 MUST NOT
  be changed for it (clarified 2026-12-04).
- **FR-005**: Every current document that sends a reader to `GOALS.md`
  for progress (as against purpose) MUST send them to `docs/DESIGN.md`
  §1 instead (Constitution X); `README.md`'s and
  `docs/OPERATIONS.md`'s descriptions of `GOALS.md` MUST match what it
  now holds.
- **FR-006**: No code, test, configuration or emission changes.

### Key Entities

- **The founding statement**: `GOALS.md` from "Purpose" down; verbatim.
- **A requirement's progress**: implemented, deferred or not done, with
  where it is said; owned by `docs/DESIGN.md` §1 (where each stands) and
  "Known limits" (what the system does not do).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `GOALS.md` holds no statement of implemented, deferred or
  not-done progress (0 such lines), and links to both owners.
- **SC-002**: 100% of the requirements the former table listed have
  their progress stated in one of the two owners; none is stated in
  `GOALS.md`.
- **SC-003**: The founding body is identical, word for word, to the
  body before this feature.
- **SC-004**: The documentation tests and the lint pass, and no file
  but documents changes.
- **SC-005**: The constitution reads 1.4.0, its Principle I carries the
  rule, and its Sync Impact Report records the amendment.

## Assumptions

- The table's evidence column (links to `docs/DESIGN.md` sections) is
  carried by `docs/DESIGN.md` §1 itself, which already names its
  sections per requirement.
- No test reads `GOALS.md` (a search finds none but a docstring citing a
  section), so no test changes.
- The constitution amendment is the operator's, under its Governance:
  drafted within this feature's work and made on the operator's word.
- The rule applies to specifications written after the amendment
  (clarified 2026-12-04): specifications already written (001 to 016)
  are not given the line, complete or open alike, as the constitution's
  other principles were not applied retroactively except where it says
  so (the definition of done).
- The plan, spec and tasks templates read the constitution at run time,
  so the rule reaches every later plan's constitution check without a
  template change; whether the spec template gains a placeholder line
  for it is a plan decision.
- This is a documents-only change: under the operator's rule for
  markdown-only changes, the documentation tests and the lint are its
  checks, not the whole of the acceptance tests.

## Depends on, and waits on it

- Nothing must be done first. It touches documents specification 016
  also edits (`README.md`, `docs/DESIGN.md`, `docs/DESCRIPTION.md`,
  `docs/OPERATIONS.md`): it is built after 016 is merged, or rebased on
  it, so the two do not conflict.
