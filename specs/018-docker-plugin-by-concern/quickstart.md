# Quickstart: proving specification 018

Walked on `feature/018-docker-plugin-by-concern` once the implementation
is done, from the repository's root, before the merge. Steps 1 to 6 need
no cloud, no daemon and no credentials; step 5 needs the network for the
index. Step 7 follows the release, on the operator's word. Record each
result in `tasks.md`'s records.

What each step proves is in
[the image provider's contract](contracts/image-provider.md),
[the docker plugin's registrations](contracts/docker-registrations.md)
and [the data model](data-model.md); this page holds only the commands
and what they must show.

## 1. Four registrations, each its own concern (FR-001, FR-002, US1 scenario 1, SC-002)

```sh
uv run --no-sync python - <<'EOF'
from cs_image_system.engine import loader
usable, unusable = loader.discover()
for p in usable:
    if p.distribution == "cs-image-system-docker-plugin":
        for (kind, ns, name) in sorted(loader._registrations(p.name, p.derived_namespace, loader._metadata_of(p.initializer))):
            print(f"{p.plugin_type}:{p.name}  {ns}  {kind}  {name}")
print("unusable:", [u.named() for u in unusable])
EOF
```

Expected:

- Lines under exactly four namespaces: `docker-runtime` (the runtime
  `docker`, its model, the docker version checker), `docker-images` (one
  line: `image_provider docker`), `docker-instances` (`tofu-docker`, its
  model, the OpenTofu version checker) and `docker-storage`
  (`tf-docker-volume` and its model).
- `unusable: []`.

## 2. The runtime holds no image work of its own (FR-003, US1 scenario 2, SC-001)

```sh
uv run --no-sync python - <<'EOF'
from cs_image_system.contract.image_provider import ImageProviderProtocol
from cs_image_system.docker.plugin import DockerContainerBuilder
members = [m for m in vars(ImageProviderProtocol) if not m.startswith("_") and m != "runtime"]
own = [f"{m}: {k.__module__}.{k.__qualname__}" for m in members + ["image_source_package"]
       for k in DockerContainerBuilder.__mro__ if m in vars(k)
       and not k.__module__.startswith(("cs_image_system.base.", "cs_image_system.contract."))]
print(len(members), "image members;", "the runtime's own:", own or "none")
EOF
```

Expected: `19 image members; the runtime's own: none`. Every image
question asked of the docker runtime reaches the kit's forwarding and is
answered by the docker images part; `just test` (step 6) proves the
answers, asked of the runtime and of the provider. The same reading of
today's class on `develop` (2026-12-09, with the 19 names listed by
hand) finds 17 of its own: 16 members and `image_source_package`.

## 3. The parts import nothing of each other but the names (SC-002, clarification Q2)

The one-time check, recorded here and nowhere else (no permanent test).

```sh
uv run --no-sync python - <<'EOF'
import sys; sys.path.insert(0, "tests")
from pathlib import Path
import import_closure
g = import_closure.build_graph(Path("."))
PARTS = ("runtime", "images", "instances", "storage")
def part(m):
    bits = m.split(".")
    return bits[2] if bits[:2] == ["cs_image_system", "docker"] and len(bits) > 2 else None
bad = sorted(f"{m} -> {w}" for m in g.modules if part(m) in PARTS
             for w in g.edges(m, lazy=True) if part(w) not in (None, part(m), "names"))
print("\n".join(bad) or "the parts import nothing of each other but names")
EOF
```

Expected: `the parts import nothing of each other but names`. (With plan
D1's alternative, four top-level packages, the check reads the families
instead, and `tests/test_import_closure.py` holds it from then on.)

## 4. The emission, byte for byte (FR-004, FR-006, US1 scenario 3, US2 scenario 1, SC-003)

```sh
just test-one tests/test_golden.py packages/docker-plugin/tests/pipeline/test_golden.py -q
git diff --stat develop -- tests/fixtures/golden packages/docker-plugin/tests/golden | tail -1
```

Expected: the tests pass; no golden file in the diff (an empty line).
The Packer `docker` source and its `docker-tag` post-processor are in
the goldens, so their text is held byte for byte.

## 5. The words: the former ones refused, the rest load (FR-005, US2 scenarios 2 and 3, SC-003)

Each case edits a scratch copy of the shared fixture, which validates
without a daemon (about 5 seconds a run).

```sh
export CSIS_CONFIG_IDENTITY="${PWD}/tests/fixtures/config/.age-identity"
for pair in "instance-builders.yml:tofu-docker" "storage-builders.yml:tf-docker-volume"; do
  f=${pair%%:*}; w=${pair##*:}; t=$(mktemp -d); cp -R tests/fixtures/config/. "${t}/"
  sed -i.bak "s#type: ${w}\$#type: tf-docker/${w}#" "${t}/cfg/${f}"
  out=$(uv run --no-sync cs-image-system --root-dir "${t}" validate 2>&1); code=$?
  echo "${out}" | grep -E '^ - |^Validation failed'; echo "exit ${code}"
done
t=$(mktemp -d); cp -R tests/fixtures/config/. "${t}/"
sed -i.bak -E 's#type: docker$#type: docker-runtime/docker#' "${t}/cfg/runtime-builders.yml"
uv run --no-sync cs-image-system --root-dir "${t}" validate >/dev/null 2>&1; echo "qualified runtime: exit $?"
```

Expected:

- For each former word, one line naming it and the registered forms
  (the line starts with a space), then `Validation failed with 1
  error(s).`, then `exit 1`:
  - `- instance type 'tf-docker/tofu-docker' is refused: no installed
    plugin has the namespace 'tf-docker'; write
    'docker-instances/tofu-docker' or 'tofu-docker'`;
  - `- storage type 'tf-docker/tf-docker-volume' is refused: ...;
    write 'docker-storage/tf-docker-volume' or 'tf-docker-volume'`.
- `qualified runtime: exit 0`: `docker-runtime/docker` loads as before.
  (The bare words are the fixture's own, held by step 4.)

The same commands on `develop` (2026-12-09) give `Validation successful.`
for the former words, and, with an unheld prefix in their place, the
line shape above.

## 6. The acceptance tests (FR-008, FR-009, FR-011, US3 scenarios 1 to 3, SC-004)

```sh
just test
just test-docker-alone
```

Expected:

- `just test` passes: lint clean, 0 type errors, every test passing. Among
  them: a runtime with a provider answers through it, asked of the
  runtime or of the provider (the test double); a runtime without one
  answers as before (the cloud double); a runtime's own answer comes
  first; two providers for one runtime type are refused, and a
  configuration using it is refused at load in one line naming both.
- `just test-docker-alone`: the three isolated runs pass, the low end
  installing this repository's build of the kit and contract that carry
  the kind (research R12).

## 7. After the release, on the operator's word (FR-012, SC-005)

- The release (plan D9), and the reference's take of it with
  `config-drift` exit 0: the release walk in
  [OPERATIONS.md](../../docs/OPERATIONS.md#releasing-until-10). The take
  refreshes nothing of the docker modules beyond their release stamp
  (research R9).
- The families, each in a throwaway clone so that nothing of theirs
  changes. Each clone upgrades every `cs-image-system-*` package its lock
  holds, so the kit 0.2.11 and the contract 0.5.8 arrive with the system
  release that pins them:

  ```sh
  t=$(mktemp -d)
  for r in cs-image-system-aws cs-image-system-google-cloud; do
    git clone -q "../${r}" "${t}/${r}" && (cd "${t}/${r}" && unset VIRTUAL_ENV \
      && uv lock -q $(sed -n -E 's/^name = "(cs-image-system-[^"]*)"$/--upgrade-package \1/p' uv.lock) \
      && just init >/dev/null && just test >"${t}/${r}.log" 2>&1; echo "${r}: exit $?"; \
      uv pip list 2>/dev/null | grep -E '^cs-image-system(-base|-contract)? ')
  done
  ```

  Expected: each `exit 0`, with `cs-image-system-base 0.2.11`,
  `cs-image-system-contract 0.5.8` and the system release listed. The
  clones are thrown away; the families' own repositories are untouched.
