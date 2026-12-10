# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""What the docker runtime answers about the containers on its daemon: the
container an instance is, its labels, boot image, identity and power state,
starting and stopping it, a session on it by exec and its verification;
and a bake's build container, reached by exec as root.

The answers are the runtime's (a run asks the runtime), so they are a mixin
the runtime class takes first; they reach the daemon only through the
runtime they are mixed into (:class:`~..names.DockerDaemonCall`).
"""
from __future__ import annotations

import json
import logging
from typing import Any, cast

from cs_image_system.contract import power_state
from cs_image_system.contract.launch_vocabulary import LAUNCH_MARKER_PATH
from cs_image_system.contract.runtime import LAUNCH_DELIVERY_SESSION

from ..names import DockerDaemonCall, bake_container_name, full_id, is_image_id, owners_listed

log = logging.getLogger(__name__)


class DockerContainerAnswers:
    """The container questions a run asks a docker runtime, answered against
    the daemon of the runtime this is mixed into."""

    #: ``docker inspect .State.Status`` in the system's own words. A container
    #: that exited or was only created EXISTS and can be started: STOPPED, the
    #: operator's choice. Paused keeps its memory: SUSPENDED. Nothing here is
    #: a cloud's spelling, and absent is "no such container".
    _DOCKER_POWER = {
        "running": power_state.RUNNING,
        "created": power_state.STOPPED,
        "exited": power_state.STOPPED,
        "paused": power_state.SUSPENDED,
        "restarting": power_state.STARTING,
        "removing": power_state.STOPPING,
        "dead": power_state.UNKNOWN,
    }

    def _daemon(self) -> DockerDaemonCall:
        """The runtime these answers are mixed into, as the daemon's call."""
        return cast(DockerDaemonCall, self)

    def _container(self, instance_name: str) -> dict[str, Any] | None:
        """``docker inspect`` of the container bearing the instance's name
        (a container's name is unique on a daemon), None when none stands;
        a container of our name that another configuration labelled as its
        own is not ours and reads as absent."""
        daemon = self._daemon()
        res = daemon.docker_call("container", "inspect", instance_name, check=False)
        if res.returncode != 0:
            err = (res.stderr or "").lower()
            if "no such" in err or "not found" in err:
                return None
            raise RuntimeError(f"docker runtime {daemon.get_name()}: `docker container inspect {instance_name}` "
                               f"failed: {(res.stderr or '').strip()[-300:]}")
        data = json.loads(res.stdout or "[]")
        if not data:
            return None
        info = dict(data[0])
        labels = dict((info.get("Config") or {}).get("Labels") or {})
        if daemon._get_context().services.lineage.belongs_to_another_configuration(labels):
            return None
        return info

    def launch_delivery(self) -> str:
        """A container has no first boot: the instance root uploads the
        launch script at creation and the system runs it by exec after the
        apply."""
        return LAUNCH_DELIVERY_SESSION

    def instance_tags(self, instance_name: str) -> dict[str, str] | None:
        info = self._container(instance_name)
        if info is None:
            return None
        return {str(k): str(v) for k, v in dict((info.get("Config") or {}).get("Labels") or {}).items()}

    def retag_instance(self, instance_name: str, tags: dict[str, str]) -> bool:
        """A container's labels are fixed when it is created: relabel reports
        what a re-create would set and re-creates nothing (an upgrade or a
        decommission and redeclaration makes a container that carries them)."""
        raise NotImplementedError(
            f"docker runtime {self._daemon().get_name()}: a container's labels are fixed when it is created; "
            f"{instance_name} would carry {', '.join(f'{k}={v}' for k, v in sorted(tags.items()))} "
            "after a re-create (an upgrade, or a decommission and redeclaration), which relabel does not do")

    def can_query_instance_boot_image(self) -> bool:
        return True

    def query_instance_boot_image(self, instance_name: str) -> str | None:
        """The image id the container was created from (``.Image``): the
        build id itself on this runtime. None when it cannot be read."""
        try:
            info = self._container(instance_name)
        except Exception as e:  # noqa: BLE001 - read-only probe
            log.debug(f"docker runtime {self._daemon().get_name()}: boot image of {instance_name!r} unavailable: {e}")
            return None
        if info is None:
            return None
        image = str(info.get("Image") or "")
        return full_id(image) if is_image_id(image) else (image or None)

    def can_query_instance_identity(self) -> bool:
        return True

    def query_instance_identity(self, instance_name: str) -> dict[str, str] | None:
        """The container id (a re-create is a new id, so a new generation, as
        the ledger expects), the hostname the container was given, and its
        address on its network ("" when it has none, e.g. stopped)."""
        try:
            info = self._container(instance_name)
        except Exception as e:  # noqa: BLE001 - read-only probe
            log.debug(f"docker runtime {self._daemon().get_name()}: identity of {instance_name!r} unavailable: {e}")
            return None
        if info is None:
            return None
        host = str((info.get("Config") or {}).get("Hostname") or "")
        net = info.get("NetworkSettings") or {}
        address = str(net.get("IPAddress") or next(
            (str(n.get("IPAddress")) for n in (net.get("Networks") or {}).values()
             if isinstance(n, dict) and n.get("IPAddress")), ""))
        return {"instance_id": str(info.get("Id") or ""), "provider_hostname": host, "address": address}

    def can_query_instance_power_state(self) -> bool:
        return True

    def query_instance_power_state(self, instance_name: str) -> str | None:
        name = self._daemon().get_name()
        try:
            info = self._container(instance_name)
        except Exception as e:  # noqa: BLE001 - read-only probe: unavailable, never fatal
            log.debug(f"docker runtime {name}: power state of {instance_name!r} unavailable: {e}")
            return None
        if info is None:
            return power_state.ABSENT
        raw = str((info.get("State") or {}).get("Status") or "")
        mapped = self._DOCKER_POWER.get(raw)
        if mapped is None:
            log.warning(f"docker runtime {name}: container {instance_name!r} reports unrecognised "
                        f"status {raw!r}; treating it as unknown")
            return power_state.UNKNOWN
        return mapped

    def can_set_instance_power_state(self) -> bool:
        return True

    def start_instance(self, instance_name: str, timeout: int = 300) -> bool:
        self._daemon().docker_call("start", instance_name, timeout=timeout)
        return self.query_instance_power_state(instance_name) == power_state.RUNNING

    def stop_instance(self, instance_name: str, timeout: int = 300) -> bool:
        self._daemon().docker_call("stop", instance_name, timeout=timeout)
        return power_state.is_off(self.query_instance_power_state(instance_name))

    def run_session_command(self, instance_name: str, script: str, timeout: int = 300) -> tuple[int, str]:
        """``docker exec`` as root, the script on stdin (``bash -s``): the
        session mechanism of a container."""
        return self._daemon().docker_session("exec", "-i", "-u", "root", instance_name, "bash", "-s",
                                             script=script, timeout=timeout)

    def ssh_proxy_command(self, instance_name: str) -> list[str] | None:
        return None      # login is by exec, not ssh

    def verify_instance(self, instance_name: str, expected_build: str | None = None,
                        expect_mounts: int = 0, timeout: int = 600,
                        mount_points: list[str] | None = None) -> dict[str, Any]:
        """By exec: the launch marker (the script's last act, so its presence
        means every launch parameter applied), each declared mount point
        in the container's own mount table, and the image the container was
        created from against the expected build."""
        checks: list[dict[str, Any]] = []
        evidence: list[str] = []
        probe = (f"if [ -f {LAUNCH_MARKER_PATH} ]; then echo \"csis-marker: $(cat {LAUNCH_MARKER_PATH})\"; "
                 f"else echo 'csis-marker: absent'; fi\n")
        for mp in mount_points or []:
            probe += (f"if grep -q \" {mp} \" /proc/mounts; then echo 'csis-mount: {mp} mounted'; "
                      f"else echo 'csis-mount: {mp} NOT mounted'; fi\n")
        rc, out = self.run_session_command(instance_name, probe, timeout=min(timeout, 300))
        evidence = [ln for ln in out.splitlines() if ln.startswith("csis-")][-20:]
        marker = next((ln for ln in evidence if ln.startswith("csis-marker:")), "")
        applied = rc == 0 and bool(marker) and "absent" not in marker
        checks.append({"name": "launch script", "ok": applied,
                       "detail": (f"applied ({marker.split(':', 1)[1].strip()})" if applied
                                  else f"no completion marker at {LAUNCH_MARKER_PATH}" if rc == 0
                                  else f"the session failed (exit {rc})")})
        booted = self.query_instance_boot_image(instance_name)
        if expected_build:
            checks.append({"name": "booted image", "ok": booted == expected_build,
                           "detail": f"booted {booted}, expected {expected_build}"})
        else:
            checks.append({"name": "booted image", "ok": booted is not None, "detail": f"booted {booted}"})
        if mount_points:
            seen = [mp for mp in mount_points if f"csis-mount: {mp} mounted" in out]
            missing = [mp for mp in mount_points if mp not in seen]
            checks.append({"name": "data disks mounted", "ok": not missing,
                           "detail": f"mounted: {', '.join(seen) or 'none'}; missing: {', '.join(missing) or 'none'} "
                                     "(each declared mount point in the container's mount table)"})
        elif expect_mounts:
            checks.append({"name": "data disks mounted", "ok": False,
                           "detail": f"{expect_mounts} declared and none named; a container's mounts are checked by name"})
        return {"ok": all(c["ok"] for c in checks), "checks": checks, "evidence": evidence}

    # --------------------------------------------------------- the bake
    def session_mechanism(self) -> str | None:
        return "exec"

    def default_bake_user(self, family: str) -> str | None:
        return "root"

    def bake_ssh_username(self, image=None) -> str | None:
        if image is None:
            return self.default_bake_user("")
        daemon = self._daemon()
        return daemon._get_context().services.images.resolve_bake_user(image, daemon.get_name())

    def bake_settle_commands(self, os_family: str | None = None) -> list[str]:
        """A container has no first boot and no fleet management to wait
        for, but a vendor image may lack what every later step uses: sudo
        (the steps are written for a cloud image's unprivileged user) and,
        on Debian, python3 for ansible."""
        return [
            "# a container settles at once; it may lack sudo and python3, which the steps that follow use",
            "if ! command -v sudo >/dev/null 2>&1 || ! command -v python3 >/dev/null 2>&1; then "
            "if command -v apt-get >/dev/null 2>&1; then apt-get update -qq && "
            "DEBIAN_FRONTEND=noninteractive apt-get install -y -qq sudo python3 procps >/dev/null; "
            "elif command -v dnf >/dev/null 2>&1; then dnf -y -q install sudo python3 procps-ng >/dev/null; "
            "elif command -v microdnf >/dev/null 2>&1; then microdnf -y install sudo python3 procps-ng >/dev/null; fi; fi",
        ]

    def bake_ansible_vars(self, image: Any) -> dict[str, str]:
        """Ansible reaches the build container through the daemon, by name
        (packer's ansible provisioner documents this for its docker
        builder); the connection reads the same ``DOCKER_HOST``."""
        return {"ansible_connection": "docker",
                "ansible_host": bake_container_name(str(image.get_name()), self._daemon().get_name())}


def containers_of(daemon: DockerDaemonCall) -> dict[str, str]:
    """The containers' part of the runtime's inventory: every container on
    the daemon, by name, with the configuration whose ``csis_config`` label
    it carries ("" for none)."""
    res = daemon.docker_call("ps", "-a", "--format", "{{.Names}}\t{{.Labels}}")
    return owners_listed(res.stdout or "")
