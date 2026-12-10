# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The docker runtime's daemon: a daemon that speaks the Docker Engine API
through the ``docker`` CLI, at the runtime's ``host`` or ``context``. Its
reachability is the runtime's "session"; every part of the plugin reaches
it through the one call here (:meth:`DockerDaemon.docker_call`, and
:meth:`DockerDaemon.docker_session` for a session's standard input). The
runtime class a run registers is the plugin's wiring (``plugin.py``): this
daemon, with the container answers mixed in first; its image work is its
image provider's."""
from __future__ import annotations

import os
import subprocess
from collections.abc import Callable, Mapping
from typing import Any

from cs_image_system.base.basic.abstract_version_checker import AbstractVersionChecker
from cs_image_system.base.basic.builder_base_container import ContainerBuilderBase
from cs_image_system.contract.constants import VCT
from cs_image_system.contract.secrets import is_marker, open_marker
from cs_image_system.contract.session import LoadFailureReport, SessionStatus

from ..names import DOCKER_RUNTIME, label_key_problem
from .local_target import make_local_target
from .model import DockerContainerBuilderModel


class DockerUnreachable(RuntimeError):
    """The daemon could not be reached (one line; load failures classify it)."""


#: the environment names the docker CLI reads its daemon and TLS settings from
CREDENTIAL_ENVIRONMENT_PREFIXES: tuple[str, ...] = ("DOCKER_",)
#: what renews a daemon's "session": there is no login, the daemon must answer
DOCKER_RENEW = "start the daemon (OrbStack, Docker Desktop, the engine on the host), or fix the runtime's `host` / `context`"
DOCKER_REMEDY = ("the runtime's daemon must answer `docker version` from this machine: start it (OrbStack, Docker "
                 "Desktop, the engine on the host), or fix the runtime's `host` / `context`; `preflight` says which")
#: how the docker CLI says it cannot reach its daemon, lower-cased: the older wording and the current one
#: (docker 29: "failed to connect to the docker API at unix:///...")
UNREACHABLE = ("cannot connect to the docker daemon", "error during connect", "connection refused",
               "failed to connect to the docker api")


def probe_daemon(binary: str, env: dict[str, str], timeout: int = 20) -> tuple[bool, str]:
    """``docker version`` against ONE daemon: ``(answers, what it said)``
    -- the engine and API versions, or the first line of why not. The one
    cloud-like call the preflight makes on this runtime's behalf: a
    daemon's "session" is its reachability, and nothing else can be read
    for it."""
    full = dict(os.environ)
    full.update(env)
    try:
        res = subprocess.run([binary, "version", "--format", "{{.Server.Version}} (api {{.Server.APIVersion}})"],
                             capture_output=True, text=True, check=False, timeout=timeout, env=full)
    except FileNotFoundError:
        return False, f"{binary} is not an executable on this machine"
    except subprocess.TimeoutExpired:
        return False, f"no answer within {timeout}s"
    if res.returncode == 0 and (res.stdout or "").strip():
        return True, f"answers: engine {(res.stdout or '').strip()}"
    err = ((res.stderr or res.stdout or "").strip().splitlines() or ["no answer"])[0]
    return False, f"does not answer: {err[:160]}"


def daemon_where(settings: Mapping[str, Any]) -> tuple[dict[str, str], str]:
    """The daemon environment and its description from a runtime's
    settings (a raw entry or a model's fields): ``host`` (an ENC marker
    opened, never shown) or ``context``."""
    host = settings.get("host")
    context = settings.get("context")
    env: dict[str, str] = {}
    where = "the environment's daemon"
    if host:
        env["DOCKER_HOST"] = open_marker(str(host)) if is_marker(str(host)) else str(host)
        where = "host (encrypted)" if is_marker(str(host)) else f"host {host}"
    elif context:
        env["DOCKER_CONTEXT"] = str(context)
        where = f"context {context}"
    return env, where


def _executable_field(exe: Any, key: str) -> Any:
    """``binary`` / ``name`` of an executables entry, raw (a mapping) or loaded (a model)."""
    return exe.get(key) if isinstance(exe, Mapping) else getattr(exe, key, None)


class DockerDaemon(ContainerBuilderBase[DockerContainerBuilderModel]):
    """A daemon speaking the Docker Engine API, as the runtime's daemon:
    its reachability, the docker CLI it runs and the environment that
    addresses it, and the call every part of the plugin makes through it."""

    @property
    def model(self) -> DockerContainerBuilderModel:
        return self._model  # type: ignore

    # ------------------------------------------- the session hooks (the CLASS)
    @classmethod
    def session_status(cls, settings: Mapping[str, Any], executables: Mapping[str, Any]) -> SessionStatus | None:
        """The daemon's reachability, in one ``docker version``: the binary
        is the ``executables`` entry the runtime's ``executable`` names
        (default ``docker``), the daemon is ``host`` or ``context``. A
        daemon that answers has been asked, so it is judged (``renews``),
        unlike static keys whose lapse nothing can read."""
        exe = executables.get(str(settings.get("executable") or "docker"))
        binary = str(_executable_field(exe, "binary") or _executable_field(exe, "name") or "docker")
        env, where = daemon_where(settings)
        ok, said = probe_daemon(binary, env)
        return SessionStatus(where, None, said, present=ok, renews=ok, renew=DOCKER_RENEW)

    @classmethod
    def credential_environment_prefixes(cls) -> tuple[str, ...]:
        return CREDENTIAL_ENVIRONMENT_PREFIXES

    @classmethod
    def classify_failure(cls, exc: BaseException) -> LoadFailureReport | None:
        if isinstance(exc, DockerUnreachable):
            lines = [f"the configuration cannot load: {exc}"]
            if DOCKER_REMEDY not in str(exc):                 # the daemon's own line already carries it
                lines.append(f"({DOCKER_REMEDY})")
            return LoadFailureReport("environment", lines, code=2)
        return None

    # ------------------------------------------------------------ the CLI
    def docker_binary(self) -> str:
        """The docker CLI this runtime runs: the ``binary`` of the
        ``cfg/executables.yml`` entry its ``executable`` names (default
        ``docker``), the one ``validate`` version-checks."""
        name = self.model.get_executable() or "docker"
        exe = (self._get_context().executables or {}).get(name)
        if exe is None:
            raise ValueError(f"docker runtime {self.get_name()}: executable {name!r} is not declared in "
                             f"cfg/executables.yml; declare it (name: {name}, binary: <path to docker>)")
        return str(exe.binary or exe.name)

    def tool_environment(self) -> dict[str, str]:
        """``DOCKER_HOST`` / ``DOCKER_CONTEXT`` (and TLS) for every tool a
        bake on this runtime runs: packer's docker plugin and ansible's
        docker connection both read them."""
        return self.model.daemon_environment()

    def docker_call(self, *args: str, timeout: int = 600, check: bool = True) -> subprocess.CompletedProcess[str]:
        """One call of this runtime's docker CLI against this runtime's
        daemon (its binary, its environment): what every part of the plugin
        asks through, in place of a private member."""
        return self._docker(*args, timeout=timeout, check=check)

    def _docker(self, *args: str, timeout: int = 600, check: bool = True) -> subprocess.CompletedProcess[str]:
        cmd = [self.docker_binary(), *args]
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=timeout,
                                 env=self.model.process_environment())
        except FileNotFoundError as e:
            raise DockerUnreachable(f"docker runtime {self.get_name()}: {cmd[0]} is not an executable ({e})") from e
        err = (res.stderr or "").strip()
        if res.returncode != 0 and any(words in err.lower() for words in UNREACHABLE):
            # the remedy travels with the line, so a run's failure carries it as a load's does
            raise DockerUnreachable(f"docker runtime {self.get_name()}: the daemon at {self.model.where()} cannot be "
                                    f"reached ({err.splitlines()[0][:200]}) ({DOCKER_REMEDY})")
        if check and res.returncode != 0:
            raise RuntimeError(f"docker runtime {self.get_name()}: `docker {' '.join(args[:3])}` failed: {err[-400:]}")
        return res

    def docker_session(self, *args: str, script: str, timeout: int = 300) -> tuple[int, str]:
        """One call of this runtime's docker CLI with ``script`` on its
        standard input, as a session on a container runs (``docker exec``):
        ``(exit code, what it printed and what it said)``. No exit is
        refused here; the session's caller reads it."""
        cmd = [self.docker_binary(), *args]
        try:
            res = subprocess.run(cmd, input=script, capture_output=True, text=True, check=False, timeout=timeout,
                                 env=self.model.process_environment())
        except FileNotFoundError as e:
            raise DockerUnreachable(f"docker runtime {self.get_name()}: {cmd[0]} is not an executable ({e})") from e
        return res.returncode, (res.stdout or "") + (res.stderr or "")

    @classmethod
    def local_test_target(cls) -> Callable[..., Any] | None:
        """The local target the modification tests run on: a throwaway
        container on the host's daemon (``local_target.make_local_target``)."""
        return make_local_target

    def label_key_problem(self, key: str) -> str | None:
        return label_key_problem(key)


class DockerCLIVersionChecker(AbstractVersionChecker):
    """``docker --version``: ``Docker version 29.8.2, build 7fc2dff``."""

    @classmethod
    def csis_name(cls) -> str:
        return DOCKER_RUNTIME

    @classmethod
    def csis_classifier(cls) -> VCT:
        return VCT.VERSION_CHECKER

    def get_regex(self) -> str:
        return r"[Dd]ocker version ([\d\.]+)"
