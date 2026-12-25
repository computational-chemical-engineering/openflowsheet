"""The index `node` (ADR 0082 D3): E-X13-5 (ids, order of rows and columns, invalid manifests) and
E-F6-9's generator on the four reactors (E-X13-7), which `scripts/zero_flow_coverage.py` itself
leaves out: its probe material has one component."""

from __future__ import annotations

import copy
import re
import sys
from dataclasses import replace
from pathlib import Path
from typing import Any, Final

import pytest
from test_x13_pfr import FORWARD, pf2, pfr, pinned
from unit_support import SHIFT, UNIT, document, power_law, quantity, rate, run

from openflowsheet.application import v2_compiled_run as route
from openflowsheet.material.vid import VariableId
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1
from openflowsheet.records.importers.legacy import available_records
from openflowsheet.records.stack import LegacyStore, StoreStack
from openflowsheet.records.store import RecordStore
from openflowsheet.revision_v2 import parse
from openflowsheet.std import pfr as unit
from openflowsheet.std.pfr import MANIFEST
from openflowsheet.units_v2.compile import PointOpening, compile_units
from openflowsheet.units_v2.manifest import manifest_problem
from openflowsheet.units_v2.nodes import node_ids, point_node

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

import zero_flow_coverage as generator  # noqa: E402

#: The largest K of `std.pfr`: 256 elements of three stages.
K: Final = 768
#: Ids that a separator inside one index would confuse: dots, digits and colons.
REACTIONS: Final = ("r1", "r1.7", "r1.7.7", "7", "7.7", "1:7", "r1-7")
OWNED: Final = re.compile(r"(?P<owner>[^~#\[\]]+)~(?P<field>xi|x)\[([^\[\]]+)\]\[([1-9][0-9]*)\]")


def test_e_x13_5_the_ids_parse_back_to_their_parts() -> None:
    wanted: dict[str, tuple[str, str, str, int]] = {}
    for field in ("xi", "x"):
        for name in REACTIONS:
            for k in range(1, K + 1):
                vid = VariableId((UNIT,), field, (name, str(k))).render()
                assert vid not in wanted
                wanted[vid] = (UNIT, field, name, k)
        ids = node_ids(f"{UNIT}~{field}", K, REACTIONS)
        assert list(ids) == [v for v, (_, f, _, _) in wanted.items() if f == field]
    for vid, parts in wanted.items():
        found = OWNED.fullmatch(vid)
        assert found is not None
        owner, field, name, k = found.groups()
        assert (owner, field, name, int(k)) == parts


def test_e_x13_5_the_point_ids_parse_back_to_their_parts() -> None:
    """A declared point id holds no dot, so the last dot ends the name."""
    ids = {point_node(p, k): (p, k) for p in ("node", "node_t", "n1") for k in range(1, K + 1)}
    assert len(ids) == 3 * K
    for text, (point, k) in ids.items():
        name, _, node = text.rpartition(".")
        assert (name, int(node)) == (point, k)
    manifest = copy.deepcopy(MANIFEST)
    manifest["state_points"][0]["id"] = "node.1"
    assert manifest_problem(manifest) == "/state_points/0/id"


def _routed(revision: dict[str, Any]) -> tuple[Any, Any]:
    """The route's material and topology of `revision`."""
    parsed = parse(revision)
    records = StoreStack(RecordStore.in_memory(), LegacyStore(available_records))
    scales = route.energy_scales(F6_COMPILED_V1.as_document())
    material = route._material(parsed, records, scales)
    return material, route._topology(parsed, material)


