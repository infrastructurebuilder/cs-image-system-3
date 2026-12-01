# Contract: the Okta plugin's repository

**Feature**: [spec.md](../spec.md) | **Decisions**: [research.md](../research.md)

The repository keeps the contract of the Google Cloud family's
([specs/005-relocate-gcp-provider/contracts/family-repository.md](../../005-relocate-gcp-provider/contracts/family-repository.md)):
the five lifecycle targets, ranges on the SDK, the strict session, CI
running the acceptance tests, the release that refuses a version the
index ever held. What differs, the CI's triggers among it:

| Item | The Okta plugin's |
| --- | --- |
| Repository | `infrastructurebuilder/cs-image-system-okta`, work on `develop` |
| Distribution | `cs-image-system-okta-opa-plugin` (one) |
| Entry points | group `okta_opa_plugin`; bootstrap `okta`; commands `okta_opa_plugin` (`workload`, `verify login`); modules |
| `just test` | lint, type check, surface check, `packages/okta-opa-plugin/tests`, `tests/instance` (the last with the AWS family from the index) |
| CI | `.github/workflows/ci.yml` runs `just test` on every push to `develop`, on every pull request, and when dispatched by hand; a push to another branch runs nothing until it is opened as a pull request. The Google Cloud family's runs on every push; this is the narrowing of FR-003, recorded 2026-12-01 |
| Live tests | none applied; a read-only lookup against the OPA team only by dispatch (the `lookup` job), with the team's key pair (`TF_VAR_NOS_KEY`, `TF_VAR_NOS_SECRET`) as secrets, never echoed |
| An operator types | the system's one install form, with the `okta` extra beside the extras of the tree's runtimes and the release's version pinned: [OPERATIONS.md, "Installing a release"](../../../docs/OPERATIONS.md#installing-a-release). A bare `uv tool install 'cs-image-system[okta]'` reads PyPI alone and installs 0.1.12, whose `okta` extra takes the plugin as this repository last built it, not the plugin's own releases |
