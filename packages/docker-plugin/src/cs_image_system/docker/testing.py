# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""What stands in for the docker runtime's calls to a daemon in a stubbed
test run.

A test that drives a whole run over a fixture declaring a docker runtime
hands :func:`stub` to the test kit (``cs_image_system.system.testing``).
The fixture's runtime may then name a daemon that exists nowhere: its pull,
its image listing, its retagging (its image provider's) and its session
(the runtime's) are answered here, so no test reaches a daemon and a golden
can pin the docker emission.

A test that asks the runtime about what stands on its daemon (containers,
their power state, identity and boot image, a session on one, the images
of ours and their tags, the volumes, the inventory) seeds an in-process
:class:`Daemon` and installs it with :func:`stub_daemon` once its run is
made. The plugin's own code then runs whole, every docker command line
the runtime would start answered by that daemon: nothing of the runtime or
its image provider is replaced but the process it would have started.

This module is test support shipped with the plugin, so that the plugin's
own tests and any suite that runs it beside other providers use the same
answers. Nothing in a run imports it.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from cs_image_system.contract.launch_vocabulary import LAUNCH_MARKER_PATH
from cs_image_system.contract.lineage_vocabulary import TAG_PREFIX

from .images.provider import DockerImageProvider
from .instances.containers import DockerContainerAnswers
from .names import full_id, is_digest_reference, is_image_id, short_id
from .plugin import DockerContainerBuilder
from .runtime import daemon as builders

#: what a stubbed runtime "pulls": a digest reference no registry holds
DIGEST = "almalinux@sha256:" + "f" * 64
#: the moment every seeded image says it was created, and the launch marker's content
CREATED = "2026-08-26T12:00:00Z"
#: what a stubbed daemon says when asked its version
ENGINE = "29.0.0 (api 1.51)"
#: what the docker CLI says when its daemon does not answer (a line the runtime reads as unreachable)
UNREACHABLE = "Cannot connect to the Docker daemon at unix:///var/run/docker.sock. Is the docker daemon running?"

#: the image provider's hooks, as the plugin ships them (the stub below replaces two of them, and the
#: base image's pull); the runtime's session, which the stub replaces too, is its container answers'
_SHIPPED_IMAGES = {name: DockerImageProvider.__dict__[name] for name in ("query_images", "retag_image")}
_SHIPPED_SESSION = DockerContainerAnswers.__dict__["run_session_command"]


def image_id(word: str) -> str:
    """A full image id (``sha256:`` and 64 hex characters) derived from
    ``word``: the same word, the same id, so a test names its builds by
    what they are."""
    return "sha256:" + hashlib.sha256(word.encode()).hexdigest()


def _passing_session(real: Callable[..., tuple[int, str]]) -> Callable[..., tuple[int, str]]:
    """Answer PASS for every assertion a post-bake test script carries; hand
    any other script to ``real`` (its subprocess is what those tests fake)."""
    def _run(self, name, script, timeout=300):
        idx = re.findall(r'CSIS_TEST (\d+) PASS', script)
        if not idx:
            return real(self, name, script, timeout)
        return 0, "".join(f"CSIS_TEST {i} PASS\n" for i in sorted(set(idx), key=int))
    return _run


def stub(monkeypatch: Any, retags: list[tuple[str, dict[str, str]]] | None = None) -> None:
    """Replace the docker runtime's four calls to a daemon for the length of
    the test that owns ``monkeypatch``: the base image's pull answers
    :data:`DIGEST`, the image listing answers "nothing of ours exists", a
    post-bake test session answers PASS, and a retag is appended to
    ``retags`` (a journal the caller may share with other providers' stubs;
    one is made when none is given) instead of reaching a daemon. The pull,
    the listing and the retag are the image provider's; the session is the
    runtime's."""
    journal = retags if retags is not None else []
    monkeypatch.setattr(DockerImageProvider, "query_provider_image",
                        lambda self, osb: (DIGEST, "library", {}))
    monkeypatch.setattr(DockerImageProvider, "query_images", lambda self, series: [])
    monkeypatch.setattr(DockerContainerBuilder, "run_session_command",
                        _passing_session(DockerContainerBuilder.run_session_command))
    monkeypatch.setattr(DockerImageProvider, "retag_image",
                        lambda self, image_id, tags: journal.append((image_id, dict(tags))) or True)


# ------------------------------------------------------------------ the daemon

#: a container's own answer to a session script: ``(exit code, output)``, or
#: None to let the daemon answer it as it answers every container
SessionAnswer = Callable[[str], "tuple[int, str] | None"]


@dataclass
class Image:
    """One image in the daemon's store: its id, its labels as built (a
    label is fixed when an image is built) and the references that name it."""
    id: str
    labels: dict[str, str] = field(default_factory=dict)
    repo_tags: list[str] = field(default_factory=list)
    repo_digests: list[str] = field(default_factory=list)
    created: str = CREATED

    def inspect(self) -> dict[str, Any]:
        return {"Id": self.id, "RepoTags": list(self.repo_tags), "RepoDigests": list(self.repo_digests),
                "Created": self.created, "Architecture": "amd64", "Os": "linux",
                "Config": {"Labels": dict(self.labels)}, "Size": 0}


@dataclass
class Container:
    """One container: its name, the image id it was created from, its status
    (``docker inspect``'s ``.State.Status``: running, exited, created,
    paused, ...), its labels, hostname and address, the mount points in its
    mount table, and the launch marker's content (None: the launch script
    never completed). ``session``, when given, answers a script first."""
    name: str
    image: str
    status: str = "running"
    labels: dict[str, str] = field(default_factory=dict)
    hostname: str = ""
    address: str = "172.17.0.2"
    id: str = ""
    mounts: list[str] = field(default_factory=list)
    marker: str | None = CREATED
    session: SessionAnswer | None = None

    def __post_init__(self) -> None:
        self.id = self.id or hashlib.sha256(f"container {self.name}".encode()).hexdigest()
        self.hostname = self.hostname or self.name

    def inspect(self) -> dict[str, Any]:
        running = self.status == "running"
        return {"Id": self.id, "Name": f"/{self.name}", "Image": self.image,
                "State": {"Status": self.status, "Running": running},
                "Config": {"Hostname": self.hostname, "Labels": dict(self.labels), "Image": self.image},
                "NetworkSettings": {"IPAddress": "",
                                    "Networks": {"bridge": {"IPAddress": self.address if running else ""}}},
                "Mounts": [{"Type": "volume", "Destination": mp} for mp in self.mounts]}


@dataclass
class Volume:
    """One named volume and its labels."""
    name: str
    labels: dict[str, str] = field(default_factory=dict)
    driver: str = "local"

    def inspect(self) -> dict[str, Any]:
        return {"Name": self.name, "Driver": self.driver, "Labels": dict(self.labels),
                "Mountpoint": f"/var/lib/docker/volumes/{self.name}/_data"}


def _labels_line(labels: Mapping[str, str]) -> str:
    return ",".join(f"{k}={v}" for k, v in sorted(labels.items()))


@dataclass
class Daemon:
    """A daemon that exists only inside a test: its images (by full id),
    containers (by name) and volumes (by name). ``reachable`` False makes
    every command fail as an unreachable daemon does. ``calls`` journals
    every command line it was given (without the binary), ``sessions``
    every ``(container, script)`` a session ran."""
    images: dict[str, Image] = field(default_factory=dict)
    containers: dict[str, Container] = field(default_factory=dict)
    volumes: dict[str, Volume] = field(default_factory=dict)
    reachable: bool = True
    calls: list[list[str]] = field(default_factory=list)
    sessions: list[tuple[str, str]] = field(default_factory=list)

    # ----------------------------------------------------------- seeding
    def add_image(self, build_id: str | None = None, *, series: str | None = None,
                  labels: Mapping[str, str] | None = None, tags: Sequence[str] = ()) -> Image:
        """Put an image in the store: ``build_id`` (default: derived from the
        series), labelled ``csis_series`` when ``series`` is given (what the
        runtime lists as ours), with ``labels`` and the references ``tags``
        (``<repository>:<tag>``)."""
        found = dict(labels or {})
        if series is not None:
            found[f"{TAG_PREFIX}series"] = series
        made = Image(full_id(build_id or image_id(f"image {series or len(self.images)}")), found, list(tags))
        self.images[made.id] = made
        return made

    def launch(self, name: str, image: str, **fields: Any) -> Container:
        """Stand a container ``name`` created from the image id ``image``;
        ``fields`` are :class:`Container`'s (status, labels, hostname,
        address, mounts, marker, session)."""
        made = Container(name, full_id(image) if is_image_id(image) else image, **fields)
        self.containers[name] = made
        return made

    def add_volume(self, name: str, labels: Mapping[str, str] | None = None, **fields: Any) -> Volume:
        made = Volume(name, dict(labels or {}), **fields)
        self.volumes[name] = made
        return made

    def image(self, reference: str) -> Image | None:
        """The image a reference names: its id (whole, bare or short), a
        tag it carries or a digest reference it carries."""
        ref = str(reference).strip()
        for img in self.images.values():
            if ref in (img.id, img.id.split(":", 1)[1]) or ref == short_id(img.id) or ref in img.repo_tags \
                    or ref in img.repo_digests:
                return img
        return None

    # ------------------------------------------------------------ answering
    def answer(self, args: Sequence[str], script: str | None = None) -> subprocess.CompletedProcess[str]:
        """What the docker CLI would print for ``docker <args>`` against this
        daemon (``script`` is a session's standard input)."""
        args = [str(a) for a in args]
        self.calls.append(list(args))
        if not self.reachable:
            return self._done(args, 1, err=UNREACHABLE)
        verb = args[:2] if args and args[0] in ("image", "container", "volume") else args[:1]
        handler = _HANDLERS.get(" ".join(verb))
        if handler is None:
            return self._done(args, 125, err=f"the stubbed daemon does not answer `docker {' '.join(args)}`")
        return handler(self, args, script)

    @staticmethod
    def _done(args: Sequence[str], rc: int = 0, out: str = "", err: str = "") -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(["docker", *args], rc, stdout=out, stderr=err)

    def _flag(self, args: Sequence[str], name: str) -> str | None:
        return args[args.index(name) + 1] if name in args and args.index(name) + 1 < len(args) else None

    def _engine(self, args, script):
        return self._done(args, out=ENGINE + "\n")

    def _image_ls(self, args, script):
        wanted = (self._flag(args, "--filter") or "").removeprefix("label=")
        key, _, value = wanted.partition("=")
        ids = [i.id for i in self.images.values()
               if not key or (key in i.labels and (not value or i.labels[key] == value))]
        return self._done(args, out="".join(f"{i}\n" for i in sorted(ids)))

    def _image_inspect(self, args, script):
        found = self.image(args[-1])
        if found is None:
            return self._done(args, 1, out="[]\n", err=f"Error: No such image: {args[-1]}")
        return self._done(args, out=json.dumps([found.inspect()]))

    def _image_rm(self, args, script):
        found = self.image(args[-1])
        if found is None:
            return self._done(args, 1, err=f"Error response from daemon: No such image: {args[-1]}")
        del self.images[found.id]
        return self._done(args, out=f"Deleted: {found.id}\n")

    def _tag(self, args, script):
        source, target = self.image(args[1]), args[2]
        if source is None:
            return self._done(args, 1, err=f"Error response from daemon: No such image: {args[1]}")
        for img in self.images.values():                 # a tag moves off whatever held it
            if target in img.repo_tags:
                img.repo_tags.remove(target)
        source.repo_tags.append(target)
        return self._done(args)

    def _rmi(self, args, script):
        target = args[-1]
        holder = next((i for i in self.images.values() if target in i.repo_tags), None)
        if holder is None:
            return self._done(args, 1, err=f"Error response from daemon: No such image: {target}")
        holder.repo_tags.remove(target)
        if not holder.repo_tags and not holder.repo_digests:
            del self.images[holder.id]
        return self._done(args, out=f"Untagged: {target}\n")

    def _pull(self, args, script):
        reference = args[-1]
        if self.image(reference) is None:
            repo, last = reference.split("@", 1)[0], reference.split("@", 1)[0].rsplit("/", 1)[-1]
            repo = repo[: len(repo) - len(last)] + last.split(":", 1)[0]
            digest = reference if is_digest_reference(reference) else \
                f"{repo}@sha256:{hashlib.sha256(reference.encode()).hexdigest()}"
            made = Image(image_id(f"pulled {reference}"), {}, [] if "@" in reference else [reference], [digest])
            self.images[made.id] = made
        return self._done(args, out=f"{reference}\n")

    def _ps(self, args, script):
        ancestor = (self._flag(args, "--filter") or "").removeprefix("ancestor=")
        fmt = self._flag(args, "--format") or "{{.Names}}"
        rows = []
        for c in sorted(self.containers.values(), key=lambda c: c.name):
            if ancestor:
                wanted = self.image(ancestor)
                if full_id(c.image) != (wanted.id if wanted else full_id(ancestor)):
                    continue
            rows.append(f"{c.name}\t{_labels_line(c.labels)}" if "Labels" in fmt else c.name)
        return self._done(args, out="".join(f"{r}\n" for r in rows))

    def _container_inspect(self, args, script):
        found = self.containers.get(args[-1])
        if found is None:
            return self._done(args, 1, out="[]\n", err=f"Error: No such container: {args[-1]}")
        return self._done(args, out=json.dumps([found.inspect()]))

    def _volume_ls(self, args, script):
        return self._done(args, out="".join(f"{v.name}\t{_labels_line(v.labels)}\n"
                                            for v in sorted(self.volumes.values(), key=lambda v: v.name)))

    def _volume_inspect(self, args, script):
        found = self.volumes.get(args[-1])
        if found is None:
            return self._done(args, 1, out="[]\n",
                              err=f"Error response from daemon: get {args[-1]}: no such volume")
        return self._done(args, out=json.dumps([found.inspect()]))

    def _exec(self, args, script):
        rest = list(args[1:])
        while rest and rest[0].startswith("-"):
            flag = rest.pop(0)
            if flag in ("-u", "--user", "-w", "--workdir", "-e", "--env") and rest:
                rest.pop(0)
        name = rest[0] if rest else ""
        found = self.containers.get(name)
        if found is None:
            return self._done(args, 1, err=f"Error response from daemon: No such container: {name}")
        if found.status != "running":
            return self._done(args, 1, err=f"Error response from daemon: container {found.id} is not running")
        text = script or ""
        self.sessions.append((name, text))
        own = found.session(text) if found.session is not None else None
        if own is not None:
            return self._done(args, own[0], out=own[1])
        return self._done(args, out=self._session_output(found, text))

    @staticmethod
    def _session_output(found: Container, script: str) -> str:
        """What a session prints for the scripts the system sends: the
        launch marker and each mount point a verification asks about (as the
        container's mount table has them), and PASS for every assertion of a
        post-bake test; nothing for any other script."""
        out: list[str] = []
        if LAUNCH_MARKER_PATH in script:
            out.append(f"csis-marker: {found.marker}" if found.marker is not None else "csis-marker: absent")
        for mp in re.findall(r'grep -q " (\S+) " /proc/mounts', script):
            out.append(f"csis-mount: {mp} {'mounted' if mp in found.mounts else 'NOT mounted'}")
        tests = sorted(set(re.findall(r"CSIS_TEST (\d+) PASS", script)), key=int)
        out += [f"CSIS_TEST {i} PASS" for i in tests]
        return "".join(f"{line}\n" for line in out)


def _power(status: str) -> Callable[[Daemon, list[str], str | None], subprocess.CompletedProcess[str]]:
    """``docker start`` / ``docker stop``: the container's status becomes ``status``."""
    def change(daemon: Daemon, args: list[str], script: str | None) -> subprocess.CompletedProcess[str]:
        found = daemon.containers.get(args[-1])
        if found is None:
            return daemon._done(args, 1, err=f"Error response from daemon: No such container: {args[-1]}")
        found.status = status
        return daemon._done(args, out=f"{found.name}\n")
    return change


_HANDLERS: dict[str, Callable[[Daemon, list[str], str | None], subprocess.CompletedProcess[str]]] = {
    "version": Daemon._engine,
    "image ls": Daemon._image_ls,
    "image inspect": Daemon._image_inspect,
    "image rm": Daemon._image_rm,
    "tag": Daemon._tag,
    "rmi": Daemon._rmi,
    "pull": Daemon._pull,
    "ps": Daemon._ps,
    "container inspect": Daemon._container_inspect,
    "start": _power("running"),
    "stop": _power("exited"),
    "volume ls": Daemon._volume_ls,
    "volume inspect": Daemon._volume_inspect,
    "exec": Daemon._exec,
}


class _Processes:
    """What the daemon's module calls ``subprocess`` while a daemon is
    installed: a docker command line is answered by the daemon its
    environment addresses (``DOCKER_CONTEXT``, else ``DOCKER_HOST``); a
    command line of any other program is refused, so nothing is started."""

    CompletedProcess = subprocess.CompletedProcess
    TimeoutExpired = subprocess.TimeoutExpired

    def __init__(self, default: Daemon, others: Mapping[str, Daemon]) -> None:
        self._default, self._others = default, dict(others)

    def run(self, cmd: Sequence[str], *, input: str | None = None, env: Mapping[str, str] | None = None,
            **_: Any) -> subprocess.CompletedProcess[str]:
        where = dict(env or {})
        daemon = self._others.get(where.get("DOCKER_CONTEXT") or where.get("DOCKER_HOST") or "", self._default)
        return daemon.answer(list(cmd)[1:], input)


def stub_daemon(monkeypatch: Any, daemon: Daemon | None = None, *,
                others: Mapping[str, Daemon] | None = None) -> Daemon:
    """Answer every docker command line the docker runtime starts from an
    in-process daemon, for the length of the test that owns
    ``monkeypatch``; the daemon is returned (a fresh one when none is
    given). ``others`` maps a daemon's address (a runtime's ``context``,
    or its ``host``) to a daemon of its own; every other runtime reaches
    ``daemon``.

    The image listing and retagging (the image provider's) and the session
    (the runtime's) are the plugin's own again (the stub of a stubbed run
    replaces them), so a test sees what the plugin itself makes of the
    daemon's answers. The base image's pull stays :func:`stub`'s, so the
    emission is unchanged. Install it after the run is made: making a
    stubbed run installs :func:`stub`."""
    found = daemon if daemon is not None else Daemon()
    for name, shipped in _SHIPPED_IMAGES.items():
        monkeypatch.setattr(DockerImageProvider, name, shipped)
    monkeypatch.setattr(DockerContainerBuilder, "run_session_command", _SHIPPED_SESSION)
    monkeypatch.setattr(builders, "subprocess", _Processes(found, others or {}))
    return found