def test_e_x13_5_rows_and_columns_run_over_the_nodes_first() -> None:
    law = rate(1.0, 700.0, 60e3, FORWARD)
    revision = pfr(256, 1.0, 1e5, (1.0, 3.0, 0.0, 0.0), 600.0, law)
    (reactions,) = revision["reaction_sets"]
    second = {**reactions["reactions"][0], "id": "r1.7"}
    reactions["reactions"].append(second)
    reactions["kinetics"] = power_law({"r1": law, "r1.7": law}, "fugacity")
    _, topology = _routed(revision)
    (reactor,) = (u for u in topology.units if u.binding.instance == UNIT)
    found = reactor.model.declare(reactor.binding)
    names = ("r1", "r1.7")
    assert found.owned_variables == (
        *(f"{UNIT}~xi[{r}][{k}]" for r in names for k in range(1, K + 1)),
        *(f"{UNIT}~x[h_node][{k}]" for k in range(1, K + 1)),
        f"{UNIT}~Q[duty]",
    )
    rows = [name.removeprefix(f"{UNIT}.") for name in found.rows]
    assert rows == [
        *(f"colloc[{r}][{k}]" for r in names for k in range(1, K + 1)),
        *(f"node_h[{k}]" for k in range(1, K + 1)),
        *(f"mole[{c}]" for c in SHIFT),
        "rx_p",
        "rx_energy",
    ]
    assert [p[0] for p in found.state_points] == [f"node.{k}" for k in range(1, K + 1)]


def _without_nodes(m: dict[str, Any]) -> None:
    del m["nodes"]


def _not_structural(m: dict[str, Any]) -> None:
    next(p for p in m["parameters"] if p["name"] == "elements")["structural"] = False


def _per_zero(m: dict[str, Any]) -> None:
    m["nodes"]["per"] = 0


def _unknown_parameter(m: dict[str, Any]) -> None:
    m["nodes"]["parameter"] = "stages"


def _not_an_integer(m: dict[str, Any]) -> None:
    next(p for p in m["parameters"] if p["name"] == "elements")["domain"]["integer"] = False


def _may_be_zero(m: dict[str, Any]) -> None:
    next(p for p in m["parameters"] if p["name"] == "elements")["domain"]["min"] = 0


def _node_first(m: dict[str, Any]) -> None:
    m["internal_variables"][0]["index"] = ["node", "reaction"]


def _extent_without_node(m: dict[str, Any]) -> None:
    m["internal_variables"][0]["index"] = "reaction"


def _outlet_amounts(m: dict[str, Any]) -> None:
    m["state_points"][0]["amounts"]["reacted"]["port"] = "outlet"


@pytest.mark.parametrize(
    ("change", "pointer"),
    [
        (_without_nodes, "/rows/0/index"),
        (_not_structural, "/nodes/parameter"),
        (_per_zero, "/nodes/per"),
        (_unknown_parameter, "/nodes/parameter"),
        (_not_an_integer, "/nodes/parameter"),
        (_may_be_zero, "/nodes/parameter"),
        (_node_first, "/internal_variables/0/index"),
        (_extent_without_node, "/state_points/0/amounts/reacted/extent"),
        (_outlet_amounts, "/state_points/0/amounts/reacted/port"),
    ],
)
def test_e_x13_5_an_invalid_manifest_is_refused_by_its_pointer(change: Any, pointer: str) -> None:
    manifest = copy.deepcopy(MANIFEST)
    assert manifest_problem(manifest) is None
    change(manifest)
    assert manifest_problem(manifest) == pointer


SHIFT_FEED: Final = [({"CO": 1.0, "H2O": 3.0}, 700.0)]
LAW: Final = rate(10.0, 700.0, 60e3, FORWARD, True)


def _equilibrium(model: str, aim: dict[str, float]) -> dict[str, Any]:
    reactions = {} if model == "std.gibbs_reactor" else {"reactions": {"r1": SHIFT}}
    return document(model, tuple(SHIFT), SHIFT_FEED, 1e5, **reactions, **aim)


