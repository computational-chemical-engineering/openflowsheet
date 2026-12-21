"""PRISMA-WO2 part 2: an isotherm set bound in a substream's lock (registration
`docs/derivations/PrISMa-registration.md` §14.1 R1-0; assertions A22, A23).

`cubic.pr-v1` composed on ELEMENTAL-ref-v1 over l01's CO2 and N2 (D5-matched by their records'
InChIKeys) and the sorbent S1 (A24's record, matched by SHA) with an isotherm set built from
`benchmarks/prisma/reference.json`'s parameter sets (A8, EQ, NE). A22's M1-M8 compose the set each
state names (DECISION PRISMA-WO2-7)."""

from __future__ import annotations

import copy
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
for part in ("tests/f4", "tests/prisma"):
    sys.path.insert(0, str(ROOT / part))

from compose_support import (  # type: ignore[import-not-found]  # noqa: E402
    SUBSTREAM,
    indexed,
    lock_of,
    method,
    stack,
)
from test_isotherm_model import COMPONENTS, REFERENCE, STATES, TOL, _d_ln_f  # noqa: E402
from test_isotherm_records import PROVENANCE, _entry, _sorbent  # noqa: E402

from openflowsheet.compiled import EvaluationContext  # noqa: E402
from openflowsheet.material.point_eval import evaluate_state, extensive  # noqa: E402
from openflowsheet.methods.compose import CompositionRefusedError  # noqa: E402
from openflowsheet.methods.convention import ELEMENTAL, AnchorValue  # noqa: E402
from openflowsheet.methods.description import PhaseModel  # noqa: E402
from openflowsheet.methods.isotherm import AdsorbedMethod, R  # noqa: E402
from openflowsheet.methods.native import PR_KIJ, NativeProvider, compose_method  # noqa: E402
from openflowsheet.methods.phase_model import ln_fugacity  # noqa: E402
from openflowsheet.phase.labels import confined_components  # noqa: E402
from openflowsheet.records import identify  # noqa: E402
from openflowsheet.records.stack import StoreStack  # noqa: E402
from openflowsheet.registry.tokens import Coded  # noqa: E402

CUBIC: Final = "cubic.pr-v1"
L01: Final = "benchmarks/l01/components.yaml"
GASES: Final = ("CO2", "N2")
IDS: Final = (*GASES, "S1")
CONTEXT: Final = EvaluationContext("prisma-wo2", "0" * 64)
#: A22's one tolerance (relative).
A22_TOL: Final = 1e-12
#: S1's formation in `s:crystal` (A22).
FORMATION_H: Final = -1.0e6
FORMATION_S: Final = 200.0
#: The worst errors seen, by assertion (logged in docs/PRISMA_DECISIONS.md).
WORST: dict[str, float] = {}


class Project:
    """A store with l01's CO2 and N2, S1 and the sets registered as the tests need them."""

    def __init__(self) -> None:
        self.store: StoreStack = stack()
        rows = {row["id"]: row["sha256"] for row in indexed(L01) if row["id"] in GASES}
        self.gas = {g: rows[g] for g in GASES}

    def register(self, document: Mapping[str, Any]) -> str:
        outcome = identify(copy.deepcopy(dict(document)))
        assert outcome.errors == (), outcome.errors
        sha = self.store.register(outcome, principal="tester").record_sha256
        assert sha is not None
        return sha

    def match(self, key: str, s1: str) -> dict[str, str]:
        if key == "S1":
            return {"record": s1}
        return {"inchikey": self.store.record(self.gas[key])["identifiers"]["inchikey"]}

    def compose(self, s1: str, sets: list[str]) -> NativeProvider:
        components = [(g, self.gas[g]) for g in GASES] + [("S1", s1)]
        lock = lock_of(components, sets, [method(CUBIC)], self.store)
        provider = compose_method(method(CUBIC), lock, SUBSTREAM, convention=ELEMENTAL)
        assert isinstance(provider, NativeProvider)
        return provider


