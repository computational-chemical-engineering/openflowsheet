"""LINE07 PERF-1: the P0 protocol's pins (`benchmarks/perf/protocol.json`, PERF-plan §3, §0.1 A3).

- A3: each fixture's c1 (one ulp up of its first fixed nonzero specification) survives the
  change set's serialization through the project store and the unit conversion the route applies:
  the stored value has the protocol's `bits_after`, and its SI value differs from the base's.
- Every builder gives the change set whose digest the protocol pins.
- Every boundary function the protocol names exists on this tree (a missing one is a Stop).
"""

from __future__ import annotations

import json
import math
import struct
import sys
from pathlib import Path
from typing import Any, Final

import pytest

ROOT: Final = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from benchmarks.perf import fixtures  # noqa: E402
from benchmarks.perf.run import _resolve  # noqa: E402

PROTOCOL: Final = json.loads((ROOT / "benchmarks/perf/protocol.json").read_text("utf-8"))
FIXTURES: Final = {f["id"]: f for f in PROTOCOL["fixtures"]}
CHANGED: Final = sorted(i for i, f in FIXTURES.items() if "changes" in f)


def _bits(value: float) -> str:
    return struct.pack(">d", value).hex()


def _si(specification: dict[str, Any]) -> float:
    """The specification's value in SI as the route converts it (ADR 0016 `unit-conversion-v2`):
    a v2 target as `v2_compiled_run._material` passes it, a legacy target with its path and
    component as `models/revision_flowsheet.py` does."""
    from openflowsheet.units import convert_input_value

    target = specification["target"]
    kind = specification["kind"]
    if "variable" in target:
        value, _ = convert_input_value(
            specification["id"],
            specification["value"],
            specification["unit"],
            kind,
            kind,
            "",
            None,
            {},
        )
    else:
        value, _ = convert_input_value(
            specification["id"],
            specification["value"],
            specification["unit"],
            kind,
            kind,
            str(target.get("path", "")),
            target.get("component"),
            {},
        )
    assert value is not None
    return float(value)


def _stored(tmp_path: Path, fixture: str, change: str) -> tuple[dict[str, Any], dict[str, Any]]:
    """The base and the changed specification as the project store returns them."""
    from openflowsheet.application.local import LocalApplication
    from openflowsheet.application.transaction_types import Change, Edit

    change_set = fixtures.BUILDERS[fixture]()
    document = fixtures.document_of(change_set)
    target = fixtures.first_fixed(document)["id"]
    with LocalApplication.create(
        tmp_path / fixture, project_id=f"perf-a3-{fixture.lower()}"
    ) as app:
        base_change, expected, key = Change.from_change_set(change_set)
        base = app.commit_change(base_change, expected, key).revision_id
        assert base is not None
        specifications = fixtures.changed_specifications(document, change)
        edit = Edit("set", ("specifications",), specifications)
        changed = app.commit_change(Change(edits=(edit,)), base, f"perf-a3-{fixture}-{change}")
        assert changed.status == "committed", changed
        found = []
        assert changed.revision_id is not None
        for revision_id in (base, changed.revision_id):
            with app.store.reading() as connection:
                stored = app.store.get_revision(connection, revision_id)
            assert stored is not None
            (row,) = [s for s in stored.as_document()["specifications"] if s["id"] == target]
            found.append(row)
    return found[0], found[1]


@pytest.mark.parametrize("fixture", CHANGED)
def test_perf_a3_c1_survives_serialization_and_unit_conversion(
    tmp_path: Path, fixture: str
) -> None:
    pinned = FIXTURES[fixture]["changes"]["c1"]
    base, changed = _stored(tmp_path, fixture, "c1")
    print(
        f"\n{fixture} c1 {pinned['specification_id']} [{pinned['unit']}]: "
        f"{base['value']!r} -> {changed['value']!r}"
    )
    assert (changed["id"], changed["unit"], changed["kind"]) == (
        pinned["specification_id"],
        pinned["unit"],
        pinned["kind"],
    )
    assert _bits(float(base["value"])) == pinned["bits_before"]
    assert _bits(float(changed["value"])) == pinned["bits_after"]
    assert float(changed["value"]) == math.nextafter(float(base["value"]), math.inf)
    si_base, si_changed = _si(base), _si(changed)
    assert _bits(si_changed) != _bits(si_base)
    assert si_changed > si_base


@pytest.mark.parametrize("fixture", CHANGED)
def test_perf_a3_c2_is_the_base_times_1_01(fixture: str) -> None:
    pinned = FIXTURES[fixture]["changes"]["c2"]
    before = struct.unpack(">d", bytes.fromhex(pinned["bits_before"]))[0]
    assert pinned["bits_after"] == _bits(before * 1.01)
    assert pinned["bits_before"] == FIXTURES[fixture]["changes"]["c1"]["bits_before"]


@pytest.mark.parametrize("row", sorted(fixtures.BUILDERS))
def test_perf_builders_give_the_pinned_change_sets(row: str) -> None:
    fixture = FIXTURES.get(row) or FIXTURES[row.split("-")[0]]
    pinned = fixture["change_set_sha256"]
    if isinstance(pinned, dict):
        pinned = pinned[row]
    assert fixtures.sha256_json(fixtures.BUILDERS[row]()) == pinned


def test_perf_every_boundary_function_exists() -> None:
    missing = []
    for route in PROTOCOL["routes"].values():
        for boundary in route["boundaries"]:
            targets = boundary.get("target")
            if boundary["name"] in ("proc", "import") or not isinstance(targets, list):
                continue
            for target in targets:
                try:
                    owner, attribute = _resolve(target)
                    getattr(owner, attribute)
                except (ImportError, AttributeError):
                    missing.append(target)
    assert not missing


def test_perf_every_fixture_has_kinds_and_an_expectation_or_a_skip_reason() -> None:
    for fixture in PROTOCOL["fixtures"]:
        if fixture.get("skipped"):
            assert fixture["skipped"].split("(")[0] in ("fixture_absent",)
            continue
        assert fixture["kinds"], fixture["id"]
        assert fixture["expected"], fixture["id"]
