# Reminders

Things to check at intervals collect in this file: the standing reviews
under "Monthly General Items", the questions to settle "Before 1.0" and
the GCP account housekeeping. The system's work in flight stays in [specs/](specs/README.md).
The assistant raises each item when it falls due and records the
outcome here, so this is the one current page besides docs/CHANGES.md
and docs/INCIDENTS.md that carries dates by design.

## Monthly General Items

### F44: a verification starts a machine its operator switched off

**Next review: once the entire reference set has been rebuilt from
scratch, not on a date.** The operator, 2026-12-06: "we will verify the
F44 reminder once we've rebuilt the entire reference set from scratch."
The rebuild is the reference configuration's specification 001 (the
reset, in cs-image-system-testconfig); until it is done the item is not
raised by date. Each review is the operator's decision: keep the
behaviour, or make it a stage (a verification SKIPS a machine that is
off unless it is asked to start it). Write each review below with its
date and its outcome.

**The finding.** The walk's F44 (2026-10-09, stage 14f; seen in the
machine's own boot log and in CloudTrail). `verify instance` on a stopped
machine starts it, checks it and stops it again (stage 57's bounded
exception); the daily driver's failure table said the opposite. The
operator's decision that day: "let's keep the behavior for F44 but make a
very prominent note about it somewhere. We should revisit that question at
least once a month for the next 4 months." The note is made:
[docs/DAILY_DRIVER.md](docs/DAILY_DRIVER.md) 3.5 in capitals, and the section 6 row
corrected.

**The reviews.**

- 2026-11-09: reviewed 2026-11-11 (the first session after the date).
  Kept: a verification still starts a machine that is off.
- 2026-12-09: put off by the operator on 2026-12-06 until the reference
  set has been rebuilt from scratch; held then, on the rebuilt set.
- 2027-01-09: (open; whether it stands is settled at the review above)
- 2027-02-09: (open; whether it stands is settled at the review above)

### STARTER_PUSH_TOKEN renewal

**Expires 2027-10-25; raise the renewal from 2027-09-25.** The token
(`cs-image-system-starter-repos-token`) is the fine-grained token behind the
`STARTER_PUSH_TOKEN` secret, which lets a release's tag push the template
repositories (Contents and Workflows read/write; see
[docs/OPERATIONS.md](docs/OPERATIONS.md), the credentials table). The
`starters` job of the Publish workflow (`.github/workflows/publish.yml`) asks
only whether the secret is set: with none it SKIPS the template repositories
and says so in its summary, and nothing else fails; with an expired or wrong
token it runs and fails at its push, on a final version's tag, and is run
again once the token is renewed. Renew it before it expires, then set the
secret again (`gh secret set STARTER_PUSH_TOKEN --repo <owner>/<repository>`).

**The renewals.**

- (none yet)

### Podman on the Intel Mac: end of service, June 2027

