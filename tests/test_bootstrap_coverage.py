# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""What the bootstrap root makes, reads, adopts or leaves by hand, and says so.

The bootstrap's facts know which backends a root is bound to; the
generated README tabulates what the root covers (MADE, READ, ADOPTED, BY
HAND) for every section; a section audits what it never makes.

Specification 007: the core rules are shown without AWS. Which backends a
root is bound to is read over the shared fixture's two `local` backends
(`local-dev`, the default, and `local-2`, bound by `docker-fixture-2`); the
README's coverage table, in the audit's words, over the docker starter
(the docker and GitHub sections); a section's audit of what it never
makes, over the docker section. The AWS section's cases (the S3 state
buckets, their probes and their table rows, the write role's read
document, the `bootstrap_aws` module in the release) are in the AWS
family's repository.

history: bundle XII items 5 and 33, XX items 1 to 3.
"""
from __future__ import annotations

import re
from pathlib import Path

from harness import LOCAL_2, copy_config

from cs_image_system.engine import bootstrap as bs
from cs_image_system.engine.bootstrap.questions import COVERAGE_STATUSES
from tests.test_bootstrap import GITHUB_ANSWERS, _starter_copy

REPO = Path(__file__).resolve().parents[1]


def test_the_facts_know_which_backends_a_root_is_bound_to(tmp_path: Path):
    """Over the shared fixture: `local-dev` is the default `local` backend,
    `local-2` the other one, bound by the second docker runtime's
    `state_configuration`; the facts read both from the raw `cfg/`."""
    from cs_image_system.engine.bootstrap.facts import bound_backend_names, other_state_backends
    facts = bs.gather(copy_config(tmp_path), git=False, gh=False)
    assert [b["name"] for b in other_state_backends(facts, "local")] == [LOCAL_2]
    assert bound_backend_names(facts) >= {"local-dev", LOCAL_2}


# ------------------------------------------------------------- the audit table
def test_every_sections_coverage_is_a_table_in_the_readme_of_a_docker_tree(tmp_path: Path):
    """The core's table over the docker starter: one row per thing each
    section covers (here the GitHub and docker sections), each with a
    status in the audit's words and a reason; what the docker section never
    makes (its daemon, its network) is BY HAND, what it only checks (the
    docker CLI on the runner) is READ."""
    root = _starter_copy(tmp_path, "standard-docker")
    answers = {**GITHUB_ANSWERS, "docker": {"wanted": True, "runtime": "docker-main", "ci_reaches": True}}
    answers["github"] = {**GITHUB_ANSWERS["github"], "perform_runtime": "docker-main", "guard_runtime": ""}
    bs.write_answers(root / bs.ANSWERS_FILE, answers)
    assert bs.regenerate(root)
    readme = (bs.output_dir(root) / "README.md").read_text()
    assert "## What this root covers" in readme
    table = readme[readme.index("## What this root covers"):readme.index("## Apply")]
    rows = re.findall(r"^\| (\w+) \| (.+?) \| (MADE|READ|ADOPTED|BY HAND) \| (.+?) \|$", table, flags=re.M)
    assert {r[0] for r in rows} == {"docker", "github"}
    assert all(r[2] in COVERAGE_STATUSES and r[3].strip() for r in rows), rows      # every row has a status and a reason
    by_hand = [r[1] for r in rows if r[0] == "docker" and r[2] == "BY HAND"]
    assert any("daemon" in r for r in by_hand) and any("network" in r for r in by_hand)
    assert any(r[0] == "docker" and r[1].startswith("the docker CLI") and r[2] == "READ" for r in rows)
    # the sections every starter wants carry an audit: no section is silent
    for name, section in {s.name: s for s in bs.discover()}.items():
        assert section.render is not None, name
    assert "BY HAND" in (REPO / "docs" / "OPERATIONS.md").read_text()      # the standing audit in the docs


def test_a_section_audits_what_it_never_makes():
    """A section's render names, in the audit the README tabulates, each
    thing it never makes as BY HAND with its reason (the docker section:
    the daemon and the network are the team's)."""
    from cs_image_system.docker_runtime.bootstrap import render
    for reaches in (True, False):
        rendered = render({"runtime": "widgets-docker", "ci_reaches": reaches})
        statuses = {res: status for res, status, _ in rendered.coverage}
        assert statuses["the daemon of `widgets-docker`"] == "BY HAND"
        assert statuses["the network the runtime names"] == "BY HAND"
        assert all(status in COVERAGE_STATUSES for status in statuses.values()), statuses
        assert all(why for _, _, why in rendered.coverage)
