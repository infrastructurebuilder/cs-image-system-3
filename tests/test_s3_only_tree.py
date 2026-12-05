# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""A tree whose state backends are all the AWS state plugin's `s3`:
the fixture's other backends gone and its roots moved to the default
bucket, a dry `run --all` puts every root's state in a bucket, each
backend file carrying the bucket, the key under the declared prefix, the
region, the profile and the lockfile. Over a copy of the frozen fixture.

AWS-only (specification 007): a whole stubbed run over the shared fixture,
which the plugin's own tests cannot drive, so it left
``packages/aws-state-plugin/tests`` for this suite and goes to the AWS
family's repository with the fixture's AWS part."""
from __future__ import annotations

import re
from pathlib import Path

import yaml
from harness import FixtureRun, copy_config

from cs_image_system.contract.names import super_safe_name


#: the s3 backend this tree makes its default (the one the AWS instance root names)
S3_DEFAULT = "s3-east2"


def s3_only(root: Path) -> dict[str, dict]:
    """Every non-s3 backend removed; the roots that named one moved to the
    default s3 backend, which this tree marks itself (the fixture's default
    is a local one). Returns the s3 backends by name."""
    cfg = root / "cfg"
    backends: dict[str, dict] = {}
    removed: set[str] = set()
    for p in sorted(cfg.glob("*.yml")):          # every file that declares backends (state-backends*.yml, state-gcm.yml)
        doc = yaml.safe_load(p.read_text()) or {}
        if "state_backends" not in doc:
            continue
        entries = [e for e in doc.get("state_backends") or [] if e.get("type") == "s3"]
        for e in entries:                            # the fixture's s3 default, marked by name
            if e["name"] == S3_DEFAULT:
                e["is_default"] = True
        removed |= {str(e["name"]) for e in doc.get("state_backends") or [] if e.get("type") != "s3"}
        if entries:
            backends.update({e["name"]: e for e in entries})
            p.write_text(yaml.safe_dump({"state_backends": entries}, sort_keys=False))
        else:
            p.unlink()
    default = next(e["name"] for e in backends.values() if e.get("is_default"))
    names = "|".join(re.escape(name) for name in sorted(removed))
    for p in cfg.glob("*.yml"):
        text = p.read_text()
        rewritten = re.sub(rf"^(\s+state_configuration:) ({names})(?![\w.-])", rf"\1 {default}", text, flags=re.M)
        if rewritten != text:
            p.write_text(rewritten)
    return backends


def test_a_dry_run_over_an_s3_only_tree_puts_every_root_in_a_bucket(tmp_path, monkeypatch):
    from cs_image_system.hashicorp_utils.collector import terraform_collector
    root = copy_config(tmp_path)
    backends = s3_only(root)
    assert len(backends) >= 2, backends
    run = FixtureRun(tmp_path, monkeypatch, config_root=root)
    try:
        assert set(run.ctx.state_backends) == set(backends)
        summary = run.run("all")
        assert summary.ok, summary.error
        backend_files = sorted(run.generated.rglob("*.tfbackend.hcl"))
        # every storage and instance root the fixture declares (its POSIX identity has no root)
        declared = {b["name"] for f, key in (("storage-builders.yml", "storage_builders"),
                                             ("instance-builders.yml", "instance_builders"))
                    for b in yaml.safe_load((root / "cfg" / f).read_text())[key]}
        assert len(declared) >= 6 and {p.parent.parent.name for p in backend_files} == declared, \
            [str(p.relative_to(run.generated)) for p in backend_files]
        buckets = {e["bucket"] for e in backends.values()}
        for backend_file in backend_files:
            text = backend_file.read_text()
            bucket = re.search(r'^bucket = "([^"]+)"', text, flags=re.M)
            assert bucket and bucket.group(1) in buckets, backend_file
            workspace = backend_file.parent.parent.name            # <lifecycle>/<workspace>/<phase>/<file>
            key = re.search(r'^key = "([^"]+)"', text, flags=re.M)
            assert key and key.group(1).endswith(f"/{super_safe_name(workspace)}.tfstate"), (backend_file, key)
            assert 'region = "' in text and 'profile = "noaa"' in text and "use_lockfile = true" in text, backend_file
            assert any('backend "s3" {' in p.read_text() for p in backend_file.parent.glob("*.tf")), backend_file
        tf = "\n".join(p.read_text() for p in run.generated.rglob("*.tf"))
        assert 'backend = "local"' not in tf and 'backend = "inmem"' not in tf
        locations = terraform_collector(run.ctx).state_locations()
        assert locations and all(loc.type == "s3" for loc in locations.values()), locations
        recorded = yaml.safe_load((run.meta_state / "state-locations.yaml").read_text())["workspaces"]
        assert recorded and all(entry["type"] == "s3" and entry["backend"] in backends for entry in recorded.values()), recorded
    finally:
        run.restore_cwd()