def sorbent(*, formation: bool = False, density: bool = True) -> dict[str, Any]:
    """A24's S1, optionally with A22's formation in `s:crystal` or without `solid_density`."""
    document = _sorbent()
    if formation:
        document["formation"] = [
            {
                "phase": "s:crystal",
                "h": _quantity(FORMATION_H, "molar_enthalpy", "J/mol"),
                "s": _quantity(FORMATION_S, "molar_entropy", "J/(mol K)"),
            }
        ]
    if not density:
        document["entries"] = [e for e in document["entries"] if e["property"] != "solid_density"]
    return document


def _quantity(value: float, kind: str, unit: str) -> dict[str, Any]:
    return {"value": value, "unit": unit, "kind": kind, "provenance": PROVENANCE}


def isotherm_set(
    project: Project, name: str, s1: str, *, set_id: str | None = None, extra: Any = ()
) -> dict[str, Any]:
    """Registration 3.1's set `name` as a record over S1 and its adsorbates."""
    ref = REFERENCE["parameter_sets"][name]
    entries = [_entry("isotherm_t_ref", float(ref["T_ref"]), "temperature", "K", ["S1"])]
    for a, (q_sat, b_ref, heat) in ref["ads"].items():
        entries += [
            _entry("isotherm_q_sat", float(q_sat), "specific_amount", "mol/kg", ["S1", a]),
            _entry("isotherm_b_ref", float(b_ref), "reciprocal_pressure", "1/Pa", ["S1", a]),
            _entry("isotherm_q", float(heat), "molar_enthalpy", "J/mol", ["S1", a]),
        ]
    return {
        "record_format": "openflowsheet-record-v2",
        "record_type": "parameter_set",
        "type_version": "1.0.0",
        "id": set_id or name,
        "name": f"isotherm set {name}",
        "sources": {"s": {"version": "1"}},
        "components": [{"key": k, "match": project.match(k, s1)} for k in ("S1", *ref["ads"])],
        "entries": [*entries, *extra],
        "validity": {"T": [273.15, 473.15]},
        "synthetic": True,
    }


def kij_set(project: Project, s1: str, pair: tuple[str, str], value: float) -> dict[str, Any]:
    """A `cubic.pr_kij` set over `pair` (X08's form)."""
    return {
        "record_format": "openflowsheet-record-v2",
        "record_type": "parameter_set",
        "type_version": "1.0.0",
        "id": f"kij-{pair[0]}-{pair[1]}",
        "name": "k_ij",
        "sources": {"s": {"version": "1"}},
        "components": [{"key": k, "match": project.match(k, s1)} for k in pair],
        "entries": [_kij_entry(pair, value)],
        "synthetic": True,
    }


def _kij_entry(pair: tuple[str, str], value: float) -> dict[str, Any]:
    return _entry(PR_KIJ, value, "dimensionless", "1", list(pair))


@pytest.fixture
def project() -> Project:
    return Project()


def _record(name: str, error: float) -> float:
    WORST[name] = max(WORST.get(name, 0.0), error)
    return error


def _refusal(call: Any) -> Coded:
    with pytest.raises(CompositionRefusedError) as raised:
        call()
    return raised.value.coded


# -- A22 -------------------------------------------------------------------------------------


def test_a22_the_sorbent_is_anchored_at_datum_zero(project: Project) -> None:
    """A22: S1's anchor `s:crystal` at (0.0, 0.0) exactly; without formation its shifts are 0
    with the notice `entropy_datum(S1)`, with A22's formation they are that formation exactly."""
    s1 = project.register(sorbent())
    ne = project.register(isotherm_set(project, "NE", s1))
    description = project.compose(s1, [ne]).describe_method()
    assert description.anchors["S1"] == ("s:crystal", AnchorValue(0.0, 0.0))
    assert description.shifts["S1"] == 0.0
    assert description.entropy_shifts["S1"] == 0.0
    assert Coded("entropy_datum", {"component": "S1"}) in description.notices
    formed = project.register(sorbent(formation=True))
    ne_formed = project.register(isotherm_set(project, "NE", formed))
    shifted = project.compose(formed, [ne_formed]).describe_method()
    assert shifted.anchors["S1"] == ("s:crystal", AnchorValue(0.0, 0.0))
    assert shifted.shifts["S1"] == FORMATION_H
    assert shifted.entropy_shifts["S1"] == FORMATION_S
    assert Coded("entropy_datum", {"component": "S1"}) not in shifted.notices


