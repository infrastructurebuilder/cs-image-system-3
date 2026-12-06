# Contract: the AWS family's repository

**Feature**: [spec.md](../spec.md) | **Decisions**:
[research.md](../research.md) R1, R3, R4, R9, R11 to R15

The AWS family's repository keeps the contract the Google Cloud family's
does, word for word but for the names:
[specs/005-relocate-gcp-provider/contracts/family-repository.md](../../005-relocate-gcp-provider/contracts/family-repository.md)
(its lifecycle targets, what a package declares, CI, what an operator
types), as that repository has since grown (TestPyPI until 1.0, its
spec 001's installable rule, Spec Kit). What differs, or was added
after spec 005 (revised 2026-12-05):

| Item | The AWS family's |
| --- | --- |
| Repository | `infrastructurebuilder/cs-image-system-aws`, work on `develop`; public; GitHub's default branch to be `develop`, the operator's to set (`main` on 2026-12-05) |
| Distributions | `cs-image-system-aws-runtime-plugin`, `cs-image-system-aws-tofu-ebs-instance-plugin`, `cs-image-system-aws-state-plugin` |
| Internal pin | `aws-tofu-ebs-instance-plugin` on `cs-image-system-aws-runtime-plugin==<the family's number>` |
| Entry points | runtime `aws_plugin`; bootstrap `aws`; modules; instance `aws-tofu-ebs-instance-plugin`; state `aws_state_plugin` (unchanged) |
| Index | TestPyPI for every name of the system (`testpypi` sources and an `index-pins` group in the root manifest); PyPI for every third-party name |
| Live tests | `validate --online` against the fixture's AWS account (read-only, nothing created), by `just test-live` and CI dispatch, with the AWS identity (`AWS_ROLE_ARN`). The repository holds no secret on 2026-12-05: the secret and the read-only role's trust of this repository are the operator's to set before the first dispatch |
| Test stubs | `cs_image_system.aws_runtime.testing` ships in `cs-image-system-aws-runtime-plugin` (phase 1 here); its own suite, the system's `tests/cloud_starters` and the Okta plugin's instance suite use it |
| Installable rule | `scripts/installable` and its recipes, as the Google Cloud family's spec 001 states them: `just init` waits on the lock's TestPyPI versions, `just lock` on the floors, `just lock-upgrade` on the ranges and then the lock, the release on the floors before its bump, `just published <version>` on the three packages (60 minutes) |
| Release | `just release <part-or-version>` (index `test`; `pypi` refused until 1.0), copied from the Google Cloud family's script (it commits only when the bump or the lock changed something and tags in every case); the tag's push publishes to TestPyPI by trusted publishing (`publish.yml`, environment `testpypi`); then `just published <version>` |
| Trusted publishers | each of the three TestPyPI projects (they exist, published from cs-image-system-3) names this repository, `publish.yml` and `testpypi` before the first tag; the operator's |
| Spec Kit | `.specify/` with a constitution 1.0.0 derived from cs-image-system's 1.4.0, `.claude/skills/speckit-*`, `specs/README.md` (research R14) |
| Known defect carried | `complete`'s dry run on `aws-east1` (spec 005's T078), named in its README, not fixed by the move |
| An operator types | `uv tool install 'cs-image-system[aws]'` with the release's index form (`docs/OPERATIONS.md` "Installing a release") |
