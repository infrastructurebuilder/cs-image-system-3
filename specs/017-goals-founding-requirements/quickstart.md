# Quickstart: proving GOALS.md holds the founding statement only

Run from this repository's root. Each box's last line is its check.

## 1. GOALS.md holds no statement of progress (SC-001)

```sh
# 1 -- box 1 of 4 -- v1
sed -n '1,/^## Purpose/p' GOALS.md | grep -c -i -E 'implemented|deferred|not done|\| ---'
```

Expected: `0`; the opening links to `docs/DESIGN.md` §1 and "Known
limits".

## 2. This feature left the founding body unchanged, word for word (SC-003)

```sh
# 2 -- box 2 of 4 -- v2
git show 00a4e71e:GOALS.md | sed -n '/^## Purpose/,$p' > /tmp/goals-before.md
git show d9d37dbe:GOALS.md | sed -n '/^## Purpose/,$p' | diff /tmp/goals-before.md - && echo identical
```

Expected: `identical`: the merge (`d9d37dbe`) holds the body as the
commit before this feature (`00a4e71e`) held it. (v2, 2026-12-09: v1
compared the file with `develop`, which after the merge is the file
itself, so it could not fail. The body was since amended by the
operator, whose own text it is (`62ab31ba`, `6c308016`; T022), so the
check names the two commits it compares, not today's file.)

## 3. Every requirement has its progress in DESIGN.md §1 (SC-002)

```sh
# 3 -- box 3 of 4 -- v2
sed -n '/^## 1\./,/^## 2\./p' docs/DESIGN.md | grep '^| ' | grep -v -c -e '^| ---' -e '^| Requirement (GOALS.md)'
```

Expected: the data rows of §1's table: 11 before, 16 after (the five
rows research R1 adds); then read the table against R1's list, each
requirement named once, and against "Known limits", each requirement's
state stated in one of the two. (v2, 2026-12-04: v1 counted the header
and separator lines too.)

## 4. The rule, and the checks (SC-004, SC-005)

```sh
# 4 -- box 4 of 4 -- v2
grep -n 'Version\*\*:' .specify/memory/constitution.md
grep -n 'MUST name the `GOALS.md` requirement' .specify/memory/constitution.md
grep -n 'GOALS.md' specs/README.md | head -1
grep -n 'Advances (GOALS.md)' specs/017-goals-founding-requirements/spec.md
just test-one tests/test_docs_contract.py tests/test_docs_parity.py -q && just lint
```

Expected: the constitution at 1.4.1 (1.4.0 brought the rule; 1.4.1 is
the PATCH of T022); Principle I's line requiring the **Advances** line;
`specs/README.md`'s opening naming `GOALS.md`; 017's **Advances** line;
the documentation tests and the lint pass. (v2, 2026-12-09: v1's `head
-3` cut off 017's **Advances** line, and v1 looked for the version
1.4.0, which T022's PATCH moved on.)
