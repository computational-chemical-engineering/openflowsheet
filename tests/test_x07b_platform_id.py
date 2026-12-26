"""X07b section 4.1: one table of platform ids, and what the general-NLP path calls a platform."""

from __future__ import annotations

import platform
import sys

import pytest

from openflowsheet import _platform
from openflowsheet.run import platform_refs
from openflowsheet.studies.nlp import closure


def _run_as(monkeypatch: pytest.MonkeyPatch, machine: str, system: str) -> None:
    monkeypatch.setattr(platform, "machine", lambda: machine)
    monkeypatch.setattr(platform, "system", lambda: system)


@pytest.mark.parametrize(("pair", "expected"), sorted(_platform.PLATFORM_IDS.items()))
def test_the_id_is_the_one_the_nlp_path_and_the_references_use(
    monkeypatch: pytest.MonkeyPatch, pair: tuple[str, str], expected: str
) -> None:
    _run_as(monkeypatch, *pair)
    assert _platform.platform_id() == expected
    assert closure.running_platform() == expected
    assert platform_refs.current_platform() == expected


def test_an_unmapped_platform_has_no_id_and_is_named_by_its_parts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _run_as(monkeypatch, "riscv64", "Linux")
    assert _platform.platform_id() is None
    assert platform_refs.current_platform() is None
    assert closure.running_platform() == f"{sys.platform}-riscv64"


def test_the_references_read_the_one_table() -> None:
    assert platform_refs.PLATFORM_IDS is _platform.PLATFORM_IDS
