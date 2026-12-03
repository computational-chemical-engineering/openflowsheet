"""F4-WO3 (ADR 0063 D4): convention, anchors, bridges and shifts. Each test is named by the
assertion it checks (foundation rulings Q2.A1-A9, A11, A12 (a), (d), (e); E-F4-3, the PR-C1 half;
E-F4-6's `anchor_unavailable`, `anchor_undetermined`, `convention_mismatch`).

Records used (logged in `docs/F4_DECISIONS.md`): the composed IAPWS-95 method on `s05`'s H2O (D2
as amended, ADR 0063 Amendment SL-09), its formation-data path on `s05`'s water given `l01`'s
`formation` (`compose_support.water_with_formation`), PR-C1 on `m01`,
CoolProp on `s07`, `s05`'s and `s10`'s H2O records read directly. Synthetic methods are test
doubles of the `AnchorEvaluator` protocol with closed forms; synthetic records are plain mappings.
Expectations of Q2.A11 (a) and Q2.A8's δ: `docs/derivations/scripts/f4_convention_reference.json`.
"""

from __future__ import annotations

import importlib
import itertools
import json
import math
import struct
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from compose_support import (
    SUBSTREAM,
    indexed,
    legacy_lock,
    lock_of,
    method,
    stack,
    water_with_formation,
)
from s07_coolprop_support import require_coolprop

from openflowsheet.compiled import EvaluationContext
from openflowsheet.material.point_eval import extensive
from openflowsheet.material.state import EvaluationState
from openflowsheet.messages.catalogue import CATALOGUE
from openflowsheet.methods.compose import ComposedProvider, CompositionRefusedError, compose
from openflowsheet.methods.convention import (
    ELEMENTAL,
    P_STD,
    T_STD,
    AnchorValue,
    ConventionRefusedError,
    Shifts,
    bridge_delta,
    cause_of,
    check_reaction,
    shift_derivatives,
    shift_flow,
    shifts,
)
from openflowsheet.methods.legacy_adapters import DelegateAnchors
from openflowsheet.methods.legacy_adapters import iapws95 as iapws_adapter
from openflowsheet.records.normalize import derive_anchor
from openflowsheet.revision_v2.validate import CONVENTION_ELEMENTAL
from openflowsheet.thermo import FlashRequest, Phase, PropertyRequest, StreamState
from openflowsheet.thermo import syn001 as syn
from openflowsheet.thermo.coolprop_heos import CoolPropHeosProvider
from openflowsheet.thermo.iapws95 import Iapws95Provider, R, phi_jet
from openflowsheet.thermo.pr_c1 import PrC1Provider, h_ig

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))  # collection order must not decide this import

import corpus_identity  # noqa: E402

pytestmark = pytest.mark.filterwarnings("ignore::DeprecationWarning")

REFERENCE = json.loads(
    (ROOT / "docs/derivations/scripts/f4_convention_reference.json").read_text(encoding="utf-8")
)
IAPWS, PRC1, COOLPROP = "composed.iapws95-v1", "composed.pr-c1-v1", "composed.coolprop-heos-v1"
CONTEXT = EvaluationContext("f4-wo3", "0" * 64)
H2O_S10_DF_H = -241824.62162536496  # benchmarks/s10/records.yaml, Q2.A2 (ii)


# -- helpers --------------------------------------------------------------------------------------


def ulp2(x: float) -> float:
    return 2.0 * math.ulp(abs(x))


def rel(a: float, b: float) -> float:
    return abs(a - b) / abs(b)


def ref(key: str) -> float:
    return float(REFERENCE[key])


def elemental(identifier: str, lock: Any = None) -> ComposedProvider:
    return compose(
        method(identifier), lock or legacy_lock(identifier), SUBSTREAM, convention=ELEMENTAL
    )


def refusal(identifier: str, lock: Any = None, convention: str = ELEMENTAL) -> Any:
    with pytest.raises(CompositionRefusedError) as raised:
        compose(
            method(identifier), lock or legacy_lock(identifier), SUBSTREAM, convention=convention
        )
    return raised.value.coded


def legacy_record(path: str, ident: str) -> Mapping[str, Any]:
    (row,) = [r for r in indexed(path) if r["record_type"] == "component" and r["id"] == ident]
    record: Mapping[str, Any] = stack().record(row["sha256"])
    return record


def fluid_lock(ident: str) -> Any:
    row = next(r for r in indexed("benchmarks/s07/components.yaml") if r["id"] == ident)
    return lock_of([(ident, row["sha256"])], (), [method(COOLPROP)], stack())


