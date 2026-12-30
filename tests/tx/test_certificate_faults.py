"""Faults planted in the integrator (`benchmarks/tx/certificate_faults.py`): the certificate of each
such run is `FAILED`, and that of the same run without the fault is not."""

from __future__ import annotations

import pytest

from benchmarks.tx import certificate_faults


@pytest.mark.parametrize("name", [*certificate_faults.SOUND, *certificate_faults.FAULTS])
def test_the_certificate_finds_the_fault(name: str) -> None:
    right, line = certificate_faults.judged(name)
    assert right, line
