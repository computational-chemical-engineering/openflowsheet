"""X10G-WO3: the bases `units` sub-entries and `{from: bases}` (X10G-registration section 5.3;
ADR 0065 Amendment 8 (2), (3)), X10G.C11 and C12 (section 7).

- A coverage parameter given as `{from: bases}` takes `units.<unit id>.parameters.<name>`: the
  generated case equals the one with the value given inline; absent, the case is `missing`.
- A sub-entry's own `states` (and components) are the unit's case's and are re-measured.
- A component map is instantiated entry by entry.
- C11: a mass-conserving reaction passes, a non-conserving one fails, named by sub-entry; a
  zero denominator or all-zero coefficients is a C11 problem on that row, not a crash.
- C12: a component map, a component string and a reaction name the sub-entry's components.

The mutations are on copies of the built-in descriptors and of the bases file; no case is solved.
"""

from __future__ import annotations

import copy
import dataclasses
import sys
from pathlib import Path
from typing import Any, Final

import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import coverage_matrix as cm  # type: ignore[import-not-found]  # noqa: E402

REGISTRY: Final = cm._builtin_registry()
BASES: Final = cm.load_bases()
IAPWS: Final = "composed.iapws95-v1"
PR_C1: Final = "composed.pr-c1-v1"
#: Section 5.3's pr-c1 reaction, N2 + 3 H2 -> 2 NH3, in ADR 0062 D11's form.
AMMONIA: Final = {"N2": [-1, 1], "H2": [-3, 1], "NH3": [2, 1]}


def _unit(ident: str, **parameters: Any) -> Any:
    unit = REGISTRY.resolve("unit_model", ident)
    payload = copy.deepcopy(dict(unit.payload))
    payload["coverage"]["parameters"].update(parameters)
    return dataclasses.replace(unit, document={**unit.document, "payload": payload})


def _bases(method: str, unit: str, sub: dict[str, Any]) -> dict[str, Any]:
    bases = copy.deepcopy(BASES)
    for entry in bases.values():  # W3-WO2b's reactor sub-entries: each control is its own alone
        entry.pop("units", None)
    bases[method]["units"] = {unit: sub}
    return bases


def test_from_bases_takes_the_sub_entry_value() -> None:
    method = REGISTRY.resolve("property_method", IAPWS)
    inline = REGISTRY.resolve("unit_model", "std.splitter")
    value = inline.payload["coverage"]["parameters"]["split_fraction"]
    unit = _unit("std.splitter", split_fraction=cm.FROM_BASES)
    bases = _bases(IAPWS, "std.splitter", {"parameters": {"split_fraction": value}})
    assert cm.case_revision(unit, method, bases[IAPWS]) == cm.case_revision(
        inline, method, BASES[IAPWS]
    )


def test_from_bases_without_the_value_is_missing() -> None:
    method = REGISTRY.resolve("property_method", IAPWS)
    unit = _unit("std.splitter", split_fraction=cm.FROM_BASES)
    outcome, _ = cm.run_case(unit, method, BASES)
    assert outcome == {
        "status": "missing",
        "reason": "bases entry lacks units.std.splitter.parameters split_fraction",
    }


def test_a_sub_entry_state_is_the_case_feed_and_is_measured() -> None:
    method = REGISTRY.resolve("property_method", IAPWS)
    unit = REGISTRY.resolve("unit_model", "std.heater")
    state = {"T": 500.0, "P": 100000.0, "z": [1.0], "phase_set": ["VAPOR"]}
    bases = _bases(IAPWS, "std.heater", {"states": {"vapour": state}})
    document = cm.case_revision(unit, method, bases[IAPWS])
    feed = next(i for i in document["instances"] if i["id"] == "feed1")
    assert feed["parameters"]["t_spec"]["value"] == 500.0
    wrong = {**state, "phase_set": ["LIQUID"]}
    problems, lines = cm._bases_problems(
        REGISTRY, {IAPWS: _bases(IAPWS, "std.heater", {"states": {"vapour": wrong}})[IAPWS]}
    )
    assert f"bases {IAPWS} units.std.heater vapour T=500.0 P=100000.0 -> ['VAPOR']" in lines
    assert problems == [
        f"bases {IAPWS} units.std.heater vapour: measured ['VAPOR'], recorded ['LIQUID']"
    ]


