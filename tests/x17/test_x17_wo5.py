"""X17-WO5: the `x17-transport-v1` parameter set is package data (registration §13 row 5), so an
installed package serves S-KG's cells."""

from __future__ import annotations

import hashlib

from conftest import REPO_ROOT

from openflowsheet.application.stream_transport import PARAMETER_SET
from openflowsheet.resources import PACKAGED, packaged, repository_path

#: The record's SHA-256 before it became package data (X17-WO1b; the bytes did not change).
RECORD_SHA256 = "f0b3987c716028ee6a17359ad6226ae4c14915e6ec443bce1bba4c6c2122d7d0"


def test_the_parameter_set_is_package_data_with_the_repository_bytes() -> None:
    assert PARAMETER_SET in PACKAGED
    assert repository_path(PARAMETER_SET) == PARAMETER_SET
    shipped = packaged(PARAMETER_SET).read_bytes()
    assert shipped == (REPO_ROOT / PARAMETER_SET).read_bytes()
    assert hashlib.sha256(shipped).hexdigest() == RECORD_SHA256
