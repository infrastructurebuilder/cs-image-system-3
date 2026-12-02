# Research: A release's walk waits until what it published can be installed

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

Read 2026-12-02 on `develop` at `39996c1a`, and from the release of
0.1.15.dev1 that morning.

## R1. What happened

**Read** (the release's log and the runs): Publish on `v0.1.15.dev1`
ended at 14:57:55 UTC. The tag's CI and `main`'s CI, started with it at
14:55, reached their isolated run outside the workspace at about 14:58:20
and 14:58:37: `scripts/isolated-run` read TestPyPI's simple page, which
listed `cs-image-system-tofu-roots 0.2.4` (and `hashicorp-utils 0.2.4`),
so it chose the published version; `uv` then could not find it ("there
is no version of cs-image-system-tofu-roots==0.2.4"). Both passed on a
rerun of the failed job. The release-take waited until `index-knows`
said TestPyPI listed `cs-image-system 0.1.15.dev1`, then ran `UV_REFRESH=1
just take 0.1.15.dev1`, whose `uv tool install --force --refresh ...
"cs-image-system[aws,gcloud,docker,okta]==0.1.15.dev1"` failed with its
output thrown away (`>/dev/null 2>&1`); a second try failed the same
way; run by hand a few minutes later with its output shown, the same
command resolved 70 packages and installed; a third take went through.

**Chosen**: the cause is that a version is listed (by one page, from
one cache node) before the installer, asking its own way, can install
it. The question every waiter asks must be the installer's own.

## R2. What the release-take asks (D1)

**Read**: `release.py` `wait_listed` (1317-1332) asks `index-knows`
every `index_interval` (30) seconds, `index_wait_minutes` (60) at most,
whether the simple page lists the umbrella. The umbrella's `all` extra
(root `pyproject.toml` 66) names every extra; at a release the umbrella
pins every workspace package and every family released elsewhere
exactly, so resolving `cs-image-system[all]==<version>` touches every
package the take could need.

**Chosen**: the wait asks `index-knows --installable
'cs-image-system[all]==<version>'` and returns only after two
consecutive yes answers, thirty seconds apart, within the same sixty
minutes; at the bound it says the last answer's reason (the package uv
names) and refuses as today, the release staying done.

**Rejected**: reading the take's own extras from the reference (`just
extras` there): a second source for what the take needs, and `all`
covers it; waiting a fixed time after Publish: a guess, slower when
TestPyPI is quick and still racing when it is slow.

## R3. The mode: installable, asked afresh

**Chosen**: `index-knows --installable <requirement>...` runs `uv pip
install --dry-run --refresh --no-cache --python <the running python>
--target <a scratch directory>` with the release's index form
(`--index-url https://test.pypi.org/simple/ --extra-index-url
https://pypi.org/simple/ --index-strategy unsafe-first-match`), and
exits 0 when it resolves, 1 with the resolver's reason (its `cause:` or
last lines) when it does not, 2 when the index could not be asked (a
network error). It installs nothing. `--no-deps` is passed when the
caller asks for one package alone (the isolated run).

**Rejected**: reading the simple page more carefully (the page was
right; the installer's view was behind it); a new script (003's FR-016).

## R4. CI's isolated runs (D2)

**Read**: `scripts/isolated-run` `published_versions` (142) reads the
simple page; a version listed is installed from the index, one not
listed is taken from this checkout's build ("development install"), and
the line says which (`FROM_INDEX`, `FROM_BUILD`).

**Chosen**: a version the page lists is installed from the index only
when `index-knows --installable --no-deps '<name>==<version>'` says yes;
otherwise it is taken from this checkout's build and the line says
"listed but not yet installable: from this repository's build". No
waiting: the build is what an unpublished version gets, so the run's
proof is the same, and CI stays as fast as today.

**Rejected**: waiting for the published one (minutes on every release's
push, for a choice the run already makes for unpublished versions).

**Amended at implementation (2026-12-02)**: a listed version that does
not install and is not this checkout's build (an old end of the range)
cannot take the build's place, so the run refuses that end by name
rather than move it silently; and since one yes can come from a cache
node ahead of the one the install meets, an install from the index that
cannot find the version is treated as a no (convergence, T027). The
final release's starters wait the release-take's way before they are
published (T028), so the template repositories' CI does not race the
upload either.

## R5. The take (D3)

**Read**: the take recipe is the skeleton's
(`docs/examples/_skeleton/Justfile` 114-180), carried by every starter
and by the reference configuration (identical at line 178); a starter or
the reference gets a newer one from `cs-image-system init-config .
--force`, run when it moves `.csis-version`.

**Chosen**: the install is tried every thirty seconds for ten minutes
(an install changes nothing until it succeeds, FR-008); its output is
kept, and on giving up the take prints the installer's last lines with
its refusal. The release-take's own wait (R2) is what protects the next
release, since the reference runs its old recipe for it.

## R6. The documents

**Read**: `docs/OPERATIONS.md` 2591 and 3951 advise `gh run rerun <run>
--failed` for a run that failed on an outage or after a release;
`docs/DAILY_DRIVER.md` 1292 a row for an install failing in CI.

**Chosen**: keep the advice for an outage (a real one still happens);
remove it for a run on a release's own pushes, which now waits or builds.