def pure(provider: Any, component: str, phase: Phase, names: tuple[str, ...]) -> Any:
    components = provider.describe().components
    n = tuple(1.0 if c == component else 0.0 for c in components)
    return provider.evaluate_phase(
        PropertyRequest(StreamState(n, T_STD, P_STD), phase, names, ()), CONTEXT
    )


def q(value: float | None) -> dict[str, float] | None:
    return None if value is None else {"value": value}


def record(
    ident: str,
    anchor: str | None,
    formation: Sequence[tuple[str, float, float | None]] = (),
    transitions: Sequence[tuple[str, str, float, float | None]] = (),
    basis: str = "mol",
) -> dict[str, Any]:
    """A synthetic record: only the fields the convention reads."""
    return {
        "id": ident,
        "anchor_phase": anchor,
        "amount_basis": basis,
        "formation": [{"phase": p, "h": q(h), "s": q(s)} for p, h, s in formation],
        "transitions": [{"from": a, "to": b, "h": q(h), "s": q(s)} for a, b, h, s in transitions],
    }


@dataclass(frozen=True)
class Synthetic:
    """A test-double method: native anchor values by (component, phase)."""

    method: str
    values: Mapping[tuple[str, str], AnchorValue | str] = field(default_factory=dict)
    native_convention: str = "TEST-ref-v1"
    provides_entropy: bool = True

    def phases(self, component: str) -> tuple[str, ...]:
        return tuple(p for c, p in self.values if c == component)

    def evaluate(self, component: str, phase: str) -> AnchorValue | str:
        return self.values[(component, phase)]


def refused(evaluator: Any, components: Any, convention: str = ELEMENTAL) -> Any:
    with pytest.raises(ConventionRefusedError) as raised:
        shifts(evaluator, convention, components)
    return raised.value.coded


def h_shifted(constants: Shifts, component: str) -> float:
    return constants.native[component][1].h + constants.enthalpy[component]


def s_shifted(constants: Shifts, component: str) -> float:
    value = constants.native[component][1].s
    assert value is not None
    return value + constants.entropy[component]


def described(provider: ComposedProvider) -> Shifts:
    """The composition's constants as `methods.convention.Shifts`."""
    d = provider.describe_method()
    return Shifts(
        d.convention,
        d.shifts,
        d.entropy_shifts,
        {},
        d.anchors,
        d.bridges,
        d.notices,
        d.entropy_refused,
    )


def iapws_anchors() -> DelegateAnchors:
    return DelegateAnchors(
        "composed.iapws95-v1",
        "IAPWS95-ref-v1",
        True,
        Iapws95Provider(),
        iapws_adapter.DELEGATE.ideal_gas,
        CONTEXT,
    )


def test_the_elemental_name_is_the_revision_schemas() -> None:
    assert ELEMENTAL == CONVENTION_ELEMENTAL
    assert struct.pack("<d", T_STD) == struct.pack("<d", float("298.15"))
    assert float(REFERENCE["T0"]) == T_STD


# -- Q2.A1 shift identity, at the re-composition set's solver-side states -------------------------

RUNS = [
    ("m02", "C1-FLASH-F1-M02-v1", PRC1, PrC1Provider),
    ("s11-th", "TH-C1", IAPWS, Iapws95Provider),
    ("s11-th", "TH-C2", COOLPROP, CoolPropHeosProvider),
]


