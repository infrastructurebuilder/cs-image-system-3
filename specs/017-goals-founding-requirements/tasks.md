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
| T001 | 2026-12-04: on `feature/017-goals-founding-requirements` at `44e14f55`, clean; five peer sessions idle; the reflog shows only this session's commits |
| T002 | 2026-12-04, before any change: the documentation tests 48 passed, `just lint` clean; `GOALS.md` from "## Purpose" to its end as `develop` holds it saved (170 lines) |
| T003 | 2026-12-04: a whole-word search of the core (`packages/contract`, `base`, `engine`, `system`, every file type) for `aws`, `gcloud`, `google`, `gce`, `okta`, `docker`, `ec2` finds nothing; only the umbrella's `src/cs_image_system/extras.py` names providers, by design. `GOALS.md`'s "the core still knows the built-in providers by name in a few modules" is no longer true, so it is dropped with the table, not carried to §1 (plan D2) |
| T004-T005 | 2026-12-04: `docs/DESIGN.md` §1 gains five rows (the purpose, pointing to "Known limits"; debugging an image with the base image's local admin access, §2c, §2d N9, §3F1; upgrades are intentional, §3F5; base images define the types, §3F1; modifications, §3M2) and widens two (the instance image's owning group with `require_released_builds`, and the image artifact's own access deferred, §3F2, §3H; configuration sources other than a git checkout deferred, §3B, §3H): 11 data rows to 16 |
| T006 | 2026-12-04: §1 read against "Known limits": the one overlap was Azure, stated in both (§1 "a future plugin", the limits "a goal without a plugin"); the limits now say Azure is not built and link to §1 for where it stands; the purpose is stated in the limits and §1's new row links there |
| T007 | 2026-12-04: `GOALS.md`'s opening ("How the goals stand" and its table, lines 3-31) replaced by two paragraphs: the founding statement kept verbatim from "Purpose" down, specifications drawing from it (Principle I); progress in `docs/DESIGN.md` §1 and "Known limits". 203 lines to 182; the body identical to T002's copy |
| T008 | 2026-12-04: `docs/OPERATIONS.md`'s document table describes `GOALS.md` as what the system is for, its founding requirements kept verbatim, progress in `DESIGN.md` §1; a search of `README.md`, `docs/` and the package READMEs finds no other place sending a reader to `GOALS.md` for progress (`README.md`'s line stays true; `DESIGN.md`'s and the code's citations cite the body) |
| T009 | 2026-12-04: quickstart steps 1 to 3 (0 status lines; identical; 16 rows, each requirement once, Azure and the purpose stated in one place); the documentation tests 48 passed, lint clean |
| T010 | 2026-12-04, as accepted: the constitution at **1.4.0** (Last Amended 2026-12-04): Principle I's second paragraph and the rationale's "and a named requirement" as the contract drafts them; the Sync Impact Report's header now "the amendments' record" (no "remove before committing"), a 1.3.0 -> 1.4.0 entry naming the operator's words, the previous entry under "Earlier amendments" |
| T011-T013 | 2026-12-04: `specs/README.md`'s opening names `GOALS.md` as the founding requirements and points to Principle I; 017's spec carries `**Advances (GOALS.md)**: none: ...` after **Users served**, the first under the rule; quickstart step 4 and the checks pass |
| T014 | 2026-12-04, the quickstart: step 1 `0`; step 2 `identical`; step 3 `16`; step 4 the constitution at 1.4.0, `GOALS.md` named in `specs/README.md` and 017's spec, the documentation tests 48 passed, lint clean. `git diff --name-only develop`: only Markdown files (the constitution among them) |
| T015 | 2026-12-04, `/speckit-converge 017` by an independent read-only assessor, each finding put to a refuter, `tasks.md`'s checksum recorded first and unchanged before the append: three findings; two held (LOW): §1 no longer carried the old table's clean-slate regeneration, and two of §1's new citations pointed at the wrong sections; one refuted (identity, CI and modifications stated in both owners: different facts for different readers, as the spec's edge case allows). Appended T020-T021 (Phase 6) |
| T020-T021 | 2026-12-04: §1's idempotency row reads "Full + lifecycle idempotency; a clean slate each run" and says each requested lifecycle wipes and regenerates its own `generated/<lifecycle>/` from nothing, byte-identically for the frozen fixture, a full run being `GOALS.md`'s step 0 (§2 Q5, §3B, `GOLDEN.md`); `require_released_builds` cites §3F4, and the types row's refusal §3F1, §3F2 (the hard stop). The documentation tests 48 passed, lint clean, §1 still 16 rows |
| T016 | 2026-12-04: `spec.md`'s status line and row 017 of `specs/README.md` brought up to date: implemented, the converge run of 2026-12-04 appended T020-T021, done (❌ by the index's rule, the condition met); 21 tasks |
| T018 | 2026-12-04: no release applies: the change is documents and the constitution only; no package, emission or published file changes (the definition of done's item 5, recorded as not applying) |
| T017 | 2026-12-04, the operator's word ("then update the records then merge"): committed as `96cfec75` and pushed; the branch's CI passed (verify, core-alone, terraform-alone, docker-alone, quickstart, live); squash-merged into `develop` as `d9d37dbe` with git-flow (`--squash --keep --push`), the message the outcome, `---`, the plan verbatim; `git diff develop feature/017-goals-founding-requirements` empty; the branch kept locally and on origin; `develop`'s CI and CI from scratch passed on `d9d37dbe` |
| T019 | 2026-12-04: every task done and recorded; the converge run's two tasks done (the condition met); the quickstart walked (T014); squash-merged (`d9d37dbe`); no release applies (T018); `spec.md`'s status line and row 017 of `specs/README.md` say **complete**, 2026-12-04 |
| T010 (accepted) | 2026-12-04, the operator: "The constitution edit in T009 is accepted." The amendment of `contracts/constitution-amendment.md` is made when its task runs, with the Sync Impact Report's header note dropped (analysis D1) |
| T022 (its decision) | 2026-12-07, the operator: "T022: a". The amendment stands: the body from "Purpose" down is the operator's own text, amended after the merge (`62ab31ba`; then, uncommitted the same day, the list numbered 1 to 6 and two typos corrected, by the operator). FR-001 and SC-003 held at the merge (`d9d37dbe`: 0 lines differ from `00a4e71e`). Still to do under T022: the four statements that call the body verbatim (the constitution's a PATCH, on the operator's word); T023 and T024 follow from it |
| T022 (the PATCH) | 2026-12-09, the operator, answering the question of that day: "Amend it, PATCH 1.4.1". The word T022 waits on for the constitution's PATCH is given |
| T022 | 2026-12-09, on `feature/017-second-converge` (from `develop` at `619fa396`): the four statements that called the body verbatim now say it is the operator's own text, changed only by the operator: `GOALS.md`'s opening (lines 3-5); the constitution's Principle I, at **1.4.1** (Last Amended 2026-12-09), a PATCH whose Sync Impact Report entry (1.4.0 -> 1.4.1) names the operator's words, the 1.3.0 -> 1.4.0 entry moved under "Earlier amendments"; `docs/OPERATIONS.md`'s table of documents; the Ends-in cell of row 17 in `specs/README.md`. FR-001 and SC-003 held at the merge (quickstart box 2 v2: `identical`, `d9d37dbe`'s body against `00a4e71e`'s); the body has since been amended by the operator (`62ab31ba`; the list numbered 1 to 6 and two typos corrected in `6c308016`, 2026-12-07), so the numbering T022 names was already done |
| T023 | 2026-12-09: `docs/DESIGN.md` §1's "IaC output" row names UV-runnable Python scripts and says nothing emits one and neither a ruling nor the deferred list (§3H) names it yet; its shell, ansible and CloudFormation now cite §3C, §3M2 and §3H. The "Modifications" row names a generated Python script or another modifier (not built; a modification plugin against the contract, §3P; no ruling or deferral yet) and where the idempotency of modifications stands (the `ensure` form, §3M2; `idempotent: unknown` for inline lines and script files, `docs/CONFIGURATION.md` 7.3; `just test-mods`, `docs/OPERATIONS.md` "The modification tests"). A ruling on either (a deferral in §3H, or a specification) is the operator's and is not made here |
| T024 | 2026-12-09: the four citations of "GOALS.md 5.5" read 6.5 (`docs/DESIGN.md` §3C; the docstrings of `run_lifecycles.py` `apply_lifecycles` and `finalizer.py` `write_gating_script`; the docstring of `tests/test_runner_gating.py`'s `test_existing_script_from_a_previous_run_is_skipped`); `docs/DESIGN.md` §1's idempotency row says step 1. Q5's line (79) already said step 1, changed with the operator's numbering (`6c308016`) |
| T025 | 2026-12-09: quickstart box 2 (v2) compares `d9d37dbe`'s body with `00a4e71e`'s by name, so it can fail; box 4 (v2) prints the version line, Principle I's rule, the opening of `specs/README.md` and 017's **Advances** line, no longer cut off by `head -3`; each box carries a dated line saying what changed |
| T026 | 2026-12-09: §1's "Upgrades are intentional" row says the `upgrade` operation is the explicit act that moves a pin and a declared `follow` policy its one sanctioned alternative, as §3F5 does, `pinned` the default and `ignore_changes` the belt and braces |
| T027 | 2026-12-09: §1's "Entirely plugin-based" row gains the two proofs the former table gave: the contract example plugin, whose test fails the moment it names the core (its README), and the docker provider's tests with nothing else of this repository installed (`just test-docker-alone`; `docs/WRITING_A_PROVIDER.md`, "Running its tests alone") |
| T028 | 2026-12-09: `GOALS.md`'s opening says each specification names the requirement it advances, or says that it advances none and why, as Principle I and `specs/README.md` do |
| (Phase 7, checkpoint) | 2026-12-09, after T022 to T028: the quickstart walked: box 1 `0`; box 2 (v2) `identical`; box 3 `16`; box 4 (v2) the constitution at 1.4.1, Principle I's rule, `specs/README.md`'s opening and 017's **Advances** line printed, the documentation tests 42 passed, `just lint` clean. `just test` exit 0: pyright 0 errors, 0 warnings; 2,830 passed; every isolated run `0 skipped` (core 526, docker 75, 75 and 42) |
| T022-T028 merged | 2026-12-09, on the operator's words ("commit and push 017's second converge branch", "merge 017's second converge", "record 017's merge"). **Committed and pushed** as `4fa86f9f` on `feature/017-second-converge` (made from `develop` at `619fa396`); the branch's CI passed (run 48320584532: verify, core-alone, terraform-alone, docker-alone, quickstart and live, no step skipped). **Merged**: `git merge --squash feature/017-second-converge` in the main checkout, clean and on `develop`, unmoved since the branch was made (the manual form, the branch being checked out in a worktree): `develop` `619fa396` to `56a74f15`, pushed; `git diff develop feature/017-second-converge` empty; the branch kept here and on GitHub; the IDE's workspace file backed up before and equal after. The squash message holds the outcome, a `---` line and Phase 7 as the run appended it, its tasks ticked. CI and CI from scratch at `56a74f15` were still running when these records were written. These records were written on the kept branch, 2026-12-09. State: **merged**; the definition of done not yet shown again since T022 to T028 |
| Done, second round | 2026-12-09, on the operator's word ("show 017's definition of done"), each condition by a command. **1** 28 tasks checked, 0 unchecked, and every one has a record (a script matching each checked id to the record rows found none without). **2** The second converge run appended T022 to T028, all done and recorded: the condition met. **3** The quickstart walked again after the merge, on the kept branch at `b1703908`: box 1 `0`; box 2 (v2) `identical`; box 3 `16`; box 4 (v2) the constitution at 1.4.1 (line 249), Principle I's rule (line 77), `specs/README.md`'s opening (line 10), 017's **Advances** line (line 21), the documentation tests 42 passed, `just lint` exit 0. **4** Squash-merged into `develop` as `56a74f15`, an ancestor of `origin/develop` (now `1d33165d`); `git diff 56a74f15 4fa86f9f` empty; `feature/017-second-converge` kept on GitHub (`b1703908`, these records) beside `feature/017-goals-founding-requirements` (`96cfec75`). `develop`'s CI (run 48322401912, six jobs) and CI from scratch (run 48322401973, verify and live) passed at `56a74f15`, no step skipped. **5** No release is cut for this round, and the plan names none (T018): it changed documents, the constitution and three docstrings (`run_lifecycles.py` and `finalizer.py` in the engine, and `tests/test_runner_gating.py`), no behaviour, emission or published interface, so a release would carry nothing a user could observe; the engine's next release carries the two docstrings. **6** `spec.md`'s status line and row 17 of `specs/README.md` say **complete**, 2026-12-09 |
| Done, second round (a correction) | 2026-12-09: item 4 names `b1703908` as these records; `b1703908` holds the merge records, and these records of the definition of done are `c6158f12`, the tip of `feature/017-second-converge` on GitHub. Item 3's `b1703908` stands: the quickstart was walked there. Found by the analysis of 2026-12-09 |
| The analysis of 2026-12-09 | 2026-12-09, on the operator's word ("apply remediations 1, 5, 7 and 8; 2: a; 3: a; 4: a; 6: b"), on `feature/analyze-remedies-2026-12-09` (from `develop` at `850b8042`). **7**: the statements that still called the founding body verbatim (the Why, acceptance scenario 1, FR-002, Key Entities, the typos edge case, `data-model.md`, the plan's Constraints and source tree) say it is the operator's own text, changed only by the operator, each with a dated note; FR-001, SC-003 and acceptance scenario 3 are limited to this feature's own change, which held at the merge; the citations edge case says the citations follow the operator's numbering (T024); story 2's Independent Test and SC-005 read "1.4.0 or later". **8**: FR-006, SC-004, the assumption on tests and the plan's Structure Decision carry a dated note: held in the first round (T014); the second round changed three docstrings that cite `GOALS.md` by number (T024), with no change in behaviour. No task added or reopened; the state stays complete |
| The analysis remedies merged | 2026-12-09, on the operator's words ("commit and push the analysis remedies", "merge the analysis remedies", "record the remedies' merge"). **Committed and pushed** as `48312f04` on `feature/analyze-remedies-2026-12-09` (made from `develop` at `850b8042`); the branch's CI passed (run 48357749442: verify, core-alone, terraform-alone, docker-alone, quickstart and live, no step skipped). **Merged**: `git merge --squash feature/analyze-remedies-2026-12-09` in the main checkout, clean and on `develop`, unmoved since the branch was made; `just init` there before the commit (the contract at 0.5.7); `develop` `850b8042` to `e9b7ff69`, pushed; `git diff develop feature/analyze-remedies-2026-12-09` empty; the branch kept here and on GitHub; the IDE's workspace file backed up before and equal after. The squash message holds the outcome, a `---` line, the operator's words and each remedy. CI and CI from scratch at `e9b7ff69` were still running when these records were written, on the kept branch, 2026-12-09. The state is unchanged: **complete** |

---

## Phase 1: Setup

- [X] T001 Confirm the checkout is on `feature/017-goals-founding-requirements` at `8fdca674` with no change; read the shared tree first (the agents' list, `git reflog -5`); record the start
- [X] T002 Run the documentation tests and `just lint` before any change; record the result; save `GOALS.md` from "## Purpose" to its end, as `develop` holds it, for quickstart step 2

---

## Phase 2: Foundational

**Purpose**: the facts the move needs, before anything is removed.

- [X] T003 Search the core for provider names in code, not docstrings (`packages/contract/src`, `packages/base/src`, `packages/engine/src`, `packages/system/src`: `aws`, `gcloud`, `gce`, `docker`, `okta` as identifiers or literals that select behaviour) and record whether `GOALS.md`'s "The core still knows the built-in providers by name in a few modules" is still true (research R2, plan D2)

---

## Phase 3: User Story 1 - One answer to "how far has the system got?" (Priority: P1) 🎯 MVP

**Goal**: each requirement's progress stated once, in `docs/DESIGN.md`
§1 or "Known limits"; `GOALS.md` holds the founding body and points
there.

**Independent Test**: quickstart steps 1 to 3.

- [X] T004 [US1] In `docs/DESIGN.md` §1's table (~17-31), add the rows research R1 lists as missing, each with the section that holds its ruling, as `GOALS.md`'s evidence column gave it: debugging an image by an instance someone logs in to, with the base image's local administrative access (`ssm` on AWS, `iap` on GCE; §2c, §2d N9, §3F1); upgrades are intentional (the pin file, `pinned` by default, `follow` explicit, `ignore_changes`; §3F5); base images define the identity and storage types and instance images use them (§3F1); modifications, shell scripts and ansible playbooks, both covered by the golden (§3M2); the purpose, an image correct for a given HPC model, formally released, its state stated in `docs/DESCRIPTION.md`'s "Known limits" (a row linking there, not restating it)
- [X] T005 [US1] In the same table, widen two rows per research R1: "The instance-image lifecycle includes launching instances" says an instance image belongs to one owning group whose users have access, and that access to the image artifact itself (sharing, launch permissions) is deferred (§2 ~59, §3H); "Config in an independent git repo" says configuration sources other than a git checkout are deferred (§3B ~593, §3H). Add T003's caveat to the "Entirely plugin-based" row only if T003 found it true
- [X] T006 [US1] Read `docs/DESIGN.md` §1 against `docs/DESCRIPTION.md`'s "Known limits": wherever both state the same requirement's state (Azure first: §1's "An Azure image builder is a future plugin" beside the limits' "Azure is a goal without a plugin"; then the purpose row T004 adds), keep the statement in one and link to it from the other, so each requirement's state is stated once (FR-003, the spec's edge case; analysis G1)
- [X] T007 [US1] In `GOALS.md`, replace everything before "## Purpose" (the heading "How the goals stand", its paragraph and the table, ~3-31) with an opening that says the document is the founding statement of what the system is for, kept verbatim, and links to `docs/DESIGN.md` §1 (how far each requirement stands) and `docs/DESCRIPTION.md`'s "Known limits" (what the system does not do); keep the H1; no word of implemented, deferred or not done (FR-002)
- [X] T008 [P] [US1] In `docs/OPERATIONS.md` (~5111), describe `GOALS.md` as what the system is for, its founding requirements kept verbatim, and send the reader to `docs/DESIGN.md` §1 for how far each stands (FR-005); search the current documents (`README.md`, `docs/`, the package READMEs; not `ATTIC`, `specs/` or `docs/INCIDENTS.md`) for any other place that sends a reader to `GOALS.md` for progress, and correct it
- [X] T009 [US1] Checkpoint: quickstart steps 1 to 3 (no statement of progress before "## Purpose"; the body identical to T002's copy; §1 read against R1's list, each requirement once); the documentation tests and `just lint` pass

---

## Phase 4: User Story 2 - The next specification starts from the founding requirements (Priority: P2)

**Goal**: the constitution names `GOALS.md` and requires each later
specification's **Advances** line; `specs/README.md` says so; 017
carries the line first.

**Independent Test**: quickstart step 4.

- [X] T010 [US2] **The operator's word**: amend `.specify/memory/constitution.md` with the text of `contracts/constitution-amendment.md`: Principle I's second paragraph (`GOALS.md` the founding requirements; every specification written from 1.4.0 on names the requirement it advances, or says it advances none and why; those written before not changed), the rationale's "and a named requirement", the version line `1.4.0` with the amendment's date, and a new Sync Impact Report entry (1.3.0 -> 1.4.0, MINOR, Principle I, the operator's "C with B2" and "A", templates unchanged) with the previous entry moved under "Earlier amendments"; and the report's header loses its "(scratch for review; remove before committing)", since the report is committed as the amendments' record (analysis D1)
- [X] T011 [P] [US2] In `specs/README.md`, add the contract's sentence after the opening's first paragraph: specifications draw from `GOALS.md` and each names the requirement it advances, or says it advances none and why (the constitution's Principle I)
- [X] T012 [P] [US2] In `specs/017-goals-founding-requirements/spec.md`, add the line after **Users served**: `**Advances (GOALS.md)**: none: it removes a second copy of the requirements' progress (Constitution VIII) and names the founding requirements for the specifications after it` (FR-004b)
- [X] T013 [US2] Checkpoint: quickstart step 4; the documentation tests and `just lint` pass

---

## Phase 5: Polish & Cross-Cutting Concerns

- [X] T014 Walk the quickstart, steps 1 to 4, and record each result; and `git diff --stat develop` lists only Markdown files and the constitution (FR-006, SC-004; analysis C1)
- [X] T015 Run `/speckit-converge 017`; complete any task it appends, and record what it found
- [X] T016 Bring the specification's own files up to date: the status line of `specs/017-goals-founding-requirements/spec.md` and row 017 of `specs/README.md`, with the date
- [X] T017 **MERGE (the operator's word)**: commit and push `feature/017-goals-founding-requirements`; once its CI passes, squash-merge it into `develop` with git-flow (`--squash --keep --push`), the message the outcome, `---`, the plan verbatim; `develop`'s CI and CI from scratch pass on the merge commit
- [X] T018 Record that no release applies (nothing published changes: documents and the constitution only), as the definition of done's item 5 asks
- [X] T019 Mark specification 017 **complete** in `spec.md`'s status line and row 017 of `specs/README.md` once T014 to T018 hold, with the date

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

---

## Phase 6: Convergence

- [X] T020 Widen `docs/DESIGN.md` §1's idempotency or meta-workflow row so it states what `GOALS.md`'s old table did and neither owner now does: each requested lifecycle wipes and regenerates its own `generated/<lifecycle>/` from nothing, byte-identically, a full run being `GOALS.md`'s step 0 (the clean slate), citing §2 Q5, §3B and `GOLDEN.md`; then `GOALS.md`'s opening is true in saying §1 reads every requirement per FR-003, US1/AC2 (partial)
- [X] T021 Correct two citations in `docs/DESIGN.md` §1: the instance-image row's `require_released_builds` cites §3H (the deferred list, which never mentions it) where its ruling is §3F item 4; the base-image types row's refusal cites §3F1 where the hard stop is §3F item 2 per plan: rows cite the section holding their ruling (partial)

---

## Phase 7: Convergence

The second `/speckit-converge` run (2026-12-07, an independent reader
on `develop` at `e1b09c25`; each finding verified before it was written
here). What this specification changed still holds: `GOALS.md` states
no progress, each of the former table's sixteen requirements has its
progress stated once, and the constitution requires the **Advances**
line, which 017 and 018 carry. The founding body itself was amended by
the operator after the merge (`62ab31ba`, "Update and clarify GOALS.md",
2026-12-07): T022 decides how that stands, and T023 and T024 follow from
it. T025 to T028 are the quickstart's own boxes and wording. Not
appended, each read and set aside: the purpose's and the clouds' states
read in both owners (the purpose's progress is stated once, in "Known
limits", and §1 links to it; the clouds are different facts, what bakes
where and which runtimes are real, as the finding set aside on
2026-12-04); the constitution's Review naming Principle I and not the
line (the line is Principle I's); the feature branch missing from this
clone (it left with the clone lost on 2026-12-05; origin keeps it at
`96cfec75`, whose tree is the squash's).

- [X] T022 **YOUR DECISION** (the operator's; default (a)): the founding body from "## Purpose" down differs from `d9d37dbe`'s in 20 lines since `62ab31ba` (the IaC formats gain UV-runnable Python scripts; the meta-workflow's list, numbered 0, 1, 2, 3, 4, 6 in the file, now cites "after #3", "after #4" and "(1-5)" as a view that numbers it from 1 shows it (the operator's view, 2026-12-07), while a view that keeps the list's starting 0, as CommonMark does, shows step 3 "after #3"; `XYZ` in backticks; "information"; the modification paragraph rewritten and a sentence added). Either (a) the operator's amendment stands: record that FR-001 and SC-003 held at the merge (`d9d37dbe`, 0 lines differ from `00a4e71e`) and that the body has since been amended by the operator, reword the four statements that call the body verbatim so they say it is the operator's own text, changed only by the operator (`GOALS.md` lines 3-4; `.specify/memory/constitution.md` lines 68-70, a PATCH on the operator's word; `docs/OPERATIONS.md` line 5155; the Ends-in cell of row 17 in `specs/README.md`), and, on the operator's word, number the list 1 to 6 in the file so every view shows what its references mean, then T023 and T024; or (b) restore the body to `d9d37dbe`'s text, and T023 and T024 fall away per FR-001, SC-003, US1/AC3 (contradicts)
- [X] T023 If T022 takes (a): widen `docs/DESIGN.md` §1's "IaC output" row (line 29) to say where UV-runnable Python scripts stand, and its "Modifications" row (line 34) to say where a generated Python script or another modifier stands and where the idempotency of modifications stands, each citing the section that holds its ruling per US1 Independent Test, FR-003 (missing)
- [X] T024 If T022 takes (a): the four citations of "GOALS.md 5.5" (`docs/DESIGN.md` line 627; the comments of `packages/engine/src/cs_image_system/engine/commands/run_lifecycles.py` line 418 and `packages/engine/src/cs_image_system/engine/finalizer.py` line 153; `tests/test_runner_gating.py` line 94) name the gating sub-step of a step `GOALS.md` now numbers 6, and two more cite "step 0" (`docs/DESIGN.md` lines 30 and 79), the clean slate the list now numbers 1 (the operator numbered it 1 to 6 on 2026-12-07, after this run): correct the six citations to 6.5 and step 1 per the specification's edge case on citations, Constitution X (contradicts)
- [X] T025 Make the quickstart's checks able to fail and show what they claim: box 2 compares the body with `00a4e71e` (the commit before this feature) by name, not with `develop`, which after the merge is the file itself; box 4 prints the **Advances** line (`grep -n 'Advances (GOALS.md)' specs/017-goals-founding-requirements/spec.md`), which `head -3` cuts off today; each box v2 with a line under it saying what changed per SC-003, SC-005, Constitution II (partial)
- [X] T026 Correct `docs/DESIGN.md` §1's "Upgrades are intentional" row (line 32), which calls `follow` the explicit act: in §3F5, the section it cites, the explicit act is the `upgrade` operation and a declared `follow` policy is its one sanctioned alternative per plan D1 (each row states the ruling of the section it cites) (contradicts)
- [X] T027 Add to `docs/DESIGN.md` §1's "Entirely plugin-based" row the two proofs the former table gave and neither owner states (a plugin that imports nothing but the contract; the docker family's tests passing with nothing else of this repository installed), citing where each is proved per FR-003 (partial)
- [X] T028 Make `GOALS.md`'s opening (lines 4-6) say what Principle I says: each specification names the requirement it advances, or says that it advances none and why, as `specs/README.md` lines 9-11 do per FR-002, Constitution VIII (partial)
