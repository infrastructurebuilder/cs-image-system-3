# Data model: The docker plugin registers storage, images and instances apart, and image work has a kind of its own

No configuration field and no emitted file changes. The entities are the
spec's; this page records what each one is in the code after the change,
what it is bound to, how it is found, and what refuses it. The
interfaces are in [the image provider's contract](contracts/image-provider.md)
and [the docker plugin's registrations](contracts/docker-registrations.md).

## The image provider (new)

- **What it is**: a plugin class that answers image work for one
  runtime type: source images, listing, retagging, disposal, release,
  image naming rules, the Packer source and post-processor blocks, the
  source type, and the build id taken from Packer's result.
- **Classification**: `VCT.IMAGE_PROVIDER` (`"image_provider"`), with no
  model classification: a provider has nothing a configuration declares.
- **Its name**: `csis_name()` is the runtime type it serves (`docker`).
  Registered under its plugin's namespace (`docker-images/docker`).
- **Written against**: the kit's `ImageProviderBase`; held at discovery
  to the contract's `ImageProviderProtocol`.
- **Bound to**: one runtime instance (`runtime`). The kit builds it once
  per runtime, the first time the runtime is asked an image question, and
  keeps it for the run.
- **Found**: by the runtime's type (`type(runtime).csis_name()`) in the
  run's registry, under `IMAGE_PROVIDER`. A configuration writes no word
  for it.
- **Entry-point group**: `cs_image_system.plugins.runtime`, beside the
  runtimes (research R3).
- **Refused**:

  | Case | When | What is said |
  | --- | --- | --- |
  | a class that falls short of `ImageProviderProtocol` | discovery | the plugin skipped, one line naming the class, the protocol and each missing or mis-signed member (the existing conformance check) |
  | a provider for a runtime type that another distribution registers | discovery | the provider's plugin skipped alone, one line naming the runtime type and that distribution; the runtime's plugin stays usable, its answers unchanged (plan D7, added 2026-12-09; Constitution VI) |
  | two providers for one runtime type, of different classes, from the distribution that registers it (or for a type nothing registers) | discovery | both skipped, one line naming both and the runtime type; the plugin registering that runtime skipped too, its cause naming both (plan D7) |
  | a configuration that uses that runtime | load | one line: the runtime type is registered by a plugin that is installed but could not be used, and why (the existing line) |
  | a provider for a runtime type nothing registers | never | it loads and is never asked |

## The runtime (changed)

- **What it is**: the daemon as a place: its address and environment,
  session status, credentials, version check, local stand-in, the
  bootstrap section and the label rule.
- **Its inventory** (plan D6): still a runtime question, answered for
  the whole daemon. The registered runtime class joins three lists, each
  with the configuration that owns each thing: the images part's images,
  the instances part's containers and the storage part's volumes. The
  answer's keys and order are today's.
- **Image questions asked of it**: answered in this order, for every
  image member, instance or class:
  1. the runtime class's own answer, when it defines one (the AWS and
     Google Cloud runtimes, which have not moved);
  2. else its image provider's, when one is registered for its type;
  3. else the kit's default (today's answers: `None`, empty, or a
     refusal naming the runtime class).
- **Instance-side questions**: unchanged in the contract. In the docker
  plugin they are answered by the instances part's container answers,
  which the registered runtime class is composed with (plan D1).

## The instance root and the storage root (moved)

- `tofu-docker` (instance root) and `tf-docker-volume` (storage root):
  the same classes, models, words and emission; each in its own part and
  under its own namespace, `docker-instances` and `docker-storage`.
- Each reaches the daemon through the runtime instance it is bound to,
  as today (`docker_call`, `tool_environment`), never by importing the
  runtime part.

## A namespace

- The prefix of a qualified `type:` word, one per registration record.
  The docker plugin's four: `docker-runtime` (unchanged),
  `docker-images` (new), `docker-instances` and `docker-storage` (the
  former `tf-docker` split in two).
- **Words**: bare words and `docker-runtime/docker` load as before; a
  word qualified by `tf-docker` is refused at load naming the
  registered forms (research R4).

## The parts of the docker plugin

| Part | Package (plan D1 default) | Namespace | Holds | May import of the plugin |
| --- | --- | --- | --- | --- |
| runtime | `cs_image_system.docker.runtime` | `docker-runtime` | the daemon (above) | `names` |
| images | `cs_image_system.docker.images` | `docker-images` | the image provider, the Packer source, the provider-specific image, `data/image-sources.yml`, the images' list for the inventory | `names` |
| instances | `cs_image_system.docker.instances` | `docker-instances` | the instance root and its model, the container answers, the containers' list for the inventory, `tfmodules/docker_container` | `names` |
| storage | `cs_image_system.docker.storage` | `docker-storage` | the volume root and its model, the volumes' list for the inventory, `tfmodules/docker_volume` | `names` |
| names | `cs_image_system.docker.names` | none | tag, repository and label rules; the runtime type word (`DOCKER_RUNTIME`), by which the images part names its provider; `bake_container_name`; the daemon's call, as a protocol the parts type against | nothing |
| the wiring | `cs_image_system.docker.plugin`, `cs_image_system.docker.testing` | none of its own | the four registration records; the registered runtime class `DockerContainerBuilder`, composed of the runtime part's daemon and the instances part's container answers, whose `inventory()` joins the three lists; the test kit | everything |

The rule in the last column is checked once, at the merge (quickstart
step 3; clarification Q2).
