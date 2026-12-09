# Contract: the docker plugin's registrations and words

What an operator, an adopting team and the reference configuration rely
on, before and after. One distribution, `cs-image-system-docker-plugin`,
installed by the `docker` extra (FR-001). The defaults behind the
entry points and the layout are the plan's decisions D1 and D2.

## The registrations

| Part | Entry point (group: name) | Namespace | What it registers |
| --- | --- | --- | --- |
| runtime | `cs_image_system.plugins.runtime`: `docker` | `docker-runtime` | the runtime `docker` (its model and builder), the docker CLI's version checker |
| images | `cs_image_system.plugins.runtime`: `docker-images` | `docker-images` | the image provider for the runtime type `docker` |
| instances | `cs_image_system.plugins.instance`: `docker-instances` | `docker-instances` | the instance root `tofu-docker` (its model and builder), the OpenTofu version checker |
| storage | `cs_image_system.plugins.storage`: `docker-storage` | `docker-storage` | the storage root `tf-docker-volume` (its model and builder) |

Before: two entry points, `runtime: docker` (namespace `docker-runtime`)
and `instance: tf-docker-plugin` (namespace `tf-docker`, holding both
roots).

The other entry points of the distribution:

| Group: name | Before | After |
| --- | --- | --- |
| `cs_image_system.modules`: `modules` | `cs_image_system.docker_runtime:tfmodules` (both modules) | removed |
| `cs_image_system.modules`: `docker-instances` | none | `cs_image_system.docker.instances:tfmodules` (`docker_container`) |
| `cs_image_system.modules`: `docker-storage` | none | `cs_image_system.docker.storage:tfmodules` (`docker_volume`) |
| `cs_image_system.bootstrap`: `docker` | `cs_image_system.docker_runtime.bootstrap:docker_section` | `cs_image_system.docker.runtime.bootstrap:docker_section` |

`cs-image-system modules` lists the same two modules, from the same
distribution, with the same content (research R9).

## The words a configuration writes

| Word | Kind | Before | After |
| --- | --- | --- | --- |
| `docker` | runtime | loads | loads |
| `docker-runtime/docker` | runtime | loads | loads |
| `tofu-docker` | instance root | loads | loads |
| `tf-docker-volume` | storage root | loads | loads |
| `docker-instances/tofu-docker` | instance root | unknown | loads |
| `docker-storage/tf-docker-volume` | storage root | unknown | loads |
| `tf-docker/tofu-docker` | instance root | loads | refused at load, one line |
| `tf-docker/tf-docker-volume` | storage root | loads | refused at load, one line |

The refusal is the existing one for a former namespace (research R4),
for example:

```text
 - instance type 'tf-docker/tofu-docker' is refused: no installed plugin has the namespace 'tf-docker'; write 'docker-instances/tofu-docker' or 'tofu-docker'
Validation failed with 1 error(s).
```

Nothing is generated or applied after it. No configuration writes a word
for the image provider.

## The `docker` extra

The umbrella's extras table (`src/cs_image_system/extras.py`) names the
namespaces the extra installs, for the line that says which extra to
install for an unknown word: `docker` names `docker-runtime`,
`docker-images`, `docker-instances` and `docker-storage`, where it named
`docker-runtime` and `tf-docker`.

## What the emission keeps

The docker plugin's golden and the shared golden are byte-identical,
file by file (FR-006, SC-003). The generated trees name no namespace and
call the modules by a relative path; the Packer source and post-processor
blocks come from the images part with the same text.
