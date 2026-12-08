"""X08-R11b (ADR 0065 D16 text 7-11; LINE07-X08 round 3, ruling 3): the coverage pressure pre-check.

- A ratio parameter `{value: r, unit: "1", of: "feed.P"}` whose r x P_feed lies outside a method's
  `describe().domain["P"]` gives `coverage_parameter_out_of_domain(<unit>, <method>, <parameter>)`;
  inside, and exactly on a bound (bounds inclusive), it gives none.
- A parameter of kind `pressure` in a pressure unit (a difference, `pressure_drop`) is not checked
  and logs nothing.
- The instantiated case takes r x P_feed of the method's own feed state, bitwise for the turbine.
"""

from __future__ import annotations

import copy
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Final

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import coverage_matrix as cm  # type: ignore[import-not-found]  # noqa: E402

REGISTRY: Final = cm._builtin_registry()  # noqa: SLF001
BASES: Final = cm.load_bases(cm.BASES)
METHOD: Final = "composed.wilson-ig-v2"  # domain P in [3e4, 2e5]; its vapour state is at 1e5 Pa
UNITS: Final = {(u.id, u.version): u for u in REGISTRY.descriptors(("unit_model",))}
METHODS: Final = {(m.id, m.version): m for m in REGISTRY.descriptors(("property_method",))}


def _check(parameters: dict[str, Any], kinds: dict[str, str]) -> tuple[list[str], list[str]]:
    """The pre-check of one synthetic unit (a `vapour` feed) over the one admitted wilson row."""
    unit = SimpleNamespace(
        id="synthetic.block",
        payload={
            "coverage": {"feed": "vapour", "parameters": parameters, "specifications": []},
            "parameters": [{"name": n, "quantity_kind": k} for n, k in kinds.items()],
        },
    )
    method = next(m for m in METHODS.values() if m.id == METHOD)
    row = {
        "admitted": True,
        "unit": unit.id,
        "unit_version": "1",
        "method": method.id,
        "method_version": method.version,
    }
    return cm.domain_problems(
        [row], {(unit.id, "1"): unit}, {(method.id, method.version): method}, BASES
    )


def test_ratio_outside_the_domain_is_named() -> None:
    problems, lines = _check(
        {"p_spec": {"value": 3.0, "unit": "1", "of": "feed.P"}}, {"p_spec": "pressure"}
    )
    assert problems == [f"coverage_parameter_out_of_domain(synthetic.block, {METHOD}, p_spec)"]
    assert len(lines) == 1
    assert "300000.0 Pa" in lines[0]
    assert "OUTSIDE" in lines[0]


def test_ratio_inside_and_on_a_bound_is_not_a_problem() -> None:
    for ratio in (1.5, 2.0, 0.3):  # 1.5e5, the upper bound 2e5, the lower bound 3e4
        problems, lines = _check(
            {"p_spec": {"value": ratio, "unit": "1", "of": "feed.P"}}, {"p_spec": "pressure"}
        )
        assert problems == []
        assert len(lines) == 1


def test_pressure_difference_in_pascal_is_not_checked() -> None:
    parameters = {"pressure_drop": {"value": 0.0, "unit": "Pa"}}
    problems, lines = _check(parameters, {"pressure_drop": "pressure"})
    assert (problems, lines) == ([], [])
    big = copy.deepcopy(parameters)
    big["pressure_drop"]["value"] = 9.0e9  # far outside any domain, still a difference
    assert _check(big, {"pressure_drop": "pressure"}) == ([], [])


def test_case_takes_r_times_the_feed_pressure() -> None:
    method = next(m for m in METHODS.values() if m.id == "composed.iapws95-v1")
    turbine = next(u for u in UNITS.values() if u.id == "std.turbine")
    document = cm.case_revision(turbine, method, BASES[method.id])
    instance = next(i for i in document["instances"] if i["id"] == cm.UNIT)
    given = instance["parameters"]["p_spec"]
    assert (given["unit"], given["value"]) == (
        "Pa",
        0.5 * BASES[method.id]["states"]["vapour"]["P"],
    )
    assert given["value"] == 50000.0