def _stirred(aim: dict[str, float]) -> dict[str, Any]:
    return document(
        "std.cstr", tuple(SHIFT), SHIFT_FEED, 1e5, reactions={"r1": SHIFT},
        kinetics=power_law({"r1": LAW}, "fugacity"),
        parameters={"volume": quantity("volume", "m3", 0.1)}, **aim,
    )  # fmt: skip


#: Case -> its revision for an outlet's T or none (then the duty is 0), and its specification sets.
CASES: Final[dict[str, tuple[Any, tuple[str, ...]]]] = {
    "std.gibbs_reactor": (lambda aim: _equilibrium("std.gibbs_reactor", aim), ("Q", "T")),
    "std.equilibrium_reactor": (
        lambda aim: _equilibrium("std.equilibrium_reactor", aim), ("Q", "T"),
    ),
    "std.cstr": (_stirred, ("Q", "T")),
    "std.pfr uniform_flux": (lambda aim: pf2(2, 0.1, **aim), ("Q", "T")),
    "std.pfr isothermal": (
        lambda aim: pf2(2, 0.1, thermal="isothermal", **aim), ("Q", "T", "T_R"),
    ),
}  # fmt: skip


def _case(name: str) -> generator.Case:
    """`name` with every pattern of its feed and outlet, compiled at the solved state of the
    specification set with the dormant connections' amounts at +0.0."""
    given, sets = CASES[name]

    def revision(closed: str) -> dict[str, Any]:
        found = given({"temperature": 700.0} if closed == "T" else {})
        return pinned(found) if closed == "T_R" else found

    flowing = {}
    for closed in sets:
        found = run(revision(closed))
        assert found.result.outcome == "CONVERGED"
        flowing[closed] = found.state()

    def build(dormant: frozenset[str], closed: str) -> generator.Built:
        material, topology = _routed(revision(closed))
        model, provider = material.fresh()
        still = [f"{c}@" for c in sorted(dormant)]
        if "F1" in dormant:
            # no feed, no extent (a node's amounts are not negative) and no duty; the label of the
            # feed's h is 0
            still += [f"{UNIT}~xi[", f"{UNIT}~Q[", "F1~h"]
        x = {
            v: 0.0 if v.startswith(tuple(still)) else value
            for v, value in flowing[closed].items()
        }  # fmt: skip
        candidates = tuple(phase.phase for phase in provider.describe_method().phase_models)
        opening = PointOpening(candidates, frozenset(candidates), "equilibrium")
        points = {
            f"{u.binding.instance}#{p[0]}": opening
            for u in topology.units
            for p in u.model.declare(u.binding).state_points
        }
        compiled = compile_units(
            topology.units, list(topology.layouts.values()), model, points,
            configuration_sha256="c" * 64, data_lock_sha256="a" * 64, state=x,
            specifications=topology.specifications,
        )  # fmt: skip
        for pid, bound in compiled.points.items():
            model.open(pid, tuple(x.get(v, 0.0) for v in (*bound.amounts, *bound.spec_inputs)))
        columns = tuple(
            v for v in compiled.spec.variable_ids if v.startswith(("S@", "S~", f"{UNIT}~"))
        )
        return generator.Built(compiled, x, UNIT, columns, {"reactor_dormant": "S"}, model)

    return generator.Case(name, ("F1", "S"), sets, build)


def _failures(name: str, *patterns: tuple[str, ...]) -> dict[tuple[tuple[str, ...], str], str]:
    """What the generator finds wrong, by pattern and specification set."""
    case, found = _case(name), {}
    for pattern in patterns:
        for closed in case.sets:
            report = generator.Report()
            generator.judge(case, frozenset(pattern), closed, report)
            assert (report.judged, report.infeasible) == (1, 0)
            if report.failures:
                found[pattern, closed] = "; ".join(report.failures)
    return found


@pytest.mark.parametrize("name", list(CASES))
def test_e_x13_7_a_flowing_and_a_dormant_reactor_are_regular(name: str) -> None:
    assert _failures(name, (), ("F1", "S")) == {}


