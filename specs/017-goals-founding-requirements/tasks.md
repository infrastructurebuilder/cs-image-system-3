# Tasks: GOALS.md states what the system is for, and nothing of how far it has got

**Input**: [spec.md](spec.md), [plan.md](plan.md),
[research.md](research.md), [data-model.md](data-model.md),
[contracts/constitution-amendment.md](contracts/constitution-amendment.md),
[quickstart.md](quickstart.md)

**Tests**: none added. A documents-only change: no test may assert a
document's prose (Constitution IX); the documentation tests, the lint
and the quickstart's commands are the acceptance (research R6).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel (different files, nothing unfinished it
  depends on)
- **[Story]**: the user story it serves (US1, US2)
- Every path is relative to the repository root.

## Working rules

- The work is on `feature/017-goals-founding-requirements`, from
  `develop` at `00a4e71e` (spec `e834ab4a`, plan `8fdca674`).
- `GOALS.md` from "## Purpose" to its end is not edited at all, typos
  included (FR-001).
- The constitution is changed only on the operator's word (T010), with
  the text of the contract.
- Nothing is committed, pushed or merged unless the operator asks.
- Checks: `just test-one tests/test_docs_contract.py tests/test_docs_parity.py -q`
  and `just lint` (the operator's rule for markdown-only changes).

## Records

Filled in as tasks complete.

| Task | Record |
| --- | --- |
| T010 (accepted) | 2026-12-04, the operator: "The constitution edit in T009 is accepted." The amendment of `contracts/constitution-amendment.md` is made when its task runs, with the Sync Impact Report's header note dropped (analysis D1) |

---

## Phase 1: Setup

- [ ] T001 Confirm the checkout is on `feature/017-goals-founding-requirements` at `8fdca674` with no change; read the shared tree first (the agents' list, `git reflog -5`); record the start
- [ ] T002 Run the documentation tests and `just lint` before any change; record the result; save `GOALS.md` from "## Purpose" to its end, as `develop` holds it, for quickstart step 2

---

## Phase 2: Foundational

**Purpose**: the facts the move needs, before anything is removed.

- [ ] T003 Search the core for provider names in code, not docstrings (`packages/contract/src`, `packages/base/src`, `packages/engine/src`, `packages/system/src`: `aws`, `gcloud`, `gce`, `docker`, `okta` as identifiers or literals that select behaviour) and record whether `GOALS.md`'s "The core still knows the built-in providers by name in a few modules" is still true (research R2, plan D2)

---

## Phase 3: User Story 1 - One answer to "how far has the system got?" (Priority: P1) 🎯 MVP

**Goal**: each requirement's progress stated once, in `docs/DESIGN.md`
§1 or "Known limits"; `GOALS.md` holds the founding body and points
there.

**Independent Test**: quickstart steps 1 to 3.

- [ ] T004 [US1] In `docs/DESIGN.md` §1's table (~17-31), add the rows research R1 lists as missing, each with the section that holds its ruling, as `GOALS.md`'s evidence column gave it: debugging an image by an instance someone logs in to, with the base image's local administrative access (`ssm` on AWS, `iap` on GCE; §2c, §2d N9, §3F1); upgrades are intentional (the pin file, `pinned` by default, `follow` explicit, `ignore_changes`; §3F5); base images define the identity and storage types and instance images use them (§3F1); modifications, shell scripts and ansible playbooks, both covered by the golden (§3M2); the purpose, an image correct for a given HPC model, formally released, its state stated in `docs/DESCRIPTION.md`'s "Known limits" (a row linking there, not restating it)
- [ ] T005 [US1] In the same table, widen two rows per research R1: "The instance-image lifecycle includes launching instances" says an instance image belongs to one owning group whose users have access, and that access to the image artifact itself (sharing, launch permissions) is deferred (§2 ~59, §3H); "Config in an independent git repo" says configuration sources other than a git checkout are deferred (§3B ~593, §3H). Add T003's caveat to the "Entirely plugin-based" row only if T003 found it true
- [ ] T006 [US1] Read `docs/DESIGN.md` §1 against `docs/DESCRIPTION.md`'s "Known limits": wherever both state the same requirement's state (Azure first: §1's "An Azure image builder is a future plugin" beside the limits' "Azure is a goal without a plugin"; then the purpose row T004 adds), keep the statement in one and link to it from the other, so each requirement's state is stated once (FR-003, the spec's edge case; analysis G1)
- [ ] T007 [US1] In `GOALS.md`, replace everything before "## Purpose" (the heading "How the goals stand", its paragraph and the table, ~3-31) with an opening that says the document is the founding statement of what the system is for, kept verbatim, and links to `docs/DESIGN.md` §1 (how far each requirement stands) and `docs/DESCRIPTION.md`'s "Known limits" (what the system does not do); keep the H1; no word of implemented, deferred or not done (FR-002)
- [ ] T008 [P] [US1] In `docs/OPERATIONS.md` (~5111), describe `GOALS.md` as what the system is for, its founding requirements kept verbatim, and send the reader to `docs/DESIGN.md` §1 for how far each stands (FR-005); search the current documents (`README.md`, `docs/`, the package READMEs; not `ATTIC`, `specs/` or `docs/INCIDENTS.md`) for any other place that sends a reader to `GOALS.md` for progress, and correct it
- [ ] T009 [US1] Checkpoint: quickstart steps 1 to 3 (no statement of progress before "## Purpose"; the body identical to T002's copy; §1 read against R1's list, each requirement once); the documentation tests and `just lint` pass

---

## Phase 4: User Story 2 - The next specification starts from the founding requirements (Priority: P2)

**Goal**: the constitution names `GOALS.md` and requires each later
specification's **Advances** line; `specs/README.md` says so; 017
carries the line first.

**Independent Test**: quickstart step 4.

- [ ] T010 [US2] **The operator's word**: amend `.specify/memory/constitution.md` with the text of `contracts/constitution-amendment.md`: Principle I's second paragraph (`GOALS.md` the founding requirements; every specification written from 1.4.0 on names the requirement it advances, or says it advances none and why; those written before not changed), the rationale's "and a named requirement", the version line `1.4.0` with the amendment's date, and a new Sync Impact Report entry (1.3.0 -> 1.4.0, MINOR, Principle I, the operator's "C with B2" and "A", templates unchanged) with the previous entry moved under "Earlier amendments"; and the report's header loses its "(scratch for review; remove before committing)", since the report is committed as the amendments' record (analysis D1)
- [ ] T011 [P] [US2] In `specs/README.md`, add the contract's sentence after the opening's first paragraph: specifications draw from `GOALS.md` and each names the requirement it advances, or says it advances none and why (the constitution's Principle I)
- [ ] T012 [P] [US2] In `specs/017-goals-founding-requirements/spec.md`, add the line after **Users served**: `**Advances (GOALS.md)**: none: it removes a second copy of the requirements' progress (Constitution VIII) and names the founding requirements for the specifications after it` (FR-004b)
- [ ] T013 [US2] Checkpoint: quickstart step 4; the documentation tests and `just lint` pass

---

## Phase 5: Polish & Cross-Cutting Concerns

- [ ] T014 Walk the quickstart, steps 1 to 4, and record each result; and `git diff --stat develop` lists only Markdown files and the constitution (FR-006, SC-004; analysis C1)
- [ ] T015 Run `/speckit-converge 017`; complete any task it appends, and record what it found
- [ ] T016 Bring the specification's own files up to date: the status line of `specs/017-goals-founding-requirements/spec.md` and row 017 of `specs/README.md`, with the date
- [ ] T017 **MERGE (the operator's word)**: commit and push `feature/017-goals-founding-requirements`; once its CI passes, squash-merge it into `develop` with git-flow (`--squash --keep --push`), the message the outcome, `---`, the plan verbatim; `develop`'s CI and CI from scratch pass on the merge commit
- [ ] T018 Record that no release applies (nothing published changes: documents and the constitution only), as the definition of done's item 5 asks
- [ ] T019 Mark specification 017 **complete** in `spec.md`'s status line and row 017 of `specs/README.md` once T014 to T018 hold, with the date

---

## Dependencies & Execution Order

- **Phase 1**, then **Phase 2** (T003 decides one line of T005).
- **US1**: T004 and T005 (one table, in order), then T006 (§1 against
  "Known limits"), before T007 (nothing is removed before it has a
  home); T008 beside them; T009 last.
- **US2**: T010 waits for the operator's word; T011 and T012 beside it;
  T013 last. US2 does not depend on US1.
- **Phase 5** after both stories, in order; T017 the operator's word.

## Parallel Opportunities

- T008 beside T004-T007; T011 and T012 beside T010.

## Implementation Strategy

- **MVP**: Phases 1 to 3: the table gone from `GOALS.md` with nothing
  lost.
- Then the amendment and the line (US2), the proof, convergence and the
  merge.
