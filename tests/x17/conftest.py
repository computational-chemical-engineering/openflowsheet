"""X17: the two reference JSONs of the registration (`docs/derivations/X17-registration.md` §15)
as session fixtures, so a test reads each file once."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

_BENCHMARKS = Path(__file__).resolve().parents[2] / "benchmarks" / "x17"


def _load(name: str) -> dict[str, Any]:
    document: dict[str, Any] = json.loads((_BENCHMARKS / name).read_text(encoding="utf-8"))
    return document


@pytest.fixture(scope="session")
def x17_reference() -> dict[str, Any]:
    """`benchmarks/x17/reference.json`: the registered states and record values (17 digits)."""
    return _load("reference.json")


@pytest.fixture(scope="session")
def x17_oracle_inputs() -> dict[str, Any]:
    """`benchmarks/x17/oracle-inputs.json`: the component constants the oracle ran at."""
    return _load("oracle-inputs.json")


@pytest.fixture(scope="session")
def x17_parameter_set() -> dict[str, Any]:
    """The `x17-transport-v1` record as shipped (`benchmarks/x17/x17-transport-v1.json`)."""
    return _load("x17-transport-v1.json")