**Next raised on Monday 2027-04-26, the last Monday of April, to prepare
for the change; the end of service is the second week of June 2027.**
It is not reviewed monthly (the operator, 2026-12-06: "I don't need to
review it monthly. I just need to prepare for the change.").
Podman 6 dropped Intel Macs, so this Mac runs the Podman 5.8 that Podman
Desktop bundles (5.8.9 when stage 109 proved it), supported until that date
([the Podman Desktop team's note](https://podman-desktop.io/blog/intel-mac-podman-6-transition)).
On 2027-04-26, check three things and write the outcome below:

1. Whether the date has moved (the note above, and Podman Desktop's release
   notes).
2. Whether a 5.8 patch release has come out since the last review, and
   whether Podman Desktop still installs it on this Mac.
3. Whether `just test-podman-desktop-cycle` still passes (the operator
   starts the machine; the leg never does).

On or after the end date the leg is retired from the Intel Mac and the
standing proof is the Linux host (the "Limits" paragraph in
[docs/OPERATIONS.md](docs/OPERATIONS.md), under the Podman Desktop leg).
That is a documentation and recipe change; the reminder of 2027-04-26
is the time to prepare it, about six weeks before the date.

**The reviews.**

- 2026-12-02: not held. On 2026-12-06 the operator ended the monthly
  review and set the next reminder to Monday 2027-04-26.

## After the next release cycle

### A later specification: `ansible_python_install_command` as a general Python install

**Raise when the next specification is chosen** (the operator,
2026-12-10: "note the python rename for a later spec. Keep the
explanation that you just gave me around so we can talk about it more
then"). Nothing is decided; this holds the explanation for that talk.

**Why the member is on the OS type.** Ruling N28
([DESIGN.md §2m](docs/DESIGN.md)): every shell line that installs a
package on an image is the OS type's, answered through the contract's
hooks on `OsBuilderModelProtocol` (`package_install_command`,
`package_update_command`, `service_enable_command`, ...); a plugin
that needs something on an image names packages and never writes a
package manager's command line. Ansible needs a Python on the bake
target to run its modules, and installing one is such a line, so the
ansible plugin asks the image's OS type for it.

**Why it is not `package_install_command("python3")`.** A Python
ansible can use is more than one package. The first AWS bakes on
RHEL 8 died gathering facts: the only Python was 3.6, which
ansible-core no longer supports
([INCIDENTS.md](docs/INCIDENTS.md), "The module interpreter").
So the dnf type tries `python3.12`, `3.11` and `3.9`, else whatever
`python3` is (`yum` where an image has no dnf); the apt type installs
`python3` when there is none; the alpine type `apk add`s it. Which
versions a release offers, under which names, is the OS type's
knowledge.

**Who asks it.** The ansible plugin's `_python_prep_line`
(`packages/ansible-plugin/src/cs_image_system/ansible_plugin/ansible_builder.py`)
runs the root family's line as root, then pins the newest `python3.x`
at `/usr/local/bin/csis-ansible-python`, which the bake hands ansible
as its interpreter. The engine's mod tests
(`packages/engine/src/cs_image_system/engine/mod_tests.py`) ask the
same. The kit's default (`OsBuilderModel`) refuses, naming the type,
for a type with no package manager. The members are declared in
`packages/contract/src/cs_image_system/contract/operating_system.py`
and answered in `packages/default-os-plugin` (`dnf_type.py`,
`apt_type.py`, `alpine_type.py`).

**The question.** It is the one member of that protocol named for one
tool, though what it does is "leave a usable, modern Python". The
general shape is a `python_install_command` (or similar) with ansible
as one caller. A rename changes the contract (its own version), the
kit's surface, the default OS plugin, the ansible plugin and the
engine, and any family that answers the member, so it wants a
specification of its own.

## Before the next image provider

### F1: pair an image provider with its runtime by distribution

**Raise before any specification that adds an image provider** (a
family moving its image work into one, as specification 018 did for
docker), **or that renames a family that ships one**. The operator,
2026-12-10: "accept F1 and remind me of F1's fix before the next image
provider".

**The edge.** Specification 018's second converge run found it (F1;
[plan D7's dated note](specs/018-docker-plugin-by-concern/plan.md)).
Discovery refuses an image provider whenever another distribution
registers its runtime word, even when the provider's own distribution
registers that word too
(`packages/engine/src/cs_image_system/engine/loader.py`,
`refuse_providers_of_anothers_runtime`). Two plugins that register
one bare word under different namespaces both load, so with a second
distribution registering, say, `docker`, the docker plugin's own
provider is refused and its runtime answers its image work with the
kit's defaults. No installation the system ships holds such a pair
today; a renamed family installed beside its old name, once it ships a
provider, would.

**The fix, as far as it was sketched.** Two changes, a small
specification of its own:

1. Discovery refuses a provider only when its own distribution does not
   register its runtime word.
2. The kit's lookup (`image_provider_class_for`,
   `packages/base/src/cs_image_system/base/image_sources.py`) stops
   finding a provider by the bare word alone, which would hand docker's
   provider to the other runtime once (1) keeps it: it pairs a provider
   with the runtime class of its own distribution. The preferred way:
   the registry records which distribution each namespace came from
   (the loader already derives namespaces from distributions), so no
   plugin author writes anything new. The other way, a provider naming
   its runtime's namespace, adds a member to the contract's
   `ImageProviderProtocol`.

Tests for "own distribution plus a foreign runtime of the same word"
(the provider kept and answering its own runtime, the foreign runtime
on the kit's defaults), the docker README's provider section and
`docs/WRITING_A_PROVIDER.md`'s "What discovery refuses" brought in
line, D7's note closed. The kit moves to its next version, then a
release and the reference's take. Roughly 10 lines in the loader, 20
to 40 in the kit, 3 or 4 tests, 2 document edits.

## After specification 008

### A specification to take the Okta plugin past read-only

**Raise once specification 008 is complete** (the Okta plugin in
infrastructurebuilder/cs-image-system-okta). The operator, 2026-11-22:
Okta's part is read-only today (the system looks Okta's users up and
never writes them) and that remains so for now, but it should change
soon. Write a specification, in the Okta plugin's own repository, that
extends the plugin's capabilities past read-only. Weigh with it the
operator's note of the same day that the Okta plugin should, by default,
tell Okta's agent to keep user accounts persistent on a machine, unless
specification 010's research R-names has placed that elsewhere.

- After specification 008: (open)

### The Okta repository's specification 003: names on a machine, and Okta's ids

**Raise once the release carrying specification 010 is out** (contract
0.5.1, on TestPyPI). The operator's decision of 2026-11-22 (spec 010's D3): after a
live, read-only look at one enrolled machine (`getent group 180007`,
`getent group sft_coops_user`, `grep sft_ /etc/group /etc/passwd`),
specify in cs-image-system-okta (its specification 003; renumbered 2026-12-04 from 002, which the installable rule took) the naming rules (one name per gid on an
Okta machine: the POSIX delegate's group beside the agent's `sft_` group;
what persists) and the Okta plugin's id claims and pool (its attribute
options, read-only), against contract 0.5.1.

The look at the machine is this specification's first step, not
specification 010's: on the operator's word of 2026-12-09, 010's T003
moved here and is checked there as not done in it.

- After the release carrying spec 010: (open)

## After specification 015

### The installable rule in every other family's code

**Raise once specification 015 is merged.** The operator, 2026-12-02,
clarifying [specification 015](specs/015-testpypi-race/spec.md): 015
makes this repository's release walk wait until what a release published
is installable, not merely listed (`scripts/index-knows --installable`),
and keeps the Google Cloud and Okta repositories out of its scope; "a
reminder to apply the same rule to all other families of code" stands
here. Apply it wherever a family's code asks TestPyPI for a release just
published: its CI, its release recipe, its take of the system, with the
same `uv` resolve where `index-knows` is not reachable, under that
family's own specification. Record the outcome below.

**The outcome.**

- 2026-12-05: done in each family's own repository, under its own
  specification (the operator's "B"). The Google Cloud family adopted Spec
  Kit for it (its constitution 1.0.0, derived from this one's 1.4.0) and
  wrote its specification 001; the Okta plugin wrote its 002. Each carries
  its own `scripts/installable` (the same `uv` question as `index-knows
  --installable`): `just init` (CI) waits on the lock's TestPyPI versions,
  `just lock` on the floors, `just lock-upgrade` on the ranges as written
  and then on what it locked, the release on the floors before its bump,
  and `just published <version>` after the tag's push. Both complete and
  merged (the Google Cloud family's `5d90678`; the Okta plugin's
  `95b294f` and `96435c8`); no release needed. Their first real floor move
  and release record SC-001 and SC-002 there.

## Before 1.0

Raised when the first 1.0 release is planned, not on a date.

### Rename cs-image-system-3 back to cs-image-system

**Raise when 1.0.0 is being prepared, before it is cut** (the operator,
2026-12-06: "Remind me to rename cs-image-syste-3 back to
cs-image-system once we're prepared to release 1.0.0"). The repository's
`-3` is a working name; at 1.0 it takes the system's plain name back,
as the family repositories take their `-plugin` names (the Okta
plugin's specification 004, the AWS family's 001, the Google Cloud
family's 002). The rename is the operator's to start, and likely wants a
specification of its own like those three: the links and manifests that
name the repository, the trusted publishers, the starters, the
reference configuration, and whether the name `cs-image-system` is free
on GitHub.

- Before 1.0: (open)

### Whether the contract, and other shared packages, get repositories of their own

**Decide when 1.0.0 is being prepared, with the repository's rename
above** (the operator, 2026-12-06: "should we consider moving the
contract out of the cs-image-system-3 repo into its own repo so that it
can move at a different pace", and the same question for
`cs-image-system-hashicorp-utils` and
`cs-image-system-default-os-plugin`). The answer that day was "not
yet", for the reasons below; check each again when the question is
raised.

- **The contract.** It has its own version and every consumer names it
  by range, so its version already moves apart from the system's. It
  still changes with the core: of the 17 commits on `develop` that
  changed its source between 2026-11-01 and 2026-12-06 (one squash per
  specification), 16 also changed the engine or the kit, and
  specification 018 adds a kind to it. In a repository of its own, each
  such specification is two releases with the index's wait between
  them. Reconsider when specifications stop changing it with the core,
  or at the middle-number bump that removes the image work a runtime
  holds (after 018). It cannot be released by itself today: only a
  system `v*` tag publishes it. If a family is ever held up waiting for
  a system release to get a contract addition, a contract-only release
  from this repository is the smaller answer.
- **`cs-image-system-hashicorp-utils`.** The likeliest to leave: it
  imports only the contract, and the AWS, Google Cloud and Okta
  repositories already name it by range. It shares the Terraform line's
  version with `cs-image-system-tofu-roots`, which names it exactly, so
  the two would leave together; the docker plugin, which stays, needs
  both, and the core's test double keeps its roots in tofu-roots. Not
  before the Packer plugin has moved and 018 is done, since both change
  that line.
- **`cs-image-system-default-os-plugin`.** The cheapest to move and the
  least reason to: it has no outside vendor or account, and the core's
  own fixture and every family's tests need it, so moving it would tie
  the core's tests to an outside repository whose tests need the core
  (what specification 007's phase 1 removed for AWS).

**The checks.**

- 2026-12-09: checked again when the question was raised (the operator:
  "is it still ok to think about extracting the contract?"). Still not
  yet for the contract; thinking and drafting are fine. Since
  2026-12-06 no commit on `develop` has changed the contract's source:
  specifications 019, 020, 021 and 022, 007's phase 3 and its second to
  fourth converge rounds, 017's second round and three releases
  (0.1.19.dev1 to 0.1.21.dev1) left it alone, and the analysis remedies'
  0.5.7 (`e9b7ff69`) changed only its README and version: the first
  evidence for "when specifications stop changing it with the core".
  But specification 018, next in line (drafted, its questions answered,
  not planned), adds the image-provider kind to it with the kit and the
  docker plugin: from a repository of its own, two releases with the
  index's wait between them. Only a system `v*` tag still publishes it
  (`.github/workflows/publish.yml`). Recommended: move nothing before
  018 is done, and look again then; if a different pace is what is
  wanted, a contract-only release from this repository, on its own tag,
  is the smaller step. `cs-image-system-hashicorp-utils` and
  `cs-image-system-default-os-plugin` were not checked again.

- Before 1.0: (open)

### The four variable-override ignores left

**Revisit before 1.0** (the operator, 2026-11-12, at hygiene bundle
XXV item 5). Of the nine pydantic fields that carried `# pyright:
ignore[reportIncompatibleVariableOverride]`,
[specification 012](specs/012-narrowed-fields-without-ignores/spec.md)
removed the five a provider in this repository narrowed (the AWS
runtime's `credentials`, the docker volume's and the EBS, EFS and S3
storage's `variables`): each provider now names its class as the base's
type argument. Four are left:

- the OS builder entry's `description`, here: deferred until the
  patch-only rule ends, since removing it widens a kit surface entry
  (the operator, 2026-11-24);
- the Google Cloud family's three (the storage models of
  `gcloud-tofu-plugin`, in `tf_gcp_models.py`): the Google Cloud
  family's to remove in its own repository, in the same form, once it
  takes the kit 0.2.5 and the Terraform line 0.2.4, the first releases
  carrying the form, first released in 0.1.15.dev1 (a scratch proof of
  the rewrite type-checks at zero errors). *(2026-12-03: this said the
  kit 0.2.4 and the Terraform line 0.2.3, the versions specification
  012 built, which were never released.)*

## GCP account housekeeping (csis-sandbox)

The operator's standing reference for the GCP account's cost: the fixed
facts, how budget alerts are known to be read, the lookups that attribute
every charge, and the reminders that make the checks happen. The standing
rule behind all of it: the AWS account is not the operator's money, GCP
**is**. Nothing may keep running there beyond the bare minimum, a change
cycle that touches GCP ends by deleting what it created, and a run that
leaves a billable GCP resource standing says so.

### Fixed facts

- Project `csis-sandbox` (number 86233086783), region `us-east1`.
- Billing account **`csis-sandbox-test-billing-account`**, id
  `01C44E-196399-20313D`. The other account on the login,
  `0044EB-274140-3BF82B`, is closed.
- Billing export (standard) to the BigQuery table
  `csis-sandbox.csis_sandbox_billing_export.gcp_billing_export_v1_01C44E_196399_20313D`.
- **There are no credits on this billing account**: no trial, no
  promotion. Every charge is real money against the payment method. The
  only "credits" in the export are Google's automatic 100 % SKU discounts
  on Network Intelligence Center, which exactly cancel the charges they
  are attached to.
- What stands by decision: one released instance image and one base
  image (a few cents a week of image storage each), and the declared
  persistent disk `gce-data`, inside the Always-Free tier. No instance
  runs between cycles.

### Budget alerts, and how they are known to be read

GCP records that an alert was *sent*, never that it was *read*; the check
is on the receiving side.

1. **The mailbox filter.** Budget alerts come from
   `CloudPlatform-noreply@google.com` (display name "Google Cloud Billing
   Alerts"; the envelope sender rotates and is not a usable key). The
   filter matches that From address and stars, marks important and never
   archives, so a threshold mail cannot slide past unread.
2. **Delivery is proven.** The 1 % threshold has fired and been delivered
   to `mykel.alvis@gmail.com` with SPF, DKIM and DMARC passing; nothing on
   the account side needs changing. The Google Chat notification on the
   "csis billing" Monitoring channel is not useful and is ignored; email is
   the path.
3. **Five thresholds, five mails.** The budget "$10 Monthly Budget Alert"
   is a specified amount of **$10 a month** with thresholds on *actual*
   spend at 1 % ($0.10, the "something ran this month" ping), 25 %, 50 %,
   90 % and 100 %; a real overrun produces separate mails. "Email alerts to
   billing admins and users" is the only active recipient path; the
   Monitoring channel is linked; Pub/Sub is not.

The budget compares its thresholds against **net** spend (gross plus
credits), so the Network Intelligence Center discounts never push it toward
a threshold.

Console pages (three, not one):

- Budgets: Billing → the account → **Budgets & alerts**
  (`https://console.cloud.google.com/billing/01C44E-196399-20313D/budgets`);
  a budget's *Actions* step holds the thresholds and **Manage
  notifications**.
- Who receives "billing admins and users": Billing → the account →
  **Account management** → the Permissions panel
  (`https://console.cloud.google.com/billing/01C44E-196399-20313D/manage`).
  Expected: only the monitored mailbox; anyone else listed receives every
  alert.
- Credits: Billing → the account → **Credits**
  (`https://console.cloud.google.com/billing/01C44E-196399-20313D/credits`);
  its CSV is the record. Re-read only if Google announces a credit (it
  arrives by mail to the billing admin).

Neither a budget nor a notification channel has a "send test" button. The
reliable test is to make the budget fire: add a threshold below the month's
current net spend, save, and wait; budgets are evaluated a few times a day
and the mail arrives within hours, once per threshold per month.

### Lookups

### Monthly gross spend and discounts

Run from any shell with `bq` (read-only):

```sh
bq query --project_id=csis-sandbox --use_legacy_sql=false --format=pretty '
SELECT FORMAT_DATE("%Y-%m", DATE(usage_start_time)) AS month,
       ROUND(SUM(cost), 2) AS gross_cost_usd,
       ROUND(SUM((SELECT IFNULL(SUM(c.amount), 0) FROM UNNEST(credits) c)), 2) AS credits_usd,
       STRING_AGG(DISTINCT (SELECT STRING_AGG(DISTINCT c.name) FROM UNNEST(credits) c), ", ") AS credit_names
FROM `csis-sandbox.csis_sandbox_billing_export.gcp_billing_export_v1_01C44E_196399_20313D`
GROUP BY month ORDER BY month'
```

| Column | Meaning |
| --- | --- |
| `gross_cost_usd` | What the month's usage lists at before any credit. Not what the budget watches. |
| `credits_usd` | Everything Google took off; negative is good. Expected: the Network Intelligence Center discounts only. |
| `credit_names` | The credits present. Only "100 % discount for Network Intelligence Center …" strings are expected (their "until 2023" wording is Google's stale label; the discount still applies). A new name such as "Free Trial" would mean a credit appeared. |

Net spend for the month is `gross_cost_usd + credits_usd`; that is the
figure the budget compares against $10.

### What is costing money right now (per SKU, by csis label)

```sh
bq query --project_id=csis-sandbox --use_legacy_sql=false --format=pretty '
SELECT service.description AS service, sku.description AS sku,
       (SELECT value FROM UNNEST(labels) WHERE key = "csis_series") AS csis_series,
       ROUND(SUM(cost), 4) AS cost_usd
FROM `csis-sandbox.csis_sandbox_billing_export.gcp_billing_export_v1_01C44E_196399_20313D`
WHERE DATE(usage_start_time) >= DATE_SUB(CURRENT_DATE(), INTERVAL 30 DAY)
GROUP BY service, sku, csis_series HAVING cost_usd > 0
ORDER BY cost_usd DESC LIMIT 25'
```

What a line can be:

| SKU | What it is | Expected? |
| --- | --- | --- |
| Licensing Fee for RHEL … | A per-hour RHEL licence: a RHEL-licensed VM is or was running. The images are AlmaLinux, so any RHEL line means an unexpected VM. | No |
| E2 Instance Core / Ram running in Americas | vCPU and RAM hours of instances: a bake, or `gce-test` while it is up. | Only on bake days and while a cycle instance stands |
| Network Intelligence Center — Network Analyzer, Topology & Performance, Internet to Google Cloud Performance | Google meters these for every project with a VPC; each is cancelled by a matching 100 % discount, so its net is $0. Not a csis resource; nothing to delete. | Always, always with a matching credit |
| Storage Image (`csis_series` = an image name) | Storage of a standing image, a few cents a week each. A disposed image stays in the 30-day window but must not grow. | The released instance image and the current base image |
| Storage Image (`csis_series` NULL) | An unlabeled, foreign image: run `state query`. | No |
| Persistent disk | The declared 30 GB `gce-data` disk is inside the Always-Free tier and shows no line; a line means a bigger or foreign disk (a cycle instance's 200 GB boot disk bills about $8 a month while it stands). | No |

The two queries round differently and the second drops lines that net to
zero; use the first for the month's total and the second for attribution.

The weekly acceptance rule: **every line maps to a row in the table above
or to something you launched on purpose this week**. Anything else is an
orphan: find it with `cs-image-system state query`, then
`gcloud compute images list --no-standard-images` and
`gcloud compute disks list`, and dispose of it through the sanctioned
decommission, never by hand.

### Reminders

Each with an alert time; the title is the reminder, the note its body.

| Cadence | Title | Note |
| --- | --- | --- |
| Weekly, Monday 09:00 | csis billing review | Run the per-SKU query. Every line must match the table or something launched on purpose this week; the Network Intelligence Center lines must still net to $0 in the monthly query. `gcloud compute instances list --project csis-sandbox` must be empty unless something is meant to be running. |
| Monthly, 1st | csis budget-alert recipients | The budget is still $10 a month with its thresholds and the admin-email box ticked; the Permissions panel still lists only the monitored mailbox. Run the monthly query for last month's net total and compare it to $10. |
| After every bake day | csis orphan sweep | `cs-image-system state query` must show no foreign images or disks; `gcloud compute images list --no-standard-images` and `disks list` must match the recorded chain. |
| Whenever a GCE instance is launched | csis instance running | Its boot disk bills about $8 a month at 200 GB, plus vCPU and RAM hours, until torn down; tear down when the evidence is captured. |

**The weekly billing reviews.** Each with its date and what was found.

- Due Monday 2026-12-07: done by the operator on 2026-12-06, the day
  before it fell due; nothing was reported out of place. Next: Monday
  2026-12-14.
