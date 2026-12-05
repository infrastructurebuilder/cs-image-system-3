# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The `s3` kind renders a root's state key under the backend's declared
prefix. (A whole dry run over an s3-only tree needs the shared fixture and
is the repository suite's: ``tests/test_s3_only_tree.py``.)"""
from __future__ import annotations

from cs_image_system.aws_state_plugin.tf_s3_state_models import S3_KIND


def test_the_kind_renders_the_key_under_the_prefix():
    settings = {"bucket": "b", "region": "us-east-2", "key_prefix": "statefiles/x/", "encrypt": True,
                "use_lockfile": True, "profile": "noaa"}
    assert str(S3_KIND.location(settings, "aws-ebs")) == "s3://b/statefiles/x/aws_ebs.tfstate"
    backend = S3_KIND.backend_settings(settings, "aws-ebs")
    assert backend["bucket"] == "b" and backend["key"] == "statefiles/x/aws_ebs.tfstate" and backend["region"] == "us-east-2"
