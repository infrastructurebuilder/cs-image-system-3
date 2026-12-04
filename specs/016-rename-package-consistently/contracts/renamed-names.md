# Contract: the renamed names, the old-prefix refusal and the preflight warning

## What an operator installs

| Extra | Installs after this feature |
| --- | --- |
| `aws` | `cs-image-system-aws-runtime-plugin`, `cs-image-system-aws-tofu-ebs-instance-plugin`, `cs-image-system-aws-state-plugin` |
| `gcloud` | `cs-image-system-gcloud-runtime-plugin`, `cs-image-system-gcloud-tofu-plugin`, `cs-image-system-gcloud-state-plugin` |
| `all` | both of the above, the docker plugin and the Okta plugin, as today |

No extra installs an old name (US1 scenario 1).

## What a configuration writes

- Bare words: unchanged, and they emit and record as before (FR-003,
  FR-006).
- Qualified words: `gcloud-tofu/<word>`, `gcloud-state/<word>`,
  `aws-tofu-ebs-instance/<word>`, `aws-state/<word>`, each emitting what
  its bare word does (FR-004).

## The refusal of a prefix no installed plugin has (FR-005)

Given a qualified `type:` word whose prefix no installed plugin has, and
whose bare word one or more installed plugins register under the same
classification, `validate` (and every command that reads the
configuration) refuses it as one configuration error carrying:

- the word as written;
- that no installed plugin has that prefix;
- each qualified form the installed plugins register for the bare word,
  and the bare word itself when one class answers to it.

The tests assert those parts, not the sentence (Constitution IX). A
qualified word whose bare word no installed plugin registers keeps
today's refusal.

## The preflight warning (FR-010)

`just preflight` prints, for each classification and each set of bare
words two different classes from two namespaces register, one line
carrying:

- both namespaces, each with its distribution;
- the shared words;
- the classification;
- what to do: uninstall one, or reinstall.

The line is a warning: the command's exit does not change because of it.
One class several plugins register (the `tofu` checker) is not warned
of. A normal install (this repository's workspace, the reference
configuration's, the fixtures') prints no such line.

## The release notes (FR-008)

- The Google Cloud family's 0.2.3 GitHub release, and the GitHub
  release on the system's tag for the release that first carries the new
  names, each say which packages were renamed, from what to what, and
  that an environment upgraded in place is reinstalled or has the old
  names uninstalled. (The system's `docs/CHANGES.md` row is written by
  the release itself as `release <version>` and carries neither.)
- `docs/OPERATIONS.md`, where it describes taking a release, says the
  same reinstall advice for an environment upgraded in place.
