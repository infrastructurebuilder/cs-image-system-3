# Quickstart: proving GOALS.md holds the founding statement only

Run from this repository's root. Each box's last line is its check.

## 1. GOALS.md holds no statement of progress (SC-001)

```sh
# 1 -- box 1 of 4 -- v1
sed -n '1,/^## Purpose/p' GOALS.md | grep -c -i -E 'implemented|deferred|not done|\| ---'
```

Expected: `0`; the opening links to `docs/DESIGN.md` §1 and "Known
limits".

## 2. The founding body is unchanged, word for word (SC-003)

```sh
# 2 -- box 2 of 4 -- v1
git show develop:GOALS.md | sed -n '/^## Purpose/,$p' > /tmp/goals-before.md
sed -n '/^## Purpose/,$p' GOALS.md | diff /tmp/goals-before.md - && echo identical
```

Expected: `identical`.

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
# 4 -- box 4 of 4 -- v1
grep -n 'Version\*\*: 1.4.0' .specify/memory/constitution.md
grep -n 'GOALS.md' specs/README.md specs/017-goals-founding-requirements/spec.md | head -3
just test-one tests/test_docs_contract.py tests/test_docs_parity.py -q && just lint
```

Expected: the constitution at 1.4.0; `specs/README.md`'s opening and
017's **Advances** line name `GOALS.md`; the documentation tests and
the lint pass.