@pytest.mark.parametrize(
    ("run_set", "name", "identifier", "legacy"), RUNS, ids=[r[1] for r in RUNS]
)
def test_q2_a1_shift_identity(
    run_set: str,
    name: str,
    identifier: str,
    legacy: type,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    if legacy is CoolPropHeosProvider:
        require_coolprop()  # the coolprop extra (S07 spec §17.4); CI installs it on Linux only
    recorded: list[Any] = []
    original = legacy.evaluate_phase  # type: ignore[attr-defined]

    def recording(self: Any, request: Any, context: Any) -> Any:
        recorded.append(request)
        return original(self, request, context)

    monkeypatch.setattr(legacy, "evaluate_phase", recording)
    with corpus_identity.pinned_threads():
        corpus_identity.solve(run_set, name, tmp_path / "bundle")
    monkeypatch.undo()
    provider = elemental(identifier)  # TH-C2 is R134a, the legacy lock's fluid
    components = provider.describe().components
    deltas = provider.describe_method().shifts
    order = [deltas[c] for c in components]
    checked = 0
    for request in recorded:
        inputs = ("T", "P", *(f"n_{c}" for c in components))
        ask = replace(
            request,
            state=EvaluationState.from_stream_state(request.state),
            properties=("h",),
            derivatives=inputs,
        )
        result = provider.evaluate_phase(ask, CONTEXT)
        if result.status != "ok":
            continue
        state = request.state
        total = state.total_flow
        h, dh = result.values["h"], result.derivatives["h"]
        native = total * h
        shifted = shift_flow(native, state.n, order)
        exact = Fraction(shifted) - Fraction(native)
        expected = sum(
            (Fraction(n) * Fraction(d) for n, d in zip(state.n, order, strict=True)), Fraction(0)
        )
        assert abs(exact - expected) <= 4 * Fraction(math.ulp(max(abs(shifted), abs(native))))
        native_d = {"T": total * dh["T"], "P": total * dh["P"]}
        native_d |= {f"n_{c}": h + total * dh[f"n_{c}"] for c in components}
        moved = shift_derivatives(native_d, deltas)
        for key in ("T", "P"):
            assert struct.pack("<d", moved[key]) == struct.pack("<d", native_d[key])
        for c in components:
            got = Fraction(moved[f"n_{c}"]) - Fraction(native_d[f"n_{c}"])
            assert abs(got - Fraction(deltas[c])) <= Fraction(ulp2(moved[f"n_{c}"]))
        _production_is_the_helpers(provider, result, state.n, deltas)
        checked += 1
    print(f"Q2.A1 {name} ({identifier}): {checked} states checked")
    assert checked >= 1


# -- Q2.A2 anchor identity ------------------------------------------------------------------------


def _identity(terms: Sequence[tuple[float, float, float, float]], expected: float) -> None:
    """terms: (ν, h_shifted(T°), Δf h°, h^m(anchor))."""
    total = math.fsum(nu * h for nu, h, _, _ in terms)
    bound = 1e-12 * math.fsum(abs(nu) * max(abs(f), abs(m), 1.0) for nu, _, f, m in terms)
    assert abs(total - expected) <= bound, (total, expected, bound)


def test_q2_a2_anchor_identity() -> None:
    # (i) N2 + 3 H2 -> 2 NH3 on the composed PR-C1 method.
    pr = described(elemental(PRC1))
    nu = {"N2": -1.0, "H2": -3.0, "NH3": 2.0}
    m01 = {c: legacy_record("benchmarks/m01/components.yaml", c) for c in nu}
    _identity(
        [
            (v, h_shifted(pr, c), float(m01[c]["formation"][0]["h"]["value"]), pr.native[c][1].h)
            for c, v in nu.items()
        ],
        -91116.0,
    )
    # (ii) H2 + 1/2 O2 -> H2O(g) across two methods: H2 on PR-C1, H2O's s10 record on a test-only
    # ideal-gas method (composed.wilson-ig-v2 is refused at T°, DECISION F4-WO3-3), O2 0.
    water = legacy_record("benchmarks/s10/records.yaml", "H2O")
    gas = shifts(
        Synthetic("test.ig", {("H2O", "ig"): AnchorValue(9904.0, None)}),
        ELEMENTAL,
        [("H2O", water)],
    )
    _identity(
        [
            (-1.0, h_shifted(pr, "H2"), 0.0, pr.native["H2"][1].h),
            (-0.5, 0.0, 0.0, 0.0),
            (1.0, h_shifted(gas, "H2O"), H2O_S10_DF_H, 9904.0),
        ],
        H2O_S10_DF_H,
    )
    # (iii) a thermoneutral A -> B, both Δf h° = 0 in anchor l: only the absolute bound.
    m = Synthetic(
        "test.l", {("A", "l"): AnchorValue(-1234.5, None), ("B", "l"): AnchorValue(777.25, None)}
    )
    both = shifts(
        m,
        ELEMENTAL,
        [("A", record("A", "l", [("l", 0.0, None)])), ("B", record("B", "l", [("l", 0.0, None)]))],
    )
    _identity(
        [(-1.0, h_shifted(both, "A"), 0.0, -1234.5), (1.0, h_shifted(both, "B"), 0.0, 777.25)], 0.0
    )


# -- Q2.A3 elements -------------------------------------------------------------------------------


def test_q2_a3_elements() -> None:
    pr = described(elemental(PRC1))
    for element in ("H2", "N2", "Ar"):
        assert abs(h_shifted(pr, element)) <= ulp2(pr.native[element][1].h)
    for compound in ("NH3", "CH4"):
        assert abs(h_shifted(pr, compound)) >= 1000.0


# -- Q2.A4 electroneutral invariance --------------------------------------------------------------


def test_q2_a4_electroneutral_invariance() -> None:
    lam = 1.0e4
    m = Synthetic(
        "test.aq",
        {
            ("Na+", "aq"): AnchorValue(-1500.0, None),
            ("Cl-", "aq"): AnchorValue(2750.5, None),
            ("W", "l"): AnchorValue(-40.0, None),
        },
    )
    charge = {"Na+": 1, "Cl-": -1, "W": 0}
    base = {"Na+": -240340.0, "Cl-": -167080.0, "W": -285830.0}
    anchor = {"Na+": "aq", "Cl-": "aq", "W": "l"}

    def constants(offset: float) -> Shifts:
        return shifts(
            m,
            ELEMENTAL,
            [
                (c, record(c, anchor[c], [(anchor[c], base[c] + offset * charge[c], None)]))
                for c in base
            ],
        )

    plain, moved = constants(0.0), constants(lam)
    partial = {"Na+": -1600.25, "Cl-": 2700.0, "W": -50.0}  # native partial molar h
    for n in ((2.0, 2.0, 55.5), (0.25, 0.25, 0.0), (1e-3, 1e-3, 10.0)):
        native = math.fsum(ni * partial[c] for ni, c in zip(n, base, strict=True))
        flows = [shift_flow(native, n, [k.enthalpy[c] for c in base]) for k in (plain, moved)]
        bound = (
            4
            * 2.0**-52
            * math.fsum(
                ni * (abs(partial[c] + plain.enthalpy[c]) + abs(lam * charge[c]))
                for ni, c in zip(n, base, strict=True)
            )
        )
        assert abs(flows[1] - flows[0]) <= bound
    for c in ("Na+", "Cl-"):
        change = (partial[c] + moved.enthalpy[c]) - (partial[c] + plain.enthalpy[c])
        assert abs(change - lam * charge[c]) <= ulp2(partial[c] + moved.enthalpy[c])


# -- Q2.A5 component datum ------------------------------------------------------------------------


def test_q2_a5_component_datum() -> None:
    pseudo = record("P", "ig")
    for value in (12345.678, -98.5):
        k = shifts(
            Synthetic("test.m", {("P", "ig"): AnchorValue(value, None)}), ELEMENTAL, [("P", pseudo)]
        )
        assert abs(h_shifted(k, "P")) <= ulp2(value)
    records = {"P": pseudo, "X": record("X", "ig", [("ig", -1.0e5, None)])}
    with pytest.raises(ConventionRefusedError) as raised:
        check_reaction(records, {"X": -1.0, "P": 1.0}, "h")
    assert raised.value.coded.code == "component_not_reaction_consistent"
    assert raised.value.coded.params["component"] == "P"
    check_reaction(records, {"X": -1.0, "P": 0.0}, "h")  # an inert is admitted


# -- Q2.A6 entropy --------------------------------------------------------------------------------


def test_q2_a6_entropy() -> None:
    data = {"A": (-1.0e5, 200.0), "B": (-1.2e5, 250.0), "C": (-2.4e5, 310.5)}
    m = Synthetic(
        "test.s", {(c, "ig"): AnchorValue(100.0 * i, 30.0 + i) for i, c in enumerate(data)}
    )
    k = shifts(m, ELEMENTAL, [(c, record(c, "ig", [("ig", h, s)])) for c, (h, s) in data.items()])
    nu = {"A": -1.0, "B": -1.0, "C": 1.0}
    total = math.fsum(v * s_shifted(k, c) for c, v in nu.items())
    expected = math.fsum(v * data[c][1] for c, v in nu.items())
    assert abs(total - expected) <= 1e-12 * math.fsum(
        abs(v) * max(abs(data[c][1]), 1.0) for c, v in nu.items()
    )
    assert k.notices == ()


def _production_is_the_helpers(
    provider: ComposedProvider, result: Any, n: Sequence[float], deltas: Mapping[str, float]
) -> None:
    """F-3: `MaterialModel`'s extensive values (`material.model._extensive`, the solver's path)
    are bitwise `shift_flow` and `shift_derivatives` on its sequential n_tot."""
    components = provider.describe().components
    total = 0.0
    for amount in n:
        total += amount
    h, dh = result.values["h"], result.derivatives["h"]
    native_d = {"T": total * dh["T"], "P": total * dh["P"]}
    native_d |= {f"n_{c}": h + total * dh[f"n_{c}"] for c in components}
    moved = shift_derivatives(native_d, deltas)
    expected = (
        shift_flow(total * h, n, [deltas[c] for c in components]),
        moved["T"],
        moved["P"],
        tuple(moved[f"n_{c}"] for c in components),
    )
    got = extensive(provider, "h", result, tuple(n))
    assert struct.pack(f"<{3 + len(components)}d", *got[:3], *got[3]) == struct.pack(
        f"<{3 + len(components)}d", *expected[:3], *expected[3]
    )


# -- Q2.A7 zero flow ------------------------------------------------------------------------------


@pytest.mark.parametrize("identifier", [PRC1, IAPWS])
def test_q2_a7_zero_flow(identifier: str) -> None:
    provider = elemental(identifier)
    deltas = [provider.describe_method().shifts[c] for c in provider.describe().components]
    for sign in (1.0, -1.0):
        zeros = tuple(0.0 for _ in deltas)
        flow = shift_flow(0.0 * sign * -1234.5, zeros, deltas)
        assert struct.pack("<d", flow) == struct.pack("<d", +0.0)
        # F-3: the solver's path, with h < 0 (n_tot·h = −0.0) and every Δ_c < 0 (n_c·Δ_c = −0.0).
        components = provider.describe().components
        native = SimpleNamespace(
            values={"h": -1234.5},
            derivatives={"h": {"T": 1.0, "P": 1.0} | {f"n_{c}": 1.0 for c in components}},
        )
        negative = {c: -1.0 for c in components}
        described_negative = replace(
            provider.describe_method(), shifts=negative, entropy_shifts=negative
        )
        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(provider, "describe_method", lambda d=described_negative: d)
            (value, *_) = extensive(provider, "h", native, zeros)
        assert struct.pack("<d", value) == struct.pack("<d", +0.0)


# -- Q2.A8 bridge ---------------------------------------------------------------------------------

LIQUID_WATER = Synthetic(
    "test.liquid-water",
    {("H2O", "l"): AnchorValue(75.3 * (T_STD - T_STD), 75.3 * math.log(T_STD / T_STD))},
)


def _water(*transitions: tuple[str, str, float, float | None]) -> dict[str, Any]:
    s10 = dict(legacy_record("benchmarks/s10/records.yaml", "H2O"))
    return {
        **s10,
        "transitions": [{"from": a, "to": b, "h": q(h), "s": q(s)} for a, b, h, s in transitions],
    }


def test_q2_a8_bridge() -> None:
    bridged = _water(("ig", "l", -44000.0, -118.0))
    k = shifts(LIQUID_WATER, ELEMENTAL, [("H2O", bridged)])
    expected = -285824.62162536496
    assert abs(h_shifted(k, "H2O") - expected) <= ulp2(expected)
    s_ig = 0.0  # s10's H2O gives no s°: the entropy datum (Q2.R10)
    assert abs(s_shifted(k, "H2O") - (s_ig - 118.0)) <= ulp2(s_ig - 118.0)
    assert [(b.code, b.params["bridge"], b.params["datum"]) for b in k.bridges] == [
        ("anchor_bridged", "ig->l", "transitions[ig->l]")
    ]
    coded = refused(LIQUID_WATER, [("H2O", _water())])
    assert (coded.code, dict(coded.params)) == (
        "anchor_unavailable",
        {"method": "test.liquid-water", "component": "H2O", "phase": "ig"},
    )
    both = Synthetic(
        "test.two-phase",
        {("H2O", "ig"): AnchorValue(9904.0, 188.8), ("H2O", "l"): AnchorValue(-34096.0, 70.0)},
    )
    assert shifts(both, ELEMENTAL, [("H2O", bridged)]).bridges == ()
    delta = bridge_delta(bridged, "ig", "l", iapws_anchors())
    assert delta is not None and rel(delta, ref("bridge_delta_dvap_44000")) <= 1e-9


# -- Q2.A9 anchor stability -----------------------------------------------------------------------


def test_q2_a9_anchor_stability() -> None:
    x = record("X", "l", [("l", -1.0e5, 150.0)])
    m1 = Synthetic("test.m1", {("X", "l"): AnchorValue(150.0 * (T_STD - T_STD), None)})
    m2 = Synthetic(
        "test.m2",
        {("X", "ig"): AnchorValue(4000.0, 190.0), ("X", "l"): AnchorValue(-36000.0, 95.0)},
    )
    for methods in ([m1], [m1, m2], [m2, m1]):
        found = {m.method: shifts(m, ELEMENTAL, [("X", x)]) for m in methods}
        assert found["test.m1"].anchors == {"X": "l"}
        assert struct.pack("<d", found["test.m1"].enthalpy["X"]) == struct.pack("<d", -1.0e5)
    ideal = Synthetic("test.ideal-gas", {("X", "ig"): AnchorValue(4000.0, 190.0)})
    assert dict(refused(ideal, [("X", x)]).params) == {
        "method": "test.ideal-gas",
        "component": "X",
        "phase": "l",
    }
    # Mutation control: the former method-set clause re-anchors X to ig and refuses m1.
    assert refused(m1, [("X", {**x, "anchor_phase": "ig"})]).code == "anchor_unavailable"
    # (b) water: s10's gas record plus a synthetic Δf h°(l), bridged by the difference.
    s10 = dict(legacy_record("benchmarks/s10/records.yaml", "H2O"))
    liquid_df = -285824.62162536496
    water = {**s10, "formation": [*s10["formation"], {"phase": "l", "h": q(liquid_df)}]}
    assert derive_anchor(water)[0] == "ig"
    k = shifts(LIQUID_WATER, ELEMENTAL, [("H2O", water)])
    assert k.anchors == {"H2O": "ig"}
    assert [b.params["datum"] for b in k.bridges] == ["formation[l] - formation[ig]"]
    assert abs(h_shifted(k, "H2O") - liquid_df) <= ulp2(liquid_df)
    # (c) each registered record's stored anchor is the order's; the anchor map is the same over
    # every subset and order of the registered methods composed on it.
    count = 0
    for path in (
        "benchmarks/m01/components.yaml",
        "benchmarks/l01/components.yaml",
        "benchmarks/s10/records.yaml",
        "benchmarks/s05/components.yaml",
        "benchmarks/s07/components.yaml",
        "benchmarks/syn001/components.yaml",
    ):
        for row in indexed(path):
            if row["record_type"] == "component":
                stored = stack().record(row["sha256"])
                assert stored["anchor_phase"] == derive_anchor(stored)[0]
                count += 1
    maps = [
        {
            c: a
            for p in subset
            for c, a in ((c, described(p).native[c][0]) for c in p.describe().components)
        }
        for r in (1, 2)
        for subset in itertools.permutations([elemental(PRC1), elemental(IAPWS)], r)
    ]
    assert all(set(m.values()) == {"ig"} for m in maps)
    print(f"Q2.A9 (c): {count} registered records")


# -- Q2.A11 default anchor, methods ---------------------------------------------------------------


def test_q2_a11_a_iapws95_phi_zero_anchor() -> None:
    provider = elemental(IAPWS, water_with_formation(stack()))  # s05's H2O, l01's formation
    k = described(provider)
    phase, value = k.native["H2O"]
    assert phase == "ig" and value.s is not None
    assert rel(value.h, ref("h_ig")) <= 1e-12 and rel(value.s, ref("s_ig")) <= 1e-12
    df_h = float(
        legacy_record("benchmarks/l01/components.yaml", "H2O")["formation"][0]["h"]["value"]
    )
    assert struct.pack("<d", k.enthalpy["H2O"]) == struct.pack("<d", df_h - value.h)
    assert struct.pack("<d", k.entropy["H2O"]) == struct.pack("<d", -value.s)  # no s°: datum 0
    assert [n.code for n in k.notices] == ["entropy_datum"]
    assert abs(h_shifted(k, "H2O") - df_h) <= ulp2(df_h)
    assert abs(s_shifted(k, "H2O")) <= ulp2(value.s)
    liquid = pure(provider, "H2O", "LIQUID", ("h", "s"))
    assert liquid.status == "ok"
    control_h = (liquid.values["h"] + k.enthalpy["H2O"]) - df_h
    control_s = liquid.values["s"] + k.entropy["H2O"]
    assert rel(control_h, ref("liquid_h_minus_h_ig")) <= 1e-10
    assert rel(control_s, ref("liquid_s_minus_s_ig")) <= 1e-10
    # Mutation controls: the VAPOR root at P° is refused; φ° at δ = 1 moves s by R ln(1/δ°);
    # anchoring water on l makes the LIQUID control 0.
    vapour = pure(provider, "H2O", "VAPOR", ("h",))
    assert (vapour.status, cause_of(vapour.message)) == ("unsupported", "phase_not_stable")
    tau = 647.096 / T_STD
    delta0 = P_STD / (461.51805 * T_STD * 322.0)
    unit = phi_jet(tau, 1.0)[0]
    moved = R * (tau * unit.t - unit.phi)
    assert rel(value.s - moved, R * math.log(1.0 / delta0)) <= 1e-9 and value.s - moved > 50.0
    on_l = iapws_anchors().evaluate("H2O", "l")
    assert not isinstance(on_l, str)
    assert (liquid.values["h"] + (df_h - on_l.h)) - df_h == 0.0
    print(
        f"Q2.A11 (a): h_ig {value.h!r} (rel {rel(value.h, ref('h_ig')):.1e}), s_ig {value.s!r} "
        f"(rel {rel(value.s, ref('s_ig')):.1e}), controls {control_h!r}, {control_s!r}"
    )


def _coolprop_present() -> bool:
    try:
        importlib.import_module("CoolProp")
    except ImportError:
        return False
    return True


OUT_OF_BOX = {"CycloHexane", "D4", "MethylPalmitate", "MethylStearate", "p-Xylene"}


def test_q2_a11_b_coolprop() -> None:
    if not _coolprop_present():
        pytest.skip("Q2.A11 (b) unsupported: coolprop_unavailable (no coolprop extra)")
    fluids = [row["id"] for row in CoolPropHeosProvider.admitted()]
    assert len(fluids) == 123
    admitted, out = [], []
    for fluid in fluids:
        lock = fluid_lock(fluid)
        try:
            provider = elemental(COOLPROP, lock)
        except CompositionRefusedError as error:
            assert dict(error.coded.params) == {
                "method": COOLPROP,
                "component": fluid,
                "phase": "ig",
                "cause": "out_of_domain",
            }
            compose(method(COOLPROP), lock, SUBSTREAM, convention="COOLPROP-DEF-ref-v1")
            out.append(fluid)
            continue
        k = described(provider)
        h_m = k.native[fluid][1].h
        assert abs(h_shifted(k, fluid)) <= ulp2(h_m)
        for phase in ("LIQUID", "VAPOR"):
            answer = pure(provider, fluid, phase, ("h",))
            if answer.status == "ok":
                assert abs(answer.values["h"] + k.enthalpy[fluid]) > ulp2(h_m), (fluid, phase)
        admitted.append(fluid)
        if fluid == "H2O":
            value = k.native[fluid][1]
            assert value.s is not None
            assert rel(value.h, ref("h_ig")) <= 1e-10 and rel(value.s, ref("s_ig")) <= 1e-10
            liquid = pure(provider, fluid, "LIQUID", ("h",))
            assert rel(liquid.values["h"] - value.h, ref("liquid_h_minus_h_ig")) <= 1e-9
    print(f"Q2.A11 (b): {len(admitted)} admitted, {len(out)} refused out_of_domain: {sorted(out)}")
    assert len(admitted) == 118 and set(out) == OUT_OF_BOX


def test_q2_a11_b_unsupported_without_the_coolprop_extra(monkeypatch: pytest.MonkeyPatch) -> None:
    real = importlib.import_module

    def missing(name: str, *args: Any) -> Any:
        if name.startswith("CoolProp"):
            raise ImportError(f"No module named {name!r}")
        return real(name, *args)

    monkeypatch.setattr(importlib, "import_module", missing)
    for fluid in ("H2O", "R134a", "CycloHexane"):
        coded = refusal(COOLPROP, fluid_lock(fluid))
        assert (coded.code, coded.params["cause"]) == ("anchor_unavailable", "coolprop_unavailable")


def test_q2_a11_c_reactions() -> None:
    h2 = legacy_record("benchmarks/m01/components.yaml", "H2")
    o2 = record("O2", "ig", [("ig", 0.0, None)])
    nu = {"H2": -1.0, "O2": -0.5, "H2O": 1.0}
    s05 = legacy_record("benchmarks/s05/components.yaml", "H2O")
    with pytest.raises(ConventionRefusedError) as raised:
        check_reaction({"H2": h2, "O2": o2, "H2O": s05}, nu, "h")
    assert (raised.value.coded.code, raised.value.coded.params["component"]) == (
        "component_not_reaction_consistent",
        "H2O",
    )
    s10 = legacy_record("benchmarks/s10/records.yaml", "H2O")
    check_reaction({"H2": h2, "O2": o2, "H2O": s10}, nu, "h")


def test_q2_a11_d_no_default() -> None:
    coal = record("Coal", None, basis="kg")
    m = Synthetic("test.kg", {("Coal", "s:coal"): AnchorValue(0.0, 0.0)})
    coded = refused(m, [("Coal", coal)])
    assert (coded.code, dict(coded.params)) == ("anchor_undetermined", {"component": "Coal"})
    assert shifts(m, "TEST-ref-v1", [("Coal", coal)]).enthalpy == {}


# -- Q2.A12 entropy datum (F4: (a), (d), (e)) -----------------------------------------------------

SHEET_DF_H = {"A": -1.0e5, "B": -1.2e5, "C": -1.4e5}
SHEET_S = {"A": 200.0, "B": 250.0, "C": 300.0}


def _sheet() -> Synthetic:
    """The sheet method's ideal gas at (T°, P°) on SYN-001's native datum (F6-std-seed §2)."""
    values = {}
    for i, c in enumerate(syn.COMPONENTS):
        h = syn.C_P * (T_STD - syn.T_REF) + syn.L_VAP[i]
        s = syn.C_P * math.log(T_STD / syn.T_REF) + syn.L_VAP[i] / syn.T_BOIL[i]
        values[(c, "ig")] = AnchorValue(h, s)
    return Synthetic("test.syn001-elemental", values, "SYN-001-ref-v1")


def _sheet_records(with_s: bool) -> dict[str, dict[str, Any]]:
    return {
        c: record(c, "ig", [("ig", SHEET_DF_H[c], SHEET_S[c] if with_s else None)])
        for c in SHEET_DF_H
    }


def test_q2_a12_a_entropy_datum_notice() -> None:
    k = {w: shifts(_sheet(), ELEMENTAL, list(_sheet_records(w).items())) for w in (False, True)}
    assert [n.params["component"] for n in k[False].notices] == ["A", "B", "C"]
    assert k[True].notices == ()
    for c, s in SHEET_S.items():
        assert abs((k[True].entropy[c] - k[False].entropy[c]) - s) <= ulp2(s)


def test_q2_a12_d_reactions() -> None:
    nu = {"A": -2.0, "B": -1.0, "C": 3.0}
    with pytest.raises(ConventionRefusedError) as raised:
        check_reaction(_sheet_records(False), nu, "g")
    assert dict(raised.value.coded.params) == {"component": "A"}
    check_reaction(_sheet_records(True), nu, "g")
    for with_s in (False, True):
        check_reaction(_sheet_records(with_s), nu, "h")


def test_q2_a12_e_flash_is_datum_free() -> None:
    """The flash reads no shift: the TP flash of the equimolar feed at 350 K, P_r gives the same
    phase amounts on (i) and (ii) (the shifts differ) and the sheet's β."""
    k = {w: shifts(_sheet(), ELEMENTAL, list(_sheet_records(w).items())) for w in (False, True)}
    assert k[False].entropy != k[True].entropy
    provider = syn.Syn001Provider()
    request = FlashRequest(StreamState((1.0, 1.0, 1.0), 350.0, syn.P_REF))
    betas = [provider.flash(request, CONTEXT).vapor_fraction for _ in k]
    assert betas[0] is not None and betas[1] is not None
    assert abs(betas[1] - betas[0]) <= 1e-12 * abs(betas[0])
    assert abs(betas[0] - 0.10136872342672776) <= 1e-12


# -- E-F4-3 (A3-a), the PR-C1 half -----------------------------------------------------------------


@pytest.mark.parametrize("component", ["N2", "CH4"])
def test_e_f4_3_pr_c1_ideal_gas_anchor(component: str) -> None:
    provider = elemental(PRC1)
    k = described(provider)
    index = provider.describe().components.index(component)
    df_h = float(
        legacy_record("benchmarks/m01/components.yaml", component)["formation"][0]["h"]["value"]
    )
    shifted = h_ig(T_STD, index) + k.enthalpy[component]
    assert abs(shifted - df_h) <= ulp2(df_h)
    vapour = pure(provider, component, "VAPOR", ("h",))
    assert vapour.status == "ok"
    departure = (vapour.values["h"] + k.enthalpy[component]) - df_h
    assert abs(departure) >= 1.0
    # Mutation: anchoring at the vapour root moves the first difference beyond 2 ulp.
    mutated = h_ig(T_STD, index) + (df_h - vapour.values["h"])
    assert abs(mutated - df_h) > ulp2(df_h)
    print(
        f"E-F4-3 {component}: h_shifted(ig) - Δf h° = {shifted - df_h!r}, "
        f"departure {departure!r} J/mol"
    )


# -- E-F4-6 typed refusals, catalogued -------------------------------------------------------------


def test_e_f4_6_convention_refusals_are_catalogued() -> None:
    codes = {
        refusal(COOLPROP, fluid_lock("CycloHexane")).code
        if _coolprop_present()
        else "anchor_unavailable",
        refused(Synthetic("test.kg"), [("Coal", record("Coal", None, basis="kg"))]).code,
        refusal(PRC1, convention="IAPWS95-ref-v1").code,
    }
    assert codes == {"anchor_unavailable", "anchor_undetermined", "convention_mismatch"}
    wilson = refusal("composed.wilson-ig-v2")
    assert (wilson.code, wilson.params["cause"]) == ("anchor_unavailable", "out_of_domain")
    for code in (*codes, "anchor_bridged", "entropy_datum", "component_not_reaction_consistent"):
        entry = CATALOGUE.entry(code)
        assert entry is not None and entry.complete, code
    # The native convention composes as F4-WO2 did: no shift, no refusal.
    native = compose(method(PRC1), legacy_lock(PRC1), SUBSTREAM, convention="PR-C1-ref-v1")
    assert native.describe_method().shifts == {}
