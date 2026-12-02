# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""Local modification tests (EXPLORE "Automated Testing for Modifications").

Every modification of an instance image is run against a throwaway LOCAL
target matching the image's OS family -- a container -- twice:

1. the first run must exit 0 (the mod applies cleanly);
2. the second run must change nothing (idempotence): the target's
   filesystem diff after run two equals the diff after run one.

The harness is plugin-shaped and names no runtime. The target is an
abstract ``LocalTarget``; the one installed runtime plugin that offers a
local test target (``local_test_target()`` on its builder class) provides
the factory that makes one, and the image-source catalog's block of that
stand-in runtime, named by the word the registry lists it by
(``stand_in_block``), says which container image stands in for a
family/version (overridable per OS builder through ``local_test_image``).
Each mod builder's ``local_test`` runs its kind of modification on the
target; tests use a fake. Results are recorded in
``meta-state/mod-tests.yaml`` keyed by the mod's content hash, so an
unchanged mod is not re-tested; nothing here touches a cloud.
"""
from __future__ import annotations

import functools
import logging
import shlex
import shutil
import subprocess
import tempfile
from collections.abc import Callable, Mapping
from dataclasses import asdict, field
from pathlib import Path
from typing import TYPE_CHECKING, Any, Protocol

from pydantic.dataclasses import dataclass  # validation at construction

from cs_image_system.base.capabilities import image_chain
from cs_image_system.base.image_sources import (
    Namespaces,
    container_reference,
    registry_namespaces,
    stand_in_runtime_type,
)
from cs_image_system.base.lineage import mod_records
from cs_image_system.base.meta_ledgers import MOD_TESTS
from cs_image_system.base.os_types import os_type_for_family
from cs_image_system.contract.errors import (
    ContainerStartError,  # noqa: F401 - the error is the contract's; this path keeps it
)
from cs_image_system.contract.model_config import CSIS_MODEL_CONFIG

if TYPE_CHECKING:
    from cs_image_system.base.run_context import RunContext

log = logging.getLogger(__name__)

MOD_TESTS_FILE = MOD_TESTS

# The container standing in for an OS is the image-source catalog's
# stand-in block for its family (overridable per OS builder through
# ``local_test_image``); this module keeps no table of its own.

# Ansible modules need a Python the controller's ansible-core supports; bare
# OS containers have none, and some older images ship one too old. The OS
# type that serves the image's family installs the newest python3.x it
# offers (``ansible_python_install_command``, the type's own package
# manager); the interpreter lookup below is generic and points ansible at it.
ANSIBLE_INTERPRETER = "ls /usr/bin/python3.[0-9]* 2>/dev/null | grep -v config | sort -V | tail -1 || echo /usr/bin/python3"

# A sudo shim for containers running as root without sudo installed. It
# skips sudo's own options (ansible's become uses `sudo -H -S -n -u root`)
# and execs the command as the current (root) user.
SUDO_SHIM = r"""command -v sudo >/dev/null 2>&1 || { cat > /usr/local/bin/sudo <<'CSIS_SUDO'
#!/bin/sh
while [ $# -gt 0 ]; do
  case "$1" in
    -u|-g|-p|-C|-r|-t|-U|-h) shift 2 ;;
    --) shift; break ;;
    -*) shift ;;
    *) break ;;
  esac