@pytest.mark.parametrize("state", [f"M{i}" for i in range(1, 9)])
def test_a22_the_formation_enters_the_slot_once(project: Project, state: str) -> None:
    """A22: at M1-M8 the slot's shifted H with S1's formation minus H without it is
    n_S·Δf h° within 1e-12 relative (the formation counted once, through the shifts)."""
    (case,) = [s for s in REFERENCE["phase_model_states"] if s["id"] == state]
    found = []
    for formation in (False, True):
        s1 = project.register(sorbent(formation=formation))
        provider = project.compose(s1, [project.register(isotherm_set(project, case["set"], s1))])
        phase = f"SOLID(model={case['set']})"
        n = tuple(float(case["n"].get("S" if c == "S1" else c, 0.0)) for c in IDS)
        t, p = float(case["T"]), float(case["P"])
        result = evaluate_state(provider, phase, n, t, p, ("h",), CONTEXT)
        assert not isinstance(result, str), result
        found.append(extensive(provider, "h", result, n)[0])
    expected = float(case["n"]["S"]) * FORMATION_H
    error = abs((found[1] - found[0]) - expected) / abs(expected)
    WORST["A22"] = max(WORST.get("A22", 0.0), error)
    assert error <= A22_TOL, (state, found, expected)


# -- A23 -------------------------------------------------------------------------------------


def test_a23_the_partition(project: Project) -> None:
    """A23: components in substream order with S1; FLUID over {CO2, N2} and SOLID(model=NE)
    over the set's support; S1 the one confined component; T's box the fluid records'
    `ideal_gas_cp` box, the set's validity held by the model."""
    s1 = project.register(sorbent())
    ne = project.register(isotherm_set(project, "NE", s1))
    provider = project.compose(s1, [ne])
    capabilities, description = provider.describe(), provider.describe_method()
    assert capabilities.components == IDS
    assert description.phase_models == (
        PhaseModel("FLUID", GASES),
        PhaseModel("SOLID(model=NE)", IDS),
    )
    assert confined_components(description) == ("S1",)
    boxes = [
        tuple(e["validity"]["T"])
        for g in GASES
        for e in project.store.record(project.gas[g])["entries"]
        if e["property"] == "ideal_gas_cp"
    ]
    box = (max(float(b[0]) for b in boxes), min(float(b[1]) for b in boxes))
    assert capabilities.domain["T"] == box
    assert isinstance(provider.face, AdsorbedMethod)
    (model,) = provider.face.isotherms
    assert model.parameters.validity == (273.15, 473.15)


def test_a23_a_kij_set_beside_the_isotherm_set_is_read(project: Project) -> None:
    """A23: a `cubic.pr_kij` CO2-N2 set beside NE is read: the FLUID slot equals, bit for bit,
    the composition over {CO2, N2} alone with that set, and differs from the one without it."""
    s1 = project.register(sorbent())
    ne = project.register(isotherm_set(project, "NE", s1))
    kij = project.register(kij_set(project, s1, GASES, 0.1))
    with_kij, without = project.compose(s1, [ne, kij]), project.compose(s1, [ne])
    gas = [(g, project.gas[g]) for g in GASES]
    alone_lock = lock_of(gas, [kij], [method(CUBIC)], project.store)
    alone = compose_method(method(CUBIC), alone_lock, SUBSTREAM, convention=ELEMENTAL)
    assert isinstance(alone, NativeProvider)
    t, p = np.array([310.15]), np.array([101325.0])
    n = np.array([[1.0, 4.0, 16.0]])
    got = with_kij.face.evaluate("FLUID", t, p, n).ln_phi.value[..., :2]
    assert got.tobytes() == alone.face.evaluate("FLUID", t, p, n[:, :2]).ln_phi.value.tobytes()
    assert got.tobytes() != without.face.evaluate("FLUID", t, p, n).ln_phi.value[..., :2].tobytes()


