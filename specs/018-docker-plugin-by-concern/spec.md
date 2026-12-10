# Feature Specification: The docker plugin registers storage, images and instances apart, and image work has a kind of its own

**Feature Directory**: `specs/018-docker-plugin-by-concern`

**Feature Branch**: `feature/018-docker-plugin-by-concern` (made 2026-12-06 with this specification; 007's phase 3, which the work waits on, merged the same day)

**Created**: 2026-12-06

**Status**: Complete, 2026-12-10 (62 of 62 tasks: the seventh converge run appended T060 and the eighth T061 and T062, a kit comment's, a test's name's and a design contract's wording, done the same day; the sixth appended T059, a record's wording, done the same day; the fifth appended T057 and T058, a docstring's and a contract comment's wording, done the same day with the contract moved to 0.5.9; the fourth appended T055 and T056, docstrings' and the guide's wording, done the same day with the kit moved to 0.2.12; the third appended T054, a code comment's wording, done the same day; the second appended T053, done the same day; the definition of done shown at T051: released in 0.1.22.dev1, every run it started passed, taken by the reference with `config-drift` exit 0, and both families pass with it, the AWS family after one test of its own changed on the operator's word, FR-012's note). Merged, 2026-12-09 (`38ef1755` on `develop`; 46 of 52 tasks; the release, its take and the families to come). In progress the same day: implemented to T040, converged once (T052 appended and done). Tasks ready the same day ([tasks](tasks.md), 51); planned the same day ([plan](plan.md)); clarified the same day, three more questions answered (Clarifications); drafted 2026-12-06, with its first four questions answered the same day

**Input**: User description: "Refactor docker plugin for storage, images, and instances." (the operator, 2026-12-06)

**Users served**: a plugin author, who maintains the docker plugin and
writes the next runtime (Azure, and the image builders getting
repositories of their own), and should find each of storage, images and
instances in one place, registered by itself; operators and an adopting
team, whose configurations keep working with no change of their words
or their emission.

**Advances (GOALS.md)**: "Be entirely plugin-based": image work becomes
a plugin kind of its own instead of a duty every runtime carries, so a
runtime and the images it holds are separate plugins that communicate
through the contract. It also serves "Manage images of target systems"
and "Manage storage of various types" by giving each its own registered
part in the docker plugin.

## Clarifications

### Session 2026-12-06

- Q: What shape should the docker plugin end in? → A: Three
  registrations in one package: storage, images and instances each
  register under a namespace of their own, in the one distribution
  `cs-image-system-docker-plugin`; qualified `type:` words change and the
  former ones are refused.
- Q: Where does the docker image-bake source (the Packer `docker` source
  and its tag post-processor) live? → A: It stays the docker plugin's, in
  its images part; the Packer builder keeps asking for the source blocks,
  as it does today, and never learns the docker source itself.
- Q: What does the images registration hold, since the contract has no
  image plugin kind? → A: Image work is split from the runtime: the
  contract gains an image-provider kind, the image work moves out of the
  docker runtime into the images registration, and the runtime keeps the
  daemon (the place).
  *Note, the same day, after the answer:* the question's "no image plugin
  kind" was loose. The loader has a kind named `image`, and it is the
  image builders' (Packer today); it also has a `storage` kind that no
  plugin registers under (storage roots register with the instance
  roots). What has no kind is the image work a runtime does on its own
  store, and that is what this answer splits out.
- Q: How does the new kind come in, under the patch-only rule (only the
  third number moves) and the families' contract range (`>=0.5,<0.6`)? →
  A: Additively: the contract's 0.5 line gains the image-provider kind
  beside the runtime's own image hooks. The docker plugin and the test
  double move to it here; the AWS and Google Cloud families keep answering
  image work through their runtimes until their own repositories move
  them; removing the runtime-held path is a later specification, at a
  contract middle-number bump the operator calls.

### Session 2026-12-09

- Q: During a docker bake, which part answers the questions about the
  temporary build container (the user the bake runs as, the commands
  that prepare it, how Ansible connects to it, how a session reaches
  it)? → A: B: they stay runtime questions in the contract, answered in
  the docker plugin's instances part, like power state and sessions;
  the images part answers only what makes and names an image: the
  Packer source and post-processor blocks, the source type, and the
  build id taken from Packer's result.
- Q: Should the rule that each part of the docker plugin imports nothing
  from another part (except the shared docker naming rules) be guarded
  by a permanent test, or checked once when the work merges? → A: A:
  checked once at the merge, by a quickstart command whose output is
  recorded; no permanent test (Principle IX).
- Q: If something asks the docker runtime itself for image work, rather
  than the images part (a Packer plugin released from its own repository
  before this change lands, say), what should it get? → A: A: the runtime
  forwards: when a runtime has an image provider registered, the kit's
  runtime base answers each image question by asking that provider, so
  callers need not change.

## Why

The docker plugin is one distribution with two halves, and neither half
follows the three things the system manages. The runtime half's one
runtime builder does three jobs: it reaches the daemon (the place), it
manages images (finding a source image, listing, inventory, retagging,
disposing, releasing, and the Packer source a bake uses), and it answers
for instances (a container's tags, power state, sessions, identity and
verification). The roots half registers the instance root and the volume
root together, under one namespace, `tf-docker`. Someone changing how
docker handles volumes, images or containers reads all of it to find
their part.

A runtime's image work is also the one concern with no plugin kind of
its own: every runtime must carry it. (The kind named `image` is the
image builders', the tools that bake; what a runtime does with the
images in its own store, finding, listing, retagging, disposing and
releasing them, is asked of the runtime.) The image builders are getting
repositories of their own (the Packer and mkosi plugins), and a third
cloud (Azure) is coming; each new runtime would copy the same mixing.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Each concern in its own registered part (Priority: P1)

A plugin author opens the docker plugin to change how it handles
volumes, images or containers, and finds that concern in one part with
its own registration and namespace: `docker-storage` for the volume
root, `docker-images` for image work, `docker-instances` for the
container root, beside the runtime, `docker-runtime`, which is only the
daemon.

**Why this priority**: this is the refactor asked for.

**Independent Test**: the installed plugin's registrations list the four
namespaces, each holding only its own concern; the runtime answers no
image question; every existing configuration's emission is unchanged.
*Note, 2026-12-09, clarification Q3:* the runtime still answers image
questions, by passing them to its provider; SC-001 says what is
measured, no image-work hook of the docker runtime's own.

**Acceptance Scenarios**:

1. **Given** the docker plugin installed, **When** its registrations are
   listed, **Then** they are `docker-runtime` (the runtime `docker`),
   `docker-images` (the image provider for the `docker` runtime),
   `docker-instances` (the instance root `tofu-docker`) and
   `docker-storage` (the storage root `tf-docker-volume`).
2. **Given** the docker runtime, **When** the system asks for image work
   on it (a source image, a listing, the inventory, a retag, a disposal, a
   release, a bake's source blocks), **Then** the docker images
   registration answers it, and the runtime builder holds none of it.
   *Note, 2026-12-09, the plan's decision D6 (the operator's choice):*
   the inventory answers for the whole daemon, so it stays the runtime's
   question; the images part lists its images, the instances part the
   containers and the storage part the volumes, and the runtime joins
   the three.
3. **Given** a bake on a docker runtime, **When** the Packer builder asks
   for its source and post-processor blocks, **Then** it gets them from
   the docker images part, as before, byte for byte.

---

### User Story 2 - Configurations keep their words and their emission (Priority: P1)

An operator or an adopting team runs the system after the change with
the same configuration.

**Why this priority**: a refactor that moves anything an operator wrote
or the system emits is not a refactor.

**Independent Test**: the docker plugin's fixture and the shared fixture
load, validate and emit byte-identical to their golden; a configuration
writing a former qualified word is refused in one line.

**Acceptance Scenarios**:

1. **Given** a configuration that writes the bare words `docker`,
   `tofu-docker` and `tf-docker-volume`, **When** it is loaded,
   validated and run dry, **Then** it behaves and emits exactly as before.
2. **Given** a configuration that writes `docker-runtime/docker`,
   **When** it is loaded, **Then** it loads as before (the runtime's
   namespace does not move).
3. **Given** a configuration that writes `tf-docker/tofu-docker` or
   `tf-docker/tf-docker-volume`, **When** it is loaded, **Then** it is
   refused in one line naming the words now registered
   (`docker-instances/tofu-docker`, `docker-storage/tf-docker-volume`),
   as the system already refuses a renamed plugin's former namespace, and
   nothing is generated or applied.

---

### User Story 3 - Image work is a kind any runtime can use (Priority: P2)

A plugin author writing a runtime (Azure next) gives its image work to
an image provider of its own instead of the runtime builder, and a
runtime that has not moved keeps working.

**Why this priority**: the kind is what lets the next runtime start
separated; the families must not break while they have not moved.

**Independent Test**: the test double's images are served by an image
provider of its own; the AWS and Google Cloud families, unchanged,
install beside the new system release and pass their own acceptance
tests.

**Acceptance Scenarios**:

1. **Given** a runtime with an image provider registered for it,
   **When** the system or a plugin needs image work on that runtime,
   **Then** the image provider answers it, whether the caller asked the
   provider or the runtime.
2. **Given** a runtime with no image provider registered (the AWS and
   Google Cloud families as released), **When** the system needs image
   work, **Then** it asks the runtime as it does today, and the result is
   the same.
3. **Given** two image providers registered for one runtime, **When** the
   configuration is loaded, **Then** it is refused in one line naming both.

### Edge Cases

- A family's released runtime pins the contract `>=0.5,<0.6`: the new
  kind arrives on the same line, so it installs with the system's next
  release unchanged.
- The image-bake source still reaches the Packer builder through the
  image work, and the Packer builder never names docker. A Packer plugin
  released from its own repository before this change lands still asks
  the runtime; the runtime forwards to the image provider, so its bakes
  are unchanged (FR-008). Asking the provider directly is that
  repository's own later change.
- The instance-side questions a runtime answers (a container's power
  state, sessions, identity, verification, and a bake's build container:
  its user, settle commands and Ansible's connection) stay runtime
  questions in the contract; in the docker plugin they live in its
  instances part, but they are answered for the runtime. Giving them a
  kind of their own is not part of this specification.
- The terraform modules (`docker_container`, `docker_volume`) stay
  package data of the one distribution, listed by `cs-image-system
  modules` as before.
- The bootstrap interview's container-host section is the runtime's and
  does not move.
- Specification 007 is still in progress and changes the test double and
  the core fixture; this specification starts after its phase 3 merges.
  *(2026-12-09: 007's phase 3 merged 2026-12-06, and 007 is complete.)*

## Requirements *(mandatory)*

### Functional Requirements

**The docker plugin**

- **FR-001**: The docker plugin MUST remain one distribution,
  `cs-image-system-docker-plugin`, installed by the `docker` extra.
- **FR-002**: It MUST register four parts, each under its own namespace:
  the runtime `docker` (`docker-runtime`), the image provider for the
  `docker` runtime (`docker-images`), the instance root `tofu-docker`
  (`docker-instances`) and the storage root `tf-docker-volume`
  (`docker-storage`).
- **FR-003**: The runtime part MUST hold only what reaches and describes
  the daemon (its address, its environment, its session status, its
  version check, its local stand-in); every piece of image work MUST be in
  the images part; the instance root and the container-side answers MUST be
  in the instances part, the build container's during a bake among them
  (the bake user, the settle commands, Ansible's connection, the session
  mechanism), which stay runtime questions in the contract; the volume
  root MUST be in the storage part.
  *Note, 2026-12-09, the plan's decision D6:* the runtime part also keeps
  the label rule, which images, containers and volumes share, and the
  runtime answers the inventory by joining the three parts' lists.
- **FR-004**: The Packer source and post-processor blocks for a docker
  bake, its source type and the build id taken from Packer's result MUST
  come from the images part, the blocks byte-identical to today's.
- **FR-005**: The bare words `docker`, `tofu-docker` and
  `tf-docker-volume`, and the qualified `docker-runtime/docker`, MUST load
  as before; `tf-docker/tofu-docker` and `tf-docker/tf-docker-volume` MUST
  be refused at load in one line naming the registered words, with nothing
  generated or applied.
- **FR-006**: The docker plugin's golden and the shared golden MUST be
  byte-identical after the change, read file by file; only a file that
  names a moved namespace may change.

**The contract and the core**

- **FR-007**: The contract MUST gain an image-provider kind: a plugin that
  answers image work for a named runtime. It is distinct from the
  existing `image` kind (the image builders), which does not change. The addition MUST be additive
  (the contract's third number moves) and MUST NOT remove or alter any
  runtime hook.
- **FR-008**: The system MUST send image work for a runtime to its image
  provider when one is registered, and to the runtime itself when none
  is; two providers for one runtime MUST be refused at load. The routing
  MUST live in the kit's runtime base: when a provider is registered for
  a runtime, each image question asked of the runtime is answered by
  asking the provider, so a caller that asks the runtime (a plugin
  released before this change among them) gets the provider's answer.
- **FR-009**: The test double MUST serve its images through an image
  provider of its own, so the core's tests prove both paths (a runtime
  with an image provider: the double; a runtime without one: a case the
  core's tests keep).
- **FR-010**: The SDK (the kit and the Terraform line) MUST offer the base
  an image provider is written against, and the runtime base's
  forwarding (FR-008), as additions to its declared surface (third
  number).
  *Note, 2026-12-09, the plan's decision D9:* the parenthesis names the
  SDK. Nothing of image work is in the Terraform line, so only the kit
  moves (0.2.10 -> 0.2.11).
  *Note, 2026-12-09, the operator's word ("move the terraform line"):*
  the Terraform line moved too, 0.2.7 -> 0.2.8, with no change of its
  surface: correcting a statement in `packages/hashicorp-utils/README.md`
  (FR-013) changed that package's published description, so its wheel.

**Proof and statements**

- **FR-011**: This repository's acceptance tests (`just test`) and the
  docker plugin's own (`just test-docker-alone`, both ends of its SDK
  ranges) MUST pass.
- **FR-012**: The AWS and Google Cloud families, unchanged, MUST install
  with the release carrying this change and pass their own acceptance
  tests.
  *Note, 2026-12-10*: not met as written. Against the release (T049)
  the Google Cloud family passed unchanged; the AWS family failed one
  test, `test_the_runtime_rules_themselves`, which asked the kit's
  default image-name answers of the runtime's base with no runtime, and
  the kit 0.2.11 forwards them to the image provider. A configuration's
  load is not affected. On the operator's word ("fix the AWS test") the
  test was changed in the AWS family's repository to ask the defaults
  where the installed kit keeps them, passing at both ends of its kit
  range: the one change of that family's this specification needed,
  beside T050's guard, which the plan named.
- **FR-013**: Every statement this change makes false (the docker
  plugin's README, the design's description of the runtime's duties, the
  contract's and kit's surface documents, the operations guide's plugin
  list) MUST be corrected in the same change.

### Key Entities

- **The runtime**: the daemon as a place; its address, environment,
  session status, version check and local stand-in.
  *Note, 2026-12-09, the plan's decision D6:* it also keeps the label
  rule, which images, containers and volumes share, and answers the
  inventory by joining the three parts' lists.
- **The image provider**: the plugin that answers image work for one
  runtime: source images, listing, inventory, retagging, disposal,
  release, the bake's source and post-processor blocks, its source type
  and the build id taken from Packer's result, image naming rules.
  *Note, 2026-12-09, the plan's decision D6:* of the inventory, the
  images' part; the runtime joins it with the containers and volumes.
- **The instance root**: containers as OpenTofu module calls, and the
  answers about a container: a running one, and a bake's build container
  (its user, settle commands, Ansible's connection, session mechanism).
- **The storage root**: volumes as OpenTofu module calls.
- **A namespace**: the prefix of a qualified `type:` word, one per
  registration.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The docker runtime builder holds zero image-work hooks of
  its own (the forwarding it inherits from the kit is not the docker
  plugin's); every one is answered by the docker images registration,
  whether it was asked of the runtime or of the provider.
- **SC-002**: The installed docker plugin lists exactly four
  registrations, each under its own namespace, and each part's code
  imports nothing of another part but the shared docker naming rules.
  The import rule is checked once, at the merge, by a quickstart command
  whose output is recorded; no permanent test guards it (Principle IX).
- **SC-003**: The docker plugin's golden and the shared golden are
  byte-identical before and after (zero files changed), and the two
  former qualified words are refused in one line each.
- **SC-004**: `just test` and `just test-docker-alone` pass; the core's
  tests cover image work served by an image provider and by a runtime
  without one.
- **SC-005**: The released AWS and Google Cloud families install with
  the system release carrying this change, with zero changes of theirs,
  and their acceptance tests pass.
  *Note, 2026-12-10*: see FR-012's note: one AWS family test changed.

## Assumptions

- The patch-only rule holds: the contract, the SDK and the system each
  move by their third number; nothing removed from a declared surface.
- The image provider is found for its runtime by the runtime's type; a
  configuration writes no new word for it.
- Which existing kind each part registers under (the storage part under
  the `storage` kind, which no plugin uses today, or with the instance
  roots as now) is the plan's to settle; the namespaces and the words in
  FR-002 and FR-005 hold either way.
- The docker naming rules (tag, repository and label rules) are shared by
  the images, instances and storage parts and stay one module the three
  import.
- The instance-side runtime hooks keep their place in the contract; a
  kind of their own, like the removal of the runtime-held image path, is
  for a later specification.
- The AWS and Google Cloud families move their image work to the new kind
  under their own repositories' specifications, when the operator asks;
  this specification only keeps them working.
- No release of the former distributions changes; the docker plugin is
  released with the system, as now.
