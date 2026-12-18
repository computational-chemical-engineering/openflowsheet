"""X09 fixtures: the registered reference and the M01 component records of `composed.pr-c1-v1`."""

from __future__ import annotations

import json
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests" / "f4"))

from compose_support import legacy_lock  # noqa: E402


@pytest.fixture(scope="session")
def x09_reference() -> dict[str, Any]:
    return json.loads((ROOT / "benchmarks" / "x09" / "reference.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def m01_records() -> list[tuple[str, Mapping[str, Any]]]:
    lock = legacy_lock("composed.pr-c1-v1")
    return [(ident, lock.record(sha)) for ident, sha in lock.components("mixed")]