def test_a23_refusals(project: Project) -> None:
    """A23: `records_not_delegable` for a k_ij entry inside the isotherm set, a k_ij entry on S1
    and S1 without `solid_density`; two isotherm sets are `construct_unavailable`."""
    refused = Coded("records_not_delegable", {"method": CUBIC, "substream": SUBSTREAM})
    s1 = project.register(sorbent())
    inside = isotherm_set(project, "NE", s1, extra=[_kij_entry(GASES, 0.1)])
    assert _refusal(lambda: project.compose(s1, [project.register(inside)])) == refused
    ne = project.register(isotherm_set(project, "NE", s1))
    on_s1 = project.register(kij_set(project, s1, ("S1", "CO2"), 0.1))
    assert _refusal(lambda: project.compose(s1, [ne, on_s1])) == refused
    bare = project.register(sorbent(density=False))
    ne_bare = project.register(isotherm_set(project, "NE", bare))
    assert _refusal(lambda: project.compose(bare, [ne_bare])) == refused
    second = project.register(isotherm_set(project, "NE", s1, set_id="NE2"))
    assert _refusal(lambda: project.compose(s1, [ne, second])) == Coded(
        "construct_unavailable",
        {"construct": f"isotherm_set:several:{SUBSTREAM}", "foundation": "design-lane"},
    )


def test_s1_a_mixed_isotherm_set_is_refused_where_it_does_not_bind(project: Project) -> None:
    """Review S1 (registration 14.1 "`_kij`"): an isotherm set with a `cubic.pr_kij` entry is
    `records_not_delegable` on every substream it reaches, bound or not: on the gas-only
    substream {CO2, N2} it reaches by its adsorbate keys, its k_ij is not dropped in silence."""
    refused = Coded("records_not_delegable", {"method": CUBIC, "substream": SUBSTREAM})
    s1 = project.register(sorbent())
    mixed = project.register(isotherm_set(project, "NE", s1, extra=[_kij_entry(GASES, 0.1)]))
    everything = [*((g, project.gas[g]) for g in GASES), ("S1", s1)]
    # the method on the gas-only substream; S1 in a second substream the set's sorbent key reaches
    split = {SUBSTREAM: list(GASES), "sorbent": ["S1"]}

    def gas_only(sets: list[str]) -> Any:
        lock = lock_of(everything, sets, [method(CUBIC)], project.store, substreams=split)
        return compose_method(method(CUBIC), lock, SUBSTREAM, convention=ELEMENTAL)

    assert _refusal(lambda: gas_only([mixed])) == refused
    assert _refusal(lambda: project.compose(s1, [mixed])) == refused
    # control: the set without the k_ij entry is passed over there (DECISION PRISMA-WO2-6)
    assert isinstance(gas_only([project.register(isotherm_set(project, "NE", s1))]), NativeProvider)


def test_n3_a_bound_set_with_no_adsorbate_in_the_substream_says_so(project: Project) -> None:
    """Review N3 (registration 14.1 "Binding."): a substream holding the sorbent and none of the
    set's adsorbates is `records_not_delegable`; its cause names that, not an empty
    `IsothermParameters` ("one q_sat, b_ref, Q and M per adsorbate")."""
    s1 = project.register(sorbent())
    ne = project.register(isotherm_set(project, "NE", s1))
    everything = [*((g, project.gas[g]) for g in GASES), ("S1", s1)]
    split = {SUBSTREAM: ["S1"], "gas": list(GASES)}
    lock = lock_of(everything, [ne], [method(CUBIC)], project.store, substreams=split)
    with pytest.raises(CompositionRefusedError) as raised:
        compose_method(method(CUBIC), lock, SUBSTREAM, convention=ELEMENTAL)
    refused = Coded("records_not_delegable", {"method": CUBIC, "substream": SUBSTREAM})
    assert raised.value.coded == refused
    assert (
        str(raised.value.__cause__)
        == "parameter set NE: the substream holds none of its adsorbates"
    )


# -- S2: the composed route's values ---------------------------------------------------------