@pytest.mark.parametrize("name", list(CASES))
def test_e_x13_7_the_patterns_that_no_balance_allows(name: str) -> None:
    """One of feed and outlet dormant: the mole rows fail, so no solution has these patterns, and
    E-F6-9 judges them all the same. The equilibrium units fail only at the registered exception
    of ADR 0065 note 14-2 (`generator.REGISTERED_EXCEPTIONS`). The points of `std.pfr` follow the
    feed and the form follows the outlet, which leaves the failures named here
    (X13-WO8-PFR-FORMS, for the design lane)."""
    sets = CASES[name][1]
    found = _failures(name, ("F1",), ("S",))
    if not name.startswith("std.pfr"):
        assert found == {}
        return
    # a point at the feed with a label for h or ξ: evaluated, and read by no row that is active
    read = {key: text for key, text in found.items() if key[0] == ("S",)}
    assert set(read) == {(("S",), closed) for closed in sets}
    assert all("evaluations with a label input" in t and ";" not in t for t in read.values())
    # nodes at rest and an outlet that flows: `iso` does not read T_R
    singular = {key: text for key, text in found.items() if key[0] == ("F1",)}
    wanted = {(("F1",), "Q"), (("F1",), "T")} if name.endswith("isothermal") else set()
    assert set(singular) == wanted
    assert all("zero_flow_form_missing(R, iso)" in text for text in singular.values())


@pytest.mark.parametrize("name", ["std.gibbs_reactor", "std.equilibrium_reactor"])
@pytest.mark.parametrize("closed", ["Q", "T"])
def test_note_14_2_the_registered_pattern_is_excepted(name: str, closed: str) -> None:
    report = generator.Report()
    generator.judge(_case(name), frozenset({"S"}), closed, report)
    assert report.failures == []
    (excepted,) = report.excepted
    assert "evaluations with a label input" in excepted


def test_note_14_2_control_a_wrong_clause_fails(monkeypatch: Any) -> None:
    (entry,) = generator.REGISTERED_EXCEPTIONS
    monkeypatch.setattr(
        generator, "REGISTERED_EXCEPTIONS", (replace(entry, clause="zero_flow_form_missing"),)
    )
    report = generator.Report()
    generator.judge(_case("std.gibbs_reactor"), frozenset({"S"}), "Q", report)
    assert report.excepted == []
    assert any("not reproduced" in f for f in report.failures)


@pytest.mark.parametrize("name", ["std.gibbs_reactor", "std.equilibrium_reactor"])
@pytest.mark.parametrize("closed", ["Q", "T"])
def test_note_14_2_a_run_presented_with_the_pattern_is_not_verified(name: str, closed: str) -> None:
    """Condition (c): an `initialization_hint` of zero outlet amounts while the feed flows."""
    revision = CASES[name][0]({"temperature": 700.0} if closed == "T" else {})
    stream = next(c for c in revision["connections"] if c["id"] == "S")
    stream["initialization_hint"] = {
        **{f"S@fluid~n[{c}]": quantity("molar_flow", "mol/s", 0.0) for c in SHIFT},
        "S~T": quantity("temperature", "K", 700.0),
        "S~P": quantity("pressure", "Pa", 1e5),
    }
    found = run(revision)
    assert found.certificate is None or found.certificate.verification_status != "VERIFIED"
    assert found.result.outcome != "CONVERGED"


def test_e_x13_7_control_without_the_label_on_t_r_the_block_is_singular(monkeypatch: Any) -> None:
    whole = unit._dormant_form

    def without(isothermal: bool) -> Any:
        assert isothermal
        return whole(False)

    case = _case("std.pfr isothermal")
    monkeypatch.setattr(unit, "_dormant_form", without)
    report = generator.Report()
    generator.judge(case, frozenset({"F1", "S"}), "Q", report)
    (failure,) = report.failures
    assert "zero_flow_form_missing(R, iso)" in failure
