# Reminders

Things to check at intervals collect in this file: the standing reviews
under "Monthly General Items", the questions to settle "Before 1.0" and
the GCP account housekeeping. The system's work in flight stays in [specs/](specs/README.md).
The assistant raises each item when it falls due and records the
outcome here, so this is the one current page besides docs/CHANGES.md
and docs/INCIDENTS.md that carries dates by design.

## Monthly General Items

### F44: a verification starts a machine its operator switched off

**Reviewed monthly: next on or after 2026-12-09.** Each review is the
operator's decision: keep the behaviour, or make it a stage (a
verification SKIPS a machine that is off unless it is asked to start it).
Write each review below with its date and its outcome.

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
- 2026-12-09: (open)
- 2027-01-09: (open)
- 2027-02-09: (open)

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

**Reviewed monthly; the end of service is the second week of June 2027.**
Podman 6 dropped Intel Macs, so this Mac runs the Podman 5.8 that Podman
Desktop bundles (5.8.9 when stage 109 proved it), supported until that date
([the Podman Desktop team's note](https://podman-desktop.io/blog/intel-mac-podman-6-transition)).
Each month, check three things and write the outcome below:

1. Whether the date has moved (the note above, and Podman Desktop's release
   notes).
2. Whether a 5.8 patch release has come out since the last review, and
   whether Podman Desktop still installs it on this Mac.
3. Whether `just test-podman-desktop-cycle` still passes (the operator
   starts the machine; the leg never does), if anything about the container
   runtime changed that month.

On or after the end date the leg is retired from the Intel Mac and the
standing proof is the Linux host (the "Limits" paragraph in
[docs/OPERATIONS.md](docs/OPERATIONS.md), under the Podman Desktop leg);
that is a documentation and recipe change, so it becomes a stage then.

**The reviews.**

- 2026-12-02: (open)

## After the next release cycle

### Base's two entry points move to the engine

**Raise after the release that follows stage 113's** (the operator,
2026-11-14, at the questions for stage 113). Stage 113 splits `base`
into a kit and an engine and keeps the two entry points that name
engine modules in the kit's `pyproject.toml`: the base plugin
(`cs_image_system.plugins.base`, `engine.init`) and the terraform module
directory (`cs_image_system.modules`, `base:tfmodules`, which holds the
bootstrap's `bootstrap_github`). That keeps every `.csis-module`
stamp's `plugin:` at `base`, so no tree's module copies change at that
release. The cleaner form moves both to the engine's distribution;
the module entry's namespace then becomes `engine`, every stamp
changes, and every tree refreshes its modules at its next take, which
the take now does by itself (stage 112). Plan it as a stage of its
own then.

- After the next release cycle: due since 0.1.11; specified 2026-11-22 as
  [specification 011](specs/011-engine-owns-its-entry-points/spec.md)
  (open until it is complete)

### Specifications 013 and 002: one convergence check each

**Raise once the next release of this repository is out** (its tag
pushed and the runs it started finished). One `/speckit-converge` run on
each of the two specifications below, and no more: whatever a run
finds, report it, write the outcome on its line below and stop; a
further run is the operator's to ask for.

**Specification 013.** The operator, 2026-11-28, on closing
[specification 013](specs/013-testpypi-until-1-0/spec.md): "I want you
to remember to check 013 for convergence one time after we do the next
release." It is closed with two conditions of the definition of done not
holding: a `/speckit-converge` run after its last task (T093), and a
release whose runs all pass. Run `/speckit-converge 013` once, and read
that release's runs with it. If the run appends no task and the runs are
green, the specification is complete: set its row in
[specs/README.md](specs/README.md) (✅ and the date) and its status line.

**Specification 002.** The operator, the same day: "add 002 to the check
after the next release." Phase 8 of
[specification 002](specs/002-first-dry-run/spec.md) (T036 to T041) was
done after its convergence of 2026-11-28, so the definition of done owes
it one run. Run `/speckit-converge 002` once, at the same time. The next
release is also its own task T032; the reference's take (T033) and the
walk by someone new (T034) stay the operator's, and the specification is
complete only when those are done too. If the run appends no task, set
its row in [specs/README.md](specs/README.md) to ✅ with the date.

- 013, after the next release: (open)
- 002, after the next release: (open)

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

### The Okta repository's specification 002: names on a machine, and Okta's ids

**Raise once the release carrying specification 010 is out** (contract
0.5.1, on TestPyPI). The operator's decision of 2026-11-22 (spec 010's D3): after a
live, read-only look at one enrolled machine (`getent group 180007`,
`getent group sft_coops_user`, `grep sft_ /etc/group /etc/passwd`),
specify in cs-image-system-okta the naming rules (one name per gid on an
Okta machine: the POSIX delegate's group beside the agent's `sft_` group;
what persists) and the Okta plugin's id claims and pool (its attribute
options, read-only), against contract 0.5.1.

- After the release carrying spec 010: (open)

## Before 1.0

Raised when the first 1.0 release is planned, not on a date.

### The nine variable-override ignores

**Revisit before 1.0** (the operator, 2026-11-12, at hygiene bundle
XXV item 5). Nine pydantic fields carry `# pyright:
ignore[reportIncompatibleVariableOverride]` where a subclass narrows a
field's type on purpose: `credentials` on the AWS runtime model,
`variables` on the storage models of tf-docker (one), tf-ebs (three)
and tf-gcp (three), and `description` on the OS builder's runtime
config. The narrowed type is what refuses an unknown key, and pyright's
invariance rule cannot say "narrowed only". The decision that day: the
ignores stand. The question to settle before 1.0: keep them, or make
the base models generic over the field's type so that no ignore is
needed (a refactor across base and four plugins).

- Before 1.0: specified 2026-11-22 as
  [specification 012](specs/012-narrowed-fields-without-ignores/spec.md)
  (open until it is complete)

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
