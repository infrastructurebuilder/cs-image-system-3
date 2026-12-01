# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""Suite-wide isolation.

The preflight reads the operator's credential caches
(`~/.aws/sso/cache`, the gcloud ADC file). A test must never read the
developer's real caches -- an expired real session would fail the headless
CLI tests on one machine and pass on another -- so every test sees an
empty AWS dir and no ADC unless it fakes its own (a test's monkeypatch
wins over this fixture).

The same holds for the developer's git settings: a scratch repository's
commits and tags are never signed, whatever the developer's global
`commit.gpgsign` says. Signing asks the developer's agent once per commit,
and under the parallel run many at once, where it fails a commit now and
then; a test's scratch history proves nothing about signing.
"""
from __future__ import annotations

import os

import pytest

_UNSIGNED = {"commit.gpgsign": "false", "tag.gpgsign": "false"}
_base = int(os.environ.get("GIT_CONFIG_COUNT", "0"))
for _i, (_key, _value) in enumerate(_UNSIGNED.items(), start=_base):
    os.environ[f"GIT_CONFIG_KEY_{_i}"] = _key
    os.environ[f"GIT_CONFIG_VALUE_{_i}"] = _value
os.environ["GIT_CONFIG_COUNT"] = str(_base + len(_UNSIGNED))
from starter_support import rendered_starters  # noqa: F401 - the session fixture every starter-reading test may take


def pytest_sessionstart(session) -> None:
    """The installed plugins are held to the contract ONCE, as
    shipped, when the loader discovers them -- before any test replaces a
    hook with a stub of its own (a stub's parameter names are the test's,
    not the plugin's, and are no verdict on the plugin)."""
    from cs_image_system.engine.loader import discover_plugins
    discover_plugins()


@pytest.fixture(autouse=True)
def _isolated_credential_caches(tmp_path_factory, monkeypatch):
    d = tmp_path_factory.mktemp("aws-empty")
    (d / "config").write_text("")
    monkeypatch.setenv("CSIS_AWS_DIR", str(d))
    monkeypatch.setenv("GOOGLE_APPLICATION_CREDENTIALS", str(d / "no-adc.json"))
    yield
