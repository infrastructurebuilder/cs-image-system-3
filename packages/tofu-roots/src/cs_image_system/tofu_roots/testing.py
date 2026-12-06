# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""Test support shipped with the library: what stands in for the storage
roots' read of live state in a stubbed test run, and the roots of the test
kit's cloud double.

A test that drives a whole run over a fixture declaring a storage root
hands :func:`stub` to the test kit (``cs_image_system.system.testing``).
The read-only state query would reach a provider; here it answers "nothing
of ours exists". A test of the query itself replaces the hook again after
its run is constructed.

The cloud double's roots (:mod:`~cs_image_system.tofu_roots.double_roots`:
an instance root, a disk, a bucket and a share on this library's neutral bases, with
the in-memory account of their storages) are reached from here:
:func:`cloud_roots` readies them for one test and answers what the kit's
cloud double registers; :func:`roots_account` is the storages' account a
test seeds and reads.

Nothing in a run imports this module.
"""
from __future__ import annotations

from typing import Any

from .double_roots import (
    BUCKET,
    CLI,
    DISK,
    NAMESPACE,
    ROOTS,
    SHARE,
    CloudDoubleRootsMetadata,
    RootsAccount,
    cloud_roots,
    roots_account,
)
from .tofu_storage_builder import TofuStorageBuilderBase

__all__ = ["BUCKET", "CLI", "DISK", "NAMESPACE", "ROOTS", "SHARE", "CloudDoubleRootsMetadata", "RootsAccount",
           "cloud_roots", "roots_account", "stub"]


def stub(monkeypatch: Any) -> None:
    """Replace every storage root's ``query_state`` for the length of the
    test that owns ``monkeypatch``: each storage of the builder is reported
    absent, under the builder's own capability type."""
    monkeypatch.setattr(TofuStorageBuilderBase, "query_state",
                        lambda self: {s.get_name(): {"present": False, "type": self.capability_type()}
                                      for s in self.model._storages})
