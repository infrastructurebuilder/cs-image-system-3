# Data model: the meta-state commit and the repository's ignore rules

There is no stored data. This specification changes what the commit does
in one place only (Rules, below). The one structure is the set of cases
the guide describes and the test proves: what the configuration
repository's ignore rules say about each of the commit's two trees.

## The trees

| Tree | What it holds | Committed by the starters |
| --- | --- | --- |
| `meta-state/` | the records of live resources, pins, lineage, launch parameters | yes |
| the run's `generated/` | the emission: the generated IaC per lifecycle | yes (`docs/examples/_skeleton/.gitignore`, lines 26 and 27) |

## How the ignore rules can stand toward a tree

| State | Example ignore line | What `git check-ignore` says of the folder | What the commit does with the tree |
| --- | --- | --- | --- |
| not ignored | none | not ignored | stages and commits its changes |
| the folder ignored | `generated/` | ignored | leaves the whole tree out, with a warning that names its path |
| files inside ignored, the folder not | `generated/*`, or `*.tf` | not ignored | stages the tree; git leaves the ignored files out; no warning names the tree |

## The four cases (User Story 2, FR-005)

| Case | `meta-state/` | `generated/` | The commit | Warnings that name a tree |
| --- | --- | --- | --- | --- |
| 1 | not ignored | folder ignored | made; holds `meta-state/` only | one, the `generated/` path |
| 2 | folder ignored | folder ignored | none | two, one per tree |
| 3 | not ignored | not ignored | made; holds both | none |
| 4 | not ignored | files inside ignored (`generated/*`) | made; holds `meta-state/` only | none |

## Rules

- The commit never stages an untracked path the ignore rules cover. It
  leaves a covered folder out itself, with a warning, because naming an
  ignored folder to git makes the staging fail (research R4). Git leaves
  the covered files inside an uncovered folder out on its own, unless it
  already tracks them, and the commit gives no warning for them
  (research R3).
- The commit names to `git commit` only the trees git knows (those with
  staged changes or files it tracks) (Clarification Q4, research R10). A
  tree holding nothing git knows, such as one whose files are all
  ignored or an empty `meta-state/`, is no longer named, so it no longer
  fails the commit.
- When no tree is left, or none has staged changes, there is no commit.
  That is not an error.
- The files the commit never stages whatever the rules say (plans,
  state, key material: the guide's list above the sentence) are
  unchanged and out of this model.
