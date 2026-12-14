"""PERF P1-4: one installation legacy store per process, shared by `record_stack` and
`installation_stack`; a registration never reaches it."""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from typing import Any

import pytest

from openflowsheet.application.jobs import runner
from openflowsheet.records import identify
from openflowsheet.records import stack as stack_module
from openflowsheet.records.stack import INSTALLATION_LEGACY, LegacyStore
from openflowsheet.run import replay_v2


def _component() -> dict[str, Any]:
    return {
        "record_format": "openflowsheet-record-v2",
        "record_type": "component",
        "type_version": "1.0.0",
        "id": "PERF4-W",
        "name": "Water",
        "sources": {"s": {"version": "1"}},
        "synthetic": True,
        "amount_basis": "mol",
        "charge": 0,
        "elemental_verification": "NOT_APPLICABLE",
        "molar_mass": {
            "value": 0.018,
            "unit": "kg/mol",
            "kind": "molar_mass",
            "provenance": {"origin": ["measured"], "derivation": "direct", "source": "s"},
        },
    }


def test_the_routes_share_the_installation_legacy_store() -> None:
    assert runner.record_stack(None).legacy is INSTALLATION_LEGACY
    assert replay_v2.installation_stack().legacy is INSTALLATION_LEGACY
    assert INSTALLATION_LEGACY is stack_module.INSTALLATION_LEGACY


def test_two_installation_stacks_have_distinct_project_stores() -> None:
    first, second = replay_v2.installation_stack(), replay_v2.installation_stack()
    assert first.project is not second.project
    assert first.legacy is second.legacy


def test_registering_a_record_leaves_the_legacy_store_unchanged() -> None:
    stack = replay_v2.installation_stack()
    before = {row.sha for row in INSTALLATION_LEGACY.store().objects()}
    outcome = identify(_component())
    assert outcome.errors == ()
    sha = stack.register(outcome, principal="tester").record_sha256
    after = {row.sha for row in INSTALLATION_LEGACY.store().objects()}
    assert after == before
    assert sha not in after
    assert {row.sha for row in stack.project.objects()} == {sha}


def test_a_loader_that_raises_once_is_retried() -> None:
    calls = 0

    def loader() -> Iterator[Mapping[str, Any]]:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise RuntimeError("first call fails")
        yield _component()

    legacy = LegacyStore(loader)
    with pytest.raises(RuntimeError, match="first call fails"):
        legacy.store()
    assert len(legacy.store().objects()) == 1
    assert legacy.store() is legacy.store()
    assert calls == 2
