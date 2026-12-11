# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The umbrella's table of words, with every provider installed.

``cs_image_system.extras.WORDS`` maps each ``type:`` word to the extra
that installs the plugin registering it, written out so that it answers
when the plugin is absent. ``tests/test_extras.py`` regenerates it from
the workspace's registry, which holds the docker family and the Packer
image builder (released from its own repository, specification 023, but
installed into the workspace's environment from the index by
``just init``): the AWS family, the Google Cloud family and the Okta
identity plugin are released from their own repositories too and are not
in that environment. Here, where ``just test-cloud-starters`` layers
those three in from the index, the table is regenerated over every
extra and held equal, so a word one of them adds, drops or renames inside
the range the extra admits fails this test, and not an operator whose
line names an extra that no longer carries the word.
"""
from __future__ import annotations

from test_extras import _installed_words

from cs_image_system import extras


def test_the_static_table_is_what_every_family_registers():
    regenerated = _installed_words()
    assert {extra for extra in regenerated.values()} == set(extras.EXTRAS), \
        "an extra's plugins are not installed: this file runs under `just test-cloud-starters`"
    assert regenerated == extras.WORDS, {
        "missing from WORDS": sorted(set(regenerated) - set(extras.WORDS)),
        "stale in WORDS": sorted(set(extras.WORDS) - set(regenerated)),
        "mapped elsewhere": sorted(k for k in regenerated if k in extras.WORDS and extras.WORDS[k] != regenerated[k]),
    }
