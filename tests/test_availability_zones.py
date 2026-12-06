# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""A declared availability zone reaches the AWS EBS root's module call.

The core's zone rules (a zone is declared, never inferred; an unset zone
and a regional storage constrain nothing; an incompatible set is refused
at validate) are proven in the core suite over the test kit's cloud
double and its zonal disk (``packages/system/tests/test_cloud_double_storage_rules.py``
and ``test_cloud_double.py``, specification 007, research R6).

AWS-only (specification 007, carried to the AWS family by T040): the case
below reads the AWS EBS builder's own source.
"""
from __future__ import annotations


def test_a_declared_zone_reaches_the_module_call():
    """Declaring a zone must PIN it, or validate would be checking a value the
    emission ignores -- the module derives one from the subnet otherwise."""
    import inspect

    from cs_image_system.aws_tofu_ebs_instance_plugin.tf_storage_builder import TofuEbsStorageBuilder
    src = inspect.getsource(TofuEbsStorageBuilder.module_args)
    assert 'getattr(storage, "availability_zone", None)' in src
    assert src.index('getattr(storage, "availability_zone", None)') < src.index("default_availability_zone")
