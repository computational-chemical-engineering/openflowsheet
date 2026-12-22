"""F4-WO4b (ADR 0063 D5): method boundaries, `material/boundary.py`. Each test is named by the
assertion it checks: Q1.A6 (material level: the v2-compiled run with two method sets is not
buildable today, see `docs/F4_DECISIONS.md` F4-WO4b), Q2.A5's boundary half, Q2.A9 (a) with its
mutation control, E-F4-6's `species_basis_incompatible` at the boundary, and the run's seam.

Synthetic methods m1, m2 and the pure ideal-gas method are test doubles of `AnchorEvaluator`."""

from __future__ import annotations

import struct
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from fractions import Fraction
from types import SimpleNamespace
from typing import Any, cast

import pytest
from compose_support import SUBSTREAM, indexed, legacy_lock, lock_of, method, stack
from material_support import PH, POLICY, TP, point

from openflowsheet.material.basis import Limitation, SpeciesBasis
from openflowsheet.material.boundary import (
    BoundaryRefusedError,
    BoundarySide,
    admit,
    admit_composed,
    convert,
    method_boundaries,
    method_set_shifts,
)
from openflowsheet.material.model import Composition, MaterialModel, OutputRequest
from openflowsheet.material.scales import energy_scales
from openflowsheet.methods.convention import (
    ELEMENTAL,
    T_STD,
    AnchorEvaluator,
    AnchorValue,
    ConventionRefusedError,
    shift_flow,
)
from openflowsheet.methods.native import compose_method, native_factory
from openflowsheet.verify.energy_check import StreamEnergy, UnitEnergy, energy_checks

M01 = "benchmarks/m01/components.yaml"
PRC1, CUBIC = "composed.pr-c1-v1", "cubic.pr-v1"
FLOW = OutputRequest(mixture=("enthalpy_flow",))


@dataclass(frozen=True)
class Synthetic:
    """A test-double method: native anchor values by (component, phase)."""

    method: str
    values: Mapping[tuple[str, str], AnchorValue | str] = field(default_factory=dict)
    native_convention: str = "TEST-ref-v1"
    provides_entropy: bool = False

    def phases(self, component: str) -> tuple[str, ...]:
        return tuple(p for c, p in self.values if c == component)

    def evaluate(self, component: str, phase: str) -> AnchorValue | str:
        return self.values[(component, phase)]


def bits(x: float) -> bytes:
    return struct.pack("<d", x)


def true_side(name: str, species: Sequence[str]) -> BoundarySide:
    return BoundarySide(name, SpeciesBasis.true_basis(species, [0] * len(species)))


# -- Q1.A6 method boundary (material level) -------------------------------------------------------


def _model(identifier: str, lock: Any) -> MaterialModel:
    descriptor = method(identifier)
    provider = compose_method(descriptor, lock, SUBSTREAM, convention=ELEMENTAL)
    composition = Composition(SUBSTREAM, descriptor.id, descriptor.version, provider)
    return MaterialModel(lock, [composition], energy_scales(POLICY))