def test_a_component_map_is_instantiated_entry_by_entry() -> None:
    state = BASES[PR_C1]["states"]["vapour"]
    given = {"H2": {"unit": "1", "value": 1.0}, "NH3": {"unit": "1", "value": 0.0}}
    found = cm._coverage_value("split_top", "dimensionless", given, state)
    assert set(found) == {"H2", "NH3"}
    assert found["H2"]["value"] == 1.0
    assert found["NH3"]["meaning"] == "coverage split_top[NH3]"


def test_c11_a_conserving_reaction_passes() -> None:
    problems, lines = cm.unit_entry_problems(_bases(PR_C1, "test.reactor", {"reaction": AMMONIA}))
    assert problems == []
    (line,) = lines
    head = f"reaction {PR_C1} units.test.reactor: relative mass imbalance "
    assert line.startswith(head)
    # Exact over the stored doubles: 6.4e-18, the records' rounding (section 5.3's 0.0 is a
    # binary64 sum of the same values).
    assert 0.0 <= float(line.removeprefix(head)) < 1e-15


def test_c11_a_non_conserving_reaction_fails() -> None:
    reaction = {**AMMONIA, "NH3": [1, 1]}
    problems, _ = cm.unit_entry_problems(_bases(PR_C1, "test.reactor", {"reaction": reaction}))
    assert len(problems) == 1
    assert problems[0].startswith(f"C11 {PR_C1} units.test.reactor reaction: relative mass")
    assert problems[0].endswith("> 0.0001")


@pytest.mark.parametrize(
    "reaction",
    [{**AMMONIA, "NH3": [1, 0]}, {name: [0, 1] for name in AMMONIA}],
    ids=["zero-denominator", "all-zero"],
)
def test_c11_a_degenerate_reaction_is_a_problem_not_a_crash(
    reaction: dict[str, list[int]],
) -> None:
    problems, lines = cm.unit_entry_problems(_bases(PR_C1, "test.reactor", {"reaction": reaction}))
    assert len(problems) == 1
    assert problems[0].startswith(f"C11 {PR_C1} units.test.reactor reaction: ZeroDivisionError")
    assert lines == []


def test_c12_component_indexed_values_name_the_components() -> None:
    ids = [c["id"] for c in BASES[PR_C1]["components"]]
    split = {c: {"unit": "1", "value": 1.0} for c in ids}
    clean = {"parameters": {"split_top": split, "key": "N2"}, "reaction": AMMONIA}
    assert cm.unit_entry_problems(_bases(PR_C1, "test.unit", clean))[0] == []
    short = {c: q for c, q in split.items() if c != "CH4"}
    bad = {"parameters": {"split_top": short, "key": "Xe"}, "reaction": {**AMMONIA, "Xe": [1, 1]}}
    problems, lines = cm.unit_entry_problems(_bases(PR_C1, "test.unit", bad))
    where = f"C12 {PR_C1} units.test.unit"
    assert problems == [
        f"{where} split_top: names {sorted(short)}, components {sorted(ids)}",
        f"{where} key: Xe is not a component",
        f"{where} reaction: ['Xe'] are not components",
    ]
    assert lines == []  # no C11 on a reaction whose components are not all known


def test_c12_reads_the_sub_entry_own_components() -> None:
    own = [c for c in BASES[PR_C1]["components"] if c["id"] in ("H2", "N2", "NH3")]
    sub = {"components": own, "reaction": AMMONIA, "parameters": {"key": "Ar"}}
    problems, _ = cm.unit_entry_problems(_bases(PR_C1, "test.reactor", sub))
    assert problems == [f"C12 {PR_C1} units.test.reactor key: Ar is not a component"]
