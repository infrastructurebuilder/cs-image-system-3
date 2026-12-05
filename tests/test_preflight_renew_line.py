# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""A session that wants renewing names, on its preflight line, the command that renews it.

The plugin answers ``renew`` in its ``SessionStatus``; the core prints it on
the line of a session that is absent, lapsed or shorter than the expected
run, so whatever relays the ``session:`` lines (the release's refusal, a
take's) and every refusal that says "the session line names the command"
(the release's minutes refusal, ``state --strict``) is true. Lapsed counts
the expiry the plugin read, renewing or not: a self-renewing token that has
lapsed is what the release's minutes refusal counts. A session with time
left, or one whose plugin gives no command, carries none.

Specification 003, US1 acceptance scenario 2, FR-007 (task T057).
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from cs_image_system.engine.commands import preflight

NOW = datetime(2026, 12, 3, 12, 0, tzinfo=timezone.utc)
RENEW = "aws sso login --profile p"


def test_an_expired_sessions_line_names_its_renew_command():
    info = preflight.SessionInfo("aws-main", "aws", "profile p", NOW - timedelta(minutes=5), renew=RENEW)
    line = info.line(NOW, expected=30)
    assert "EXPIRED" in line and "aws-main" in line and RENEW in line


def test_an_absent_sessions_line_names_its_renew_command():
    info = preflight.SessionInfo("aws-main", "aws", "no profile", None, "no profile configured", present=False,
                                 renew=RENEW)
    line = info.line(NOW, expected=30)
    assert "aws-main" in line and "no profile configured" in line and RENEW in line


def test_a_session_shorter_than_the_expected_run_names_its_renew_command():
    """`state --strict` refuses a blocking session saying "the session line names the command": it does."""
    short = preflight.SessionInfo("aws-main", "aws", "profile p", NOW + timedelta(minutes=10), renew=RENEW)
    assert short.blocking(NOW, 30)
    assert "SHORTER" in short.line(NOW, expected=30) and RENEW in short.line(NOW, expected=30)


def test_a_self_renewing_session_whose_token_lapsed_names_its_renew_command():
    """The AWS plugin answers a lapsed token whose refresh works with the old expiry and ``renews``; the
    release's minutes refusal counts that expiry and points at `just preflight`, whose line then names the
    command."""
    renewing = preflight.SessionInfo("aws-main", "aws", "profile p", NOW - timedelta(minutes=5),
                                     "refreshes itself", renews=True, renew=RENEW)
    advisory = renewing.advisory_minutes_left(NOW)
    assert advisory is not None and advisory < 0 and not renewing.blocking(NOW, 30)
    assert "aws-main" in renewing.line(NOW, expected=30) and RENEW in renewing.line(NOW, expected=30)


def test_a_session_the_minutes_count_as_lapsed_always_names_its_renew_command():
    """Whatever session `session_minutes_left` finds lapsed (its advisory minutes, renewing or not), its line
    names the command: the minutes refusal's pointer at `just preflight` holds for every one."""
    for exp in (NOW - timedelta(minutes=1), NOW - timedelta(hours=2)):
        for renews in (False, True):
            info = preflight.SessionInfo("s", "aws", "profile p", exp, "n", renews=renews, renew=RENEW)
            minutes = info.advisory_minutes_left(NOW)
            assert minutes is not None and minutes < 0 and RENEW in info.line(NOW, expected=30), (exp, renews)


def test_a_live_session_or_one_without_a_command_names_none():
    live = preflight.SessionInfo("aws-main", "aws", "profile p", NOW + timedelta(minutes=50), renew=RENEW)
    assert RENEW not in live.line(NOW, expected=30)
    renewing = preflight.SessionInfo("d", "docker", "local daemon", None, "answers", renews=True, renew=RENEW)
    assert RENEW not in renewing.line(NOW, expected=30)
    renewing_live = preflight.SessionInfo("aws-main", "aws", "profile p", NOW + timedelta(minutes=10),
                                          "refreshes itself", renews=True, renew=RENEW)
    assert RENEW not in renewing_live.line(NOW, expected=30)         # renews, so short is not blocking
    bare = preflight.SessionInfo("x", "some-cloud", "token", NOW - timedelta(minutes=5))
    assert "EXPIRED" in bare.line(NOW, expected=30) and "renew" not in bare.line(NOW, expected=30)


def test_a_command_already_in_the_note_is_not_said_twice():
    info = preflight.SessionInfo("aws-main", "aws", "no profile", None, f"run {RENEW} first", present=False,
                                 renew=RENEW)
    assert info.line(NOW, expected=30).count(RENEW) == 1


def test_a_plugins_renew_command_reaches_the_line_of_its_absent_session(monkeypatch):
    """What a plugin puts in ``renew`` reaches the line, through the same
    ``_from_status`` the preflight builds every line with: the docker
    plugin's, whose session is its daemon answering (none answers: absent)."""
    from cs_image_system.docker_runtime import docker_runtime_builders as drb
    monkeypatch.setattr(drb, "probe_daemon", lambda binary, env, timeout=20: (False, "no daemon answers"))
    status = drb.DockerContainerBuilder.session_status({}, {})
    assert status is not None
    info = preflight._from_status("docker-fixture", "docker", status)
    assert not info.present and status.renew and status.renew in info.line(NOW, expected=30)


def test_the_aws_plugins_absent_session_carries_its_login_through_the_line(tmp_path):
    """What the AWS plugin puts in ``renew`` reaches the line (no profile at all: absent)."""
    from cs_image_system.aws_runtime import session as aws_session
    status = aws_session.session_status({}, environ={}, aws_dir_=tmp_path)
    info = preflight._from_status("aws-main", "aws", status)
    assert not info.present and status.renew and status.renew in info.line(NOW, expected=30)