def test_q1_a6_method_boundary_closes_with_no_boundary_term() -> None:
    """Producer `composed.pr-c1-v1` (VAPOR), consumer `cubic.pr-v1` (FLUID), both on
    ELEMENTAL-ref-v1 over `m01`'s five records. U1 (producer side) heats the feed 300 -> 450 K;
    the connection carries ĥ; U2 (consumer side) reads it by a PH point and heats it to 600 K.
    Each Ḣ is evaluated by its side's method; no row carries a boundary term."""
    rows = sorted(
        (r for r in indexed(M01) if r["record_type"] == "component"), key=lambda r: r["position"]
    )
    ids = tuple(r["id"] for r in rows)
    lock_b = lock_of([(r["id"], r["sha256"]) for r in rows], (), [method(CUBIC)], stack())
    a, b = _model(PRC1, legacy_lock(PRC1)), _model(CUBIC, lock_b)
    point(a, "a", TP, "VAPOR", 5, FLOW)
    point(b, "b", TP, "FLUID", 5, FLOW)
    point(b, "ph", PH, "FLUID", 5, FLOW)
    n, pressure = (0.3, 0.1, 0.05, 0.01, 0.2), 5.0e6
    mass = sum(m * x for m, x in zip(b._points["b"].masses, n, strict=True))
    (feed,) = a.evaluate("a", (*n, 300.0, pressure)).values
    (carried,) = a.evaluate("a", (*n, 450.0, pressure)).values
    h_hat = carried / mass
    solved = b.evaluate("ph", (*n, h_hat, pressure))
    (inlet_b,) = b.evaluate("b", (*n, solved.temperature, pressure)).values
    (product,) = b.evaluate("b", (*n, 600.0, pressure)).values
    duty_1, duty_2 = carried - feed, product - mass * h_hat  # each unit's row: Ḣ from ṁ ĥ
    units = [
        UnitEnergy(
            "U1",
            (StreamEnergy("feed", mass, feed),),
            (StreamEnergy("c", mass, carried),),
            (duty_1,),
        ),
        UnitEnergy(
            "U2",
            (StreamEnergy("c", mass, inlet_b),),
            (StreamEnergy("out", mass, product),),
            (duty_2,),
        ),
    ]
    checks = energy_checks(energy_scales(POLICY), units)
    assert [c.id for c in checks] == [
        "energy_balance.U1",
        "energy_balance.U2",
        "energy_balance.overall",
    ]
    assert all(c.result == "pass" for c in checks), [(c.id, c.value, c.tolerance) for c in checks]
    anchors = native_factory(method(CUBIC)).anchors(  # type: ignore[union-attr]
        native_factory(method(CUBIC)).parameters(  # type: ignore[union-attr]
            [(i, lock_b.record(s)) for i, s in lock_b.components(SUBSTREAM)], {}
        )
    )
    report = admit(
        "c",
        true_side(PRC1, ids),
        true_side(CUBIC, ids),
        cast("AnchorEvaluator", anchors),  # native anchors: `native_convention` None
        ELEMENTAL,
        [(i, lock_b.record(s)) for i, s in lock_b.components(SUBSTREAM)],
        definition="gas",
        substream=SUBSTREAM,
    ).with_jump(450.0, solved.temperature)
    assert report.conversion == tuple(tuple(int(g == s) for s in range(5)) for g in range(5))
    assert report.limitations == ()
    assert report.temperature_jump is not None
    assert report.temperature_jump != 0.0  # measured 2.27e-13 K: the two PR forms agree to R0
    assert abs(report.temperature_jump) <= 1e-9
    assert report.as_document()["temperature_jump"] == report.temperature_jump


# -- Q2.A5 boundary half ---------------------------------------------------------------------------


def test_q2_a5_pseudo_component_across_a_non_reacting_boundary_is_admitted() -> None:
    pseudo = {"id": "P", "anchor_phase": "ig", "formation": [], "transitions": []}
    consumer = Synthetic("test.consumer", {("P", "ig"): AnchorValue(321.5, None)})
    report = admit(
        "c",
        true_side("test.producer", ("P",)),
        true_side("test.consumer", ("P",)),
        consumer,
        ELEMENTAL,
        [("P", pseudo)],
        definition="d",
        substream="s",
    )
    assert report.conversion == ((1,),) and report.limitations == ()
    assert method_set_shifts([consumer], ELEMENTAL, [("P", pseudo)])["test.consumer"].enthalpy[
        "P"
    ] == pytest.approx(-321.5, abs=0.0)


# -- Q2.A9 (a) anchor stability -------------------------------------------------------------------

X = {
    "id": "X",
    "anchor_phase": "l",
    "formation": [{"phase": "l", "h": {"value": -1.0e5}, "s": {"value": 150.0}}],
    "transitions": [],
}
#: m1: liquid-only, h = 150.0 (T − T°) J/mol, so h(l; T°) = 0.0 exactly.
M1 = Synthetic("test.m1", {("X", "l"): AnchorValue(150.0 * (T_STD - T_STD), None)})
#: m2: a γ–φ method with an ideal-gas vapour (h_ig(T°) = 1234.5) and its own liquid.
M2 = Synthetic(
    "test.m2", {("X", "ig"): AnchorValue(1234.5, None), ("X", "l"): AnchorValue(-7.0, None)}
)
IDEAL_GAS = Synthetic("test.ig-only", {("X", "ig"): AnchorValue(0.0, None)})
SETS = ((M1,), (M1, M2), (M2, M1))
STATES = ((1.0, 310.0), (2.5, 298.15), (0.125, 420.0))


def _stored_h(sets: Sequence[Sequence[Synthetic]]) -> list[bytes]:
    """The {m1} flowsheet's stored ĥ (J/mol here) at each state under each method set: Ḣ by
    D4's application from m1's native flow and Δ_{m1,X}, then ĥ = Ḣ / n."""
    found = []
    for methods in sets:
        delta = method_set_shifts(methods, ELEMENTAL, [("X", X)])["test.m1"].enthalpy["X"]
        for amount, temperature in STATES:
            native = amount * (150.0 * (temperature - T_STD))
            found.append(bits(shift_flow(native, (amount,), (delta,)) / amount))
    return found


