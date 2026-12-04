# Data model: the renamed packages

## A provider's package

| Field | Rule |
| --- | --- |
| Distribution | `cs-image-system-<namespace>-plugin`; the four renamed ones are in the table below |
| Import package | `cs_image_system.<namespace with - as _>_plugin` |
| Entry point | the package's own, under the group of its kind; its name is not the namespace |
| Namespace | derived from the distribution (`cs-image-system-` and `-plugin` dropped, `namespace_of_distribution`) |
| Version | the Google Cloud family's three: one number (0.2.3 the first under the new names); the AWS two: the workspace version |
| Published | TestPyPI until 1.0, by trusted publishing from its repository's publish workflow |

| Old distribution | New distribution | Old import | New import | Repository |
| --- | --- | --- | --- | --- |
| `cs-image-system-tf-gcp-plugin` | `cs-image-system-gcloud-tofu-plugin` | `cs_image_system.tf_gcp_plugin` | `cs_image_system.gcloud_tofu_plugin` | the Google Cloud family's |
| `cs-image-system-gcs-state-plugin` | `cs-image-system-gcloud-state-plugin` | `cs_image_system.gcs_state_plugin` | `cs_image_system.gcloud_state_plugin` | the Google Cloud family's |
| `cs-image-system-tf-ebs-instance-plugin` | `cs-image-system-aws-tofu-ebs-instance-plugin` | `cs_image_system.tf_ebs_instance_plugin` | `cs_image_system.aws_tofu_ebs_instance_plugin` | this one |
| `cs-image-system-tf-s3-state-plugin` | `cs-image-system-aws-state-plugin` | `cs_image_system.tf_s3_state_plugin` | `cs_image_system.aws_state_plugin` | this one |

The package directories follow the distributions
(`packages/gcloud-tofu-plugin/`, `packages/gcloud-state-plugin/`,
`packages/aws-tofu-ebs-instance-plugin/`, `packages/aws-state-plugin/`).
The modules inside keep their names (`tf_gcp_models.py`,
`tf_s3_state_builder.py` and the like): they name what they hold, and
renaming them moves nothing a user sees.

## A namespace

| Old | New |
| --- | --- |
| `tf-gcp` | `gcloud-tofu` |
| `gcs-state` | `gcloud-state` |
| `tf-ebs-instance` | `aws-tofu-ebs-instance` |
| `tf-s3-state` | `aws-state` |

## A type word

Unchanged (FR-006): `tofu-gce`, `tf-gcp`, `tf-gcp-pd`, `tf-gcp-gcs`,
`tf-gcp-filestore`, `gcs`; `tofu`, `tf-aws`, `tf-aws-ebs`, `tf-aws-efs`,
`tf-aws-s3`, `s3`. The storage word `tf-gcp` and the old namespace
`tf-gcp` are different things: the word stays, the namespace goes.

## A qualified word's resolution

| The word | Its namespace | Its bare word | Result |
| --- | --- | --- | --- |
| `gcloud-tofu/tofu-gce` | installed | registered there | resolves, as the bare word does (FR-004) |
| `tf-gcp/tofu-gce` | held by no installed plugin | registered under another namespace | refused, naming `gcloud-tofu/tofu-gce` (FR-005) |
| `gcloud-tof/tofu-gce` (mistyped) | held by no installed plugin | registered under another namespace | refused the same way |
| `tf-gcp/nothing` | held by no installed plugin | registered nowhere | today's refusal: the type is unknown |
| `tofu-gce` with an old and a new package both installed | | two different classes answer | today's ambiguity refusal, naming both qualified forms; `just preflight` warns (FR-010) |

## Contract package 0.5.5 (FR-009)

Two statements, no member: `packages/contract/README.md`'s entries for
`PluginConformanceError` and `PluginNamespaceError` give the message as
the cause alone and the logged line as `Plugin <name> (<distribution>)
is skipped: refused: <cause>`; `SessionStatus.renew` (the contract's class; the engine's `SessionInfo` copies it)'s description says it
is printed when the session is absent, has lapsed, or is too short for
the expected run.
