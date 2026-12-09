# Contract: what a `--commit` run commits when the repository ignores a tree

A run with `--commit` makes the one meta-state commit in the
configuration repository (`commit_meta_state`,
`packages/engine/src/cs_image_system/engine/meta_state.py:692`). The
operations guide (`docs/OPERATIONS.md`, `--commit`) is where an
operator reads this contract. This specification changes how the guide
words it and adds a test. The behaviour changes in one place only
(below, "What changes").

## What stays exactly as it is

- The two trees staged: `meta-state/` and the run's `generated/`, by
  pathspec, never a bare `git add`.
- The files never staged whatever the ignore rules say, and the warning
  that names them.
- The public-safe scan before the index is touched, and its refusal.
- A root outside a git repository: the commit is skipped with a
  warning.
- The message (`cs-image-system run <id>: <lifecycles>`, or `dry-run
  generation`) and the commit of only the paths the run staged.
- The warning's text for a skipped tree: `Meta-state commit: <path> is
  gitignored here; not committing it`.

## What changes

The commit names to `git commit` only the trees git knows (those with
staged changes or files it tracks), and makes no commit when none has
staged changes (Clarification Q4, research R10). Before, it named both
trees, and `git commit` refused a tree that held nothing git knows: a
tree of ignored files only, or an empty `meta-state/`. The run then
failed instead of committing the other tree.

## The ignore cases, as the guide states them and the test proves them

The [data model](../data-model.md) gives the four cases in full. In
words:

1. A tree whose folder the repository ignores (a `.gitignore` line
   `generated/`, say) is left out of the commit, with a warning naming
   it. The other tree is committed.
2. When both folders are ignored, nothing is committed. That is not an
   error.
3. When neither is ignored, both are committed.
4. Files the repository ignores inside a tree it does not ignore (a
   line `generated/*` or `*.tf`) are never staged unless git already
   tracks them, and no warning names them or the tree.

The starters commit both trees, so cases 1, 2 and 4 arise only in a
repository that chose to ignore one. The guide says so.

## What the guide no longer says

The guide no longer says that this repository ignores the fixture's
`generated/`. Neither this repository nor any fixture ignores it
(research R1).