def test_q2_a9_a_anchor_stability() -> None:
    for methods in SETS:
        found = method_set_shifts(methods, ELEMENTAL, [("X", X)])
        assert found["test.m1"].anchors["X"] == "l"
        assert bits(found["test.m1"].enthalpy["X"]) == bits(-1.0e5)
    # m2 joins on a disjoint unit: every stored ĥ of the converged {m1} flowsheet is bitwise kept
    before = _stored_h([(M1,)])
    assert _stored_h([(M1, M2)]) == before and _stored_h([(M2, M1)]) == before
    with pytest.raises(ConventionRefusedError) as raised:
        method_set_shifts([IDEAL_GAS], ELEMENTAL, [("X", X)])
    assert raised.value.coded.code == "anchor_unavailable"
    assert dict(raised.value.coded.params) == {
        "method": "test.ig-only",
        "component": "X",
        "phase": "l",
    }


def former_anchor_rule(record: Mapping[str, Any], methods: Sequence[Any]) -> Mapping[str, Any]:
    """The method-set clause Amendment 2 removed (A1-b): `ig` when any method of the set
    evaluates c as an ideal gas, with Q2.R4's datum (the `l`-only formation data is not read)."""
    if any("ig" in m.phases(record["id"]) for m in methods):
        return {**record, "anchor_phase": "ig", "formation": []}
    return record


def test_q2_a9_a_mutation_control_fails_under_the_former_clause() -> None:
    assert (
        method_set_shifts([M1], ELEMENTAL, [("X", X)], former_anchor_rule)["test.m1"].anchors["X"]
        == "l"
    )
    for methods in SETS[1:]:
        with pytest.raises(ConventionRefusedError) as raised:
            method_set_shifts(methods, ELEMENTAL, [("X", X)], former_anchor_rule)
        coded = raised.value.coded
        assert (coded.code, coded.params["method"], coded.params["phase"]) == (
            "anchor_unavailable",
            "test.m1",
            "ig",
        )


# -- E-F4-6: refusals at the boundary -------------------------------------------------------------


def _salt_sides() -> tuple[BoundarySide, BoundarySide]:
    """Producer: NaCl(aq) speciated, groups Na, Cl, fast reaction NaCl = Na+ + Cl-; consumer:
    the true basis of Na+ and Cl- only, whose groups (Na+, Cl-) a NaCl-only stream cannot fill
    by an integer C when the producer's groups do not count the ions apart."""
    producer = SpeciesBasis(
        ("NaCl", "Na+", "Cl-"),
        ("salt",),
        ((1, 1, 0),),
        (0, 1, -1),
        ((Fraction(-1), Fraction(1), Fraction(1)),),
    )
    consumer = SpeciesBasis.true_basis(("Na+", "Cl-"), (1, -1))
    return BoundarySide("test.p", producer), BoundarySide("test.c", consumer)


def test_species_basis_incompatible_at_the_boundary() -> None:
    producer, consumer = _salt_sides()
    ions = Synthetic(
        "test.c", {("Na+", "aq"): AnchorValue(0.0, None), ("Cl-", "aq"): AnchorValue(0.0, None)}
    )
    records = [(c, {"id": c, "anchor_phase": "aq", "formation": []}) for c in ("Na+", "Cl-")]
    with pytest.raises(BoundaryRefusedError) as raised:
        admit(
            "c7", producer, consumer, ions, ELEMENTAL, records, definition="brine", substream="aq"
        )
    error = raised.value
    assert error.coded.code == "species_basis_incompatible"
    assert dict(error.coded.params) == {"definition": "brine", "substream": "aq"}
    assert error.pointer == "/connections/c7" and error.reason


def test_dropped_species_are_reported_and_b_prime_is_c_b() -> None:
    producer = SpeciesBasis.true_basis(("A", "B"), (0, 0))
    consumer = BoundarySide("test.c", SpeciesBasis.true_basis(("A",), (0,)))
    reacting = SpeciesBasis(
        ("A", "B"), ("A",), ((1, 2),), (0, 0), ((Fraction(2), Fraction(-1)),)
    )  # B = 2 A fast; the group counts A units
    side = BoundarySide("test.p", reacting, {"B": "SOLID(B)"})
    a_only = Synthetic("test.c", {("A", "ig"): AnchorValue(0.0, None)})
    records = [("A", {"id": "A", "anchor_phase": "ig", "formation": []})]
    report = admit("c", side, consumer, a_only, ELEMENTAL, records, definition="d", substream="s")
    assert report.limitations == (Limitation("solid_candidate_dropped", "SOLID(B)"),)
    assert report.conversion == ((1,),)
    assert bits(convert(report.conversion, (0.75,))[0]) == bits(0.75)
    with pytest.raises(BoundaryRefusedError) as raised:  # no Π for B without the reaction
        admit(
            "c",
            BoundarySide("test.p", producer),
            consumer,
            a_only,
            ELEMENTAL,
            records,
            definition="d",
            substream="s",
        )
    assert raised.value.coded.code == "species_basis_incompatible"