def _composed_slot(project: Project, state: str) -> tuple[Any, Any, Any, Any]:
    """The slot of the set state `state` names, through `project.compose` (registration 3.3)."""
    case = STATES[state]
    s1 = project.register(sorbent())
    provider = project.compose(s1, [project.register(isotherm_set(project, case["set"], s1))])
    n = np.array([[float(case["n"].get(c, 0.0)) for c in COMPONENTS]])
    p = np.array([float(case["P"])])
    phase = f"SOLID(model={case['set']})"
    return provider, provider.face.evaluate(phase, np.array([float(case["T"])]), p, n), n, p


@pytest.mark.parametrize("state", [f"M{i}" for i in range(4, 9)])
def test_s2_a1_a2_through_the_composition(project: Project, state: str) -> None:
    """Review S2: A1 and A2 at M4-M8 through `project.compose` (the records, `isotherm_parameters`
    and `_IsothermSet`; ln f and its derivatives do not depend on h_ig, so l01's gas changes
    nothing): ln f within 1e-11, ∂ln f within 1e-9 of the generator's values. A permutation
    of q_sat, b_ref or Q between the adsorbates fails it."""
    case = STATES[state]
    _, values, n, p = _composed_slot(project, state)
    ln_f = ln_fugacity(values, p, n)[0, 0]
    d_n, d_t, d_p = _d_ln_f(values, n, p)
    t = float(case["T"])
    for k, c in enumerate(COMPONENTS):
        error = abs(ln_f[k] - case["ln_f"][c])
        assert _record("S2 A1 ln f abs", error) <= TOL["ln_f_abs"], (state, c, ln_f[k])
        assert (
            _record("S2 A2 T abs", abs(d_t[k] - case["d_ln_f_d_T"][c]) * t) <= TOL["deriv_row_rel"]
        )
        assert (
            _record("S2 A2 P abs", abs(d_p[k] - case["d_ln_f_d_P"][c]) * p[0])
            <= TOL["deriv_row_rel"]
        )
    for j, cj in enumerate(COMPONENTS):
        ref = case["d_ln_f_d_n"][cj]
        scale = max(abs(ref[c]) for c in COMPONENTS)
        error = max(abs(d_n[k, j] - ref[c]) for k, c in enumerate(COMPONENTS)) / scale
        assert _record("S2 A2 d/dn row-rel", error) <= TOL["deriv_row_rel"], (state, cj)


def test_s2_heat_capacity_and_density_through_the_composition(project: Project) -> None:
    """Review S2 (claim C11's form, A6's ρ): at M6 through `project.compose`, n_tot ∂h/∂T of the
    slot within 1e-9 relative of n_S·`solid_cp` (S1's record, 112.5 J/(mol K) per formula unit)
    plus Σ n_i c_p,i of l01's `ideal_gas_cp` polynomial (c_p/R = Σ b_k (T/1000 K)^k), and ρ
    within 1e-14 relative of (n_S M_S + Σ n_i M_i)/V with l01's M_i. `solid_cp` taken per kg
    (times M_s) fails the first, adsorbate masses out of line with the adsorbates the second."""
    case = STATES["M6"]
    _, values, n, _ = _composed_slot(project, "M6")
    t = float(case["T"])
    (solid_cp,) = [e["value"] for e in sorbent()["entries"] if e["property"] == "solid_cp"]
    assert solid_cp == 112.5
    heat, mass = n[0, 2] * solid_cp, n[0, 2] * float(sorbent()["molar_mass"]["value"])
    for k, g in enumerate(GASES):
        record = project.store.record(project.gas[g])
        (b,) = [e["coefficients"] for e in record["entries"] if e["property"] == "ideal_gas_cp"]
        heat += n[0, k] * R * sum(b[f"b{i}"] * (t / 1000.0) ** i for i in range(5))
        mass += n[0, k] * float(record["molar_mass"]["value"])
    got = n[0].sum() * float(values.h.d_t[0, 0])
    assert _record("S2 Cp rel", abs(got - heat) / heat) <= TOL["deriv_row_rel"], (got, heat)
    rho = mass / (n[0].sum() * float(values.v.value[0, 0]))
    error = abs(float(values.rho.value[0, 0]) - rho) / rho
    assert _record("S2 rho rel", error) <= 1e-14, (values.rho.value, rho)