done
exec "$@"
CSIS_SUDO
chmod 0755 /usr/local/bin/sudo; }"""


class LocalTarget(Protocol):
    """A throwaway machine the harness can drive. A runtime plugin
    implements it and hands the harness a factory through its builder
    class's ``local_test_target()``; the harness itself knows nothing of
    how the target is made."""
    name: str
    #: the ansible connection plugin that reaches this target (``-c <name>``)
    ansible_connection: str

    def exec(self, command: str) -> tuple[int, str]: ...
    def copy_in(self, source: Path, dest: str) -> None: ...
    def diff(self) -> list[str]: ...
    def volatile(self, path_line: str) -> bool:
        """Whether a ``diff()`` line changes on any command and means
        nothing to the idempotence check (the target's own knowledge of
        its tool's diff format)."""
        ...
    def close(self) -> None: ...


#: what a runtime's ``local_test_target()`` returns: ``factory(image,
#: executables) -> LocalTarget | None`` (None: the target's daemon does not
#: answer; the harness records the tests as skipped)
TargetFactory = Callable[..., "LocalTarget | None"]


def stand_in_target_factory(classes: Mapping[str, type], named: str | None = None, *,
                            namespaces: Namespaces | None = None) -> tuple[str, TargetFactory] | None:
    """The runtime type that serves as the local stand-in and its target
    factory, read from the runtime builder classes in ``classes`` (the
    run's: ``ctx.reg.runtime_builder_classes()``): the only one that offers
    a target, or the one ``named`` when several do (none named is a
    ``StandInChoiceError``), ``named`` read by the rule and with the
    registry's ``namespaces`` that ``stand_in_runtime_type`` takes; None
    when none offers one."""
    runtime_type = stand_in_runtime_type(classes, named, namespaces=namespaces)
    if runtime_type is None:
        return None
    factory = classes[runtime_type].local_test_target()
    return (runtime_type, factory) if factory is not None else None


@dataclass(config=CSIS_MODEL_CONFIG)
class ModTestResult:
    image: str
    mod: str
    type: str
    content_hash: str
    target: str
    status: str                       # pass | fail | skipped | unsupported | unstarted (the container, not the mod)
    idempotent: bool | None = None
    first_run_rc: int | None = None
    second_run_rc: int | None = None
    changes_on_rerun: list[str] = field(default_factory=list)
    detail: str = ""
    run: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


# ----------------------------------------------------------- plugin side

def test_image_for(ctx: "RunContext", image: Any) -> str | None:
    """The container image for the instance image's root OS family."""
    _, root = image_chain(ctx, image)
    osb = ctx.os_builders.get(root) if root else None
    if osb is None:
        return None
    override = getattr(osb.model, "local_test_image", None)
    if override:
        return str(override)
    block = ctx.image_sources.stand_in_block(osb.model.get_vendor_family(), osb.get_family_version())
    return container_reference(block) if block is not None else None


def ansible_prep_command(ctx: "RunContext", image: Any) -> str:
    """The line that readies the instance image's stand-in for ansible:
    the OS type's (resolved from the image's root OS family)."""
    _, root = image_chain(ctx, image)
    osb = ctx.os_builders.get(root) if root else None
    family = osb.get_family() if osb is not None else None
    return os_type_for_family(family, ctx.reg).ansible_python_install_command()


def package_sources_lines(ctx: "RunContext", image: Any) -> list[str]:
    """The lines that point the instance image's stand-in at where its
    version's packages are (a retired Debian version: the archive), from
    the image's root OS builder; ``[]`` when its own sources are right."""
    _, root = image_chain(ctx, image)
    osb = ctx.os_builders.get(root) if root else None
    return list(osb.model.package_sources_commands()) if osb is not None else []


def _inline_lines(mod: Any) -> list[str]:
    """ensure-generated guarded lines (bash items) + free-form script lines."""
    out: list[str] = []
    ensure_fn = getattr(mod, "ensure_lines", None)
    if callable(ensure_fn):
        out.extend(str(l) for l in cast_list(ensure_fn()))
    out.extend(str(l) for l in (getattr(mod, "script", None) or []))
    return out


def cast_list(value: Any) -> list[Any]:
    return list(value) if isinstance(value, (list, tuple)) else []


def bash_test_commands(mod: Any, staged: Path) -> list[str]:
    """Commands that apply a bash mod inside the target, from its staged copy."""
    cmds: list[str] = []
    for sf in list(getattr(mod, "scripts", None) or []):
        cmds.append(f"sh {shlex.quote('/tmp/csis-test/' + Path(str(sf)).name)}")
    if _inline_lines(mod):
        cmds.append("sh /tmp/csis-test/inline.sh")
    return cmds


def _stage_mod(ctx: "RunContext", mod: Any) -> Path:
    """Copy a mod's files to a temp dir (the container gets /tmp/csis-test)."""
    d = Path(tempfile.mkdtemp(prefix="csis-mod-test-"))
    for src in list(getattr(mod, "playbooks", None) or []) + list(getattr(mod, "scripts", None) or []):
        p = Path(str(src))
        candidates = [p] if p.is_absolute() else [Path(ctx.working_path) / p, p]
        found = next((c for c in candidates if c.is_file()), None)
        if found is not None:
            shutil.copy2(found, d / found.name)
    lines = _inline_lines(mod)
    if lines:
        (d / "inline.sh").write_text("#!/bin/sh\nset -eu\n" + "\n".join(lines) + "\n")
    return d


def apply_mod(ctx: "RunContext", mod: Any, target: LocalTarget, staged: Path) -> tuple[int, str]:
    """Apply one modification to the target once. Ansible mods run through
    the target's ansible connection plugin; bash mods exec."""
    playbooks = list(getattr(mod, "playbooks", None) or [])
    if playbooks:
        rc_total, out_total = 0, ""
        _, interp = target.exec(ANSIBLE_INTERPRETER)
        interp = (interp.strip().splitlines() or ["/usr/bin/python3"])[-1].strip() or "/usr/bin/python3"
        for pb in playbooks:
            cmd = ["ansible-playbook", "-i", f"{target.name},", "-c", target.ansible_connection,
                   "-e", f"ansible_python_interpreter={interp}", str(staged / Path(str(pb)).name)]
            res = subprocess.run(cmd, capture_output=True, text=True, check=False)
            rc_total = rc_total or res.returncode
            out_total += res.stdout + res.stderr
        return rc_total, out_total
    target.exec("rm -rf /tmp/csis-test && mkdir -p /tmp/csis-test")
    target.copy_in(staged, "/tmp/csis-test-src")
    target.exec("cp -r /tmp/csis-test-src/. /tmp/csis-test/ && rm -rf /tmp/csis-test-src")
    rc_total, out_total = 0, ""
    for c in bash_test_commands(mod, staged):
        rc, out = target.exec(c)
        out_total += out
        if rc != 0:
            return rc, out_total
    return rc_total, out_total


def test_mod(ctx: "RunContext", image: Any, mod: Any, record: dict[str, Any],
             target: LocalTarget) -> ModTestResult:
    result = ModTestResult(image=image.get_name(), mod=mod.get_name(), type=mod.get_type(),
                           content_hash=record["content_hash"], target=target.name, status="fail",
                           run=ctx.run_id)
    staged = _stage_mod(ctx, mod)
    try:
        target.exec(SUDO_SHIM)
        # before any package command: the target fetches from where its
        # version's packages are (a retired Debian version: the archive)
        for line in package_sources_lines(ctx, image):
            rc_s, out_s = target.exec(line)
            if rc_s != 0:
                result.detail = "target preparation failed: " + out_s[-1500:]
                return result
        if getattr(mod, "playbooks", None):
            rc0, out0 = target.exec(ansible_prep_command(ctx, image))
            if rc0 != 0:
                result.status = "fail"
                result.detail = "target preparation for ansible failed: " + out0[-1500:]
                return result
        rc1, out1 = apply_mod(ctx, mod, target, staged)
        result.first_run_rc = rc1
        if rc1 != 0:
            result.detail = out1[-2000:]
            return result
        before = {l for l in target.diff() if not target.volatile(l)}
        rc2, out2 = apply_mod(ctx, mod, target, staged)
        result.second_run_rc = rc2
        after = {l for l in target.diff() if not target.volatile(l)}
        result.changes_on_rerun = sorted(after - before)
        result.idempotent = rc2 == 0 and not result.changes_on_rerun
        if "changed=" in out2:   # ansible recap adds its own verdict
            changed = [seg for seg in out2.split() if seg.startswith("changed=")]
            if any(seg != "changed=0" for seg in changed):
                result.idempotent = False
                result.detail = "ansible reported changes on the second run"
        result.status = "pass" if rc2 == 0 else "fail"
        if rc2 != 0:
            result.detail = out2[-2000:]
        return result
    finally:
        shutil.rmtree(staged, ignore_errors=True)


def run_mod_tests(ctx: "RunContext", images: list[str] | None = None,
                  make_target=None, force: bool = False, stand_in: str | None = None) -> list[ModTestResult]:
    """Test every modification of every (selected) instance image. Results
    keyed by content hash are cached in meta-state; ``force`` re-tests.
    ``stand_in`` names the runtime type that serves as the local stand-in
    when more than one installed runtime can; with several and none named
    a ``StandInChoiceError`` is raised before anything is tested."""
    ctx.image_sources.named_stand_in = stand_in
    ms = ctx.meta_state
    previous = ms.read(MOD_TESTS_FILE).setdefault("results", {})
    results: list[ModTestResult] = []
    offered: tuple[str, TargetFactory] | None = None
    runtime_type = "the local target"
    for image in ctx.images:
        if images and image.get_name() not in images:
            continue
        mods = [m for m in (getattr(image, "modifications", None) or []) if not isinstance(m, dict)]
        if not mods:
            continue
        records = mod_records(ctx, image)
        container_image = test_image_for(ctx, image)
        if container_image is None:
            for mod, rec in zip(mods, records, strict=False):
                results.append(ModTestResult(image=image.get_name(), mod=mod.get_name(), type=mod.get_type(),
                                             content_hash=rec["content_hash"], target="", status="unsupported",
                                             detail="no local test image for the root OS family", run=ctx.run_id))
            continue
        if make_target is None:
            # the one installed runtime that offers a local test target makes
            # it; the tree's executables (cfg/executables.yml) tell its factory
            # which CLI to run
            if offered is None:
                # a named stand-in is read with the registry's namespaces, so
                # one of another namespace is refused
                offered = stand_in_target_factory(ctx.reg.runtime_builder_classes(), stand_in,
                                                  namespaces=registry_namespaces(ctx.reg))
            if offered is None:
                for mod, rec in zip(mods, records, strict=False):
                    results.append(ModTestResult(image=image.get_name(), mod=mod.get_name(), type=mod.get_type(),
                                                 content_hash=rec["content_hash"], target=container_image,
                                                 status="skipped", detail="no installed runtime offers a local test target",
                                                 run=ctx.run_id))
                continue
            runtime_type, factory = offered
            make_target = functools.partial(factory, executables=ctx.executables)
        pending = [(m, r) for m, r in zip(mods, records, strict=False)
                   if force or previous.get(r["content_hash"], {}).get("status") != "pass"]
        for mod, rec in zip(mods, records, strict=False):
            if (mod, rec) not in pending:
                cached = dict(previous[rec["content_hash"]])
                cached["detail"] = "cached: unchanged since last pass"
                results.append(ModTestResult(**{k: v for k, v in cached.items() if k in ModTestResult.__dataclass_fields__}))
        if not pending:
            continue
        # say what is being waited for, and tell a container that could not
        # START from a modification that FAILED
        log.info(f"mod tests: {image.get_name()}: {len(pending)} modification(s) to test on {container_image}")
        try:
            target = make_target(container_image)
        except ContainerStartError as e:
            log.error(f"mod tests: {e}")
            for mod, rec in pending:
                r = ModTestResult(image=image.get_name(), mod=mod.get_name(), type=mod.get_type(),
                                  content_hash=rec["content_hash"], target=container_image, status="unstarted",
                                  detail=str(e), run=ctx.run_id)
                results.append(r)
                previous[rec["content_hash"]] = r.to_dict()
            continue
        if target is None:
            # the factory found no daemon to make the target on: skipped, not failed
            for mod, rec in pending:
                results.append(ModTestResult(image=image.get_name(), mod=mod.get_name(), type=mod.get_type(),
                                             content_hash=rec["content_hash"], target=container_image,
                                             status="skipped", detail=f"{runtime_type}: the daemon is not available",
                                             run=ctx.run_id))
            continue
        try:
            for n, (mod, rec) in enumerate(pending, 1):
                log.info(f"mod tests: {image.get_name()}/{mod.get_name()} ({mod.get_type()}) on {container_image}: "
                         f"{n} of {len(pending)}, twice")
                r = test_mod(ctx, image, mod, rec, target)
                results.append(r)
                previous[rec["content_hash"]] = r.to_dict()
        finally:
            target.close()
    ms.write(MOD_TESTS_FILE, {"results": previous})
    return results