def test_anchor_unavailable_and_convention_mismatch_carry_the_pointer() -> None:
    side = true_side("test.m", ("X",))
    with pytest.raises(BoundaryRefusedError) as raised:
        admit("c", side, side, IDEAL_GAS, ELEMENTAL, [("X", X)], definition="d", substream="s")
    assert raised.value.coded.code == "anchor_unavailable"
    assert raised.value.pointer == "/connections/c"
    with pytest.raises(BoundaryRefusedError) as raised:
        admit("c", side, side, M1, "OTHER-ref-v1", [("X", X)], definition="d", substream="s")
    assert raised.value.coded.code == "convention_mismatch"


# -- the run's seam -------------------------------------------------------------------------------


def _binding(instance: str, ports: Mapping[str, Sequence[str]], method_set: str) -> Any:
    return SimpleNamespace(
        instance=instance,
        ports={p: tuple(SimpleNamespace(connection=c) for c in cs) for p, cs in ports.items()},
        method_sets={"main": method_set},
    )


def test_the_seam_pairs_endpoint_sides() -> None:
    same = [_binding("U1", {"out": ["c1"]}, "s1"), _binding("U2", {"in": ["c1"]}, "s1")]
    assert method_boundaries(same) == ()
    mixed = [
        _binding("U1", {"in": ["c0"], "out": ["c1"]}, "s1"),
        _binding("U2", {"in": ["c1"], "out": ["c2"]}, "s2"),
        _binding("U3", {"in": ["c2"]}, "s2"),
    ]
    assert method_boundaries(mixed) == ("c1",)


# -- F4-BND WO-B item 1: `BoundaryReport.identity`, `admit_composed` ----------------------------


def _m01_sides() -> tuple[tuple[str, ...], Any, list[tuple[str, Any]]]:
    """`m01`'s component ids, `cubic.pr-v1`'s native anchors and its (id, record) list."""
    rows = sorted(
        (r for r in indexed(M01) if r["record_type"] == "component"), key=lambda r: r["position"]
    )
    lock = lock_of([(r["id"], r["sha256"]) for r in rows], (), [method(CUBIC)], stack())
    records = [(i, lock.record(s)) for i, s in lock.components(SUBSTREAM)]
    factory = native_factory(method(CUBIC))
    anchors = factory.anchors(factory.parameters(records, {}))  # type: ignore[union-attr]
    return tuple(r["id"] for r in rows), anchors, records


def test_wo_b_1_identity_and_admit_composed() -> None:
    """True on `m01`'s true sides (Q1.A6's material-level case, where `admit_composed` with the
    bridges `admit` found returns `admit`'s report); false on the salt sides read the admitted
    way round (ions -> salt: C is 1 x 2, DECISION F4-WO4d-1) and on the dropped-species sides
    (C = ((1,),) but a limitation)."""
    ids, anchors, records = _m01_sides()
    sides = (true_side(PRC1, ids), true_side(CUBIC, ids))
    report = admit(
        "c",
        *sides,
        cast("AnchorEvaluator", anchors),
        ELEMENTAL,
        records,
        definition="gas",
        substream=SUBSTREAM,
    )
    composed = admit_composed("c", *sides, report.bridges, definition="gas", substream=SUBSTREAM)
    assert composed == report
    assert report.identity
    salt, ions = _salt_sides()
    swapped = admit_composed("c7", ions, salt, (), definition="brine", substream="aq")
    assert swapped.conversion == ((1, 0),) and swapped.limitations == ()
    assert not swapped.identity
    reacting = SpeciesBasis(("A", "B"), ("A",), ((1, 2),), (0, 0), ((Fraction(2), Fraction(-1)),))
    dropped = admit_composed(
        "c",
        BoundarySide("test.p", reacting, {"B": "SOLID(B)"}),
        BoundarySide("test.c", SpeciesBasis.true_basis(("A",), (0,))),
        (),
        definition="d",
        substream="s",
    )
    assert dropped.conversion == ((1,),) and dropped.limitations
    assert not dropped.identity
    assert dropped.as_notice().code == "method_boundary_unevaluated"
    assert dict(dropped.with_unevaluated("zero_flow").as_notice().params)["reason"] == "zero_flow"
