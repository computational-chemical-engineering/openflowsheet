"""F6GAP GAP-1: the β/P point on a delegating pure-fluid method
(`docs/derivations/F6GAP-rulings.md` §2; states and expectations in
`docs/derivations/scripts/f6gap_reference.json` `gap1`). Assertions F6GAP.G1.1-G1.10 here
(G1.5 as amended by A4, G1.7 by A5, A4.3 and A4.4); G1.11 is
`tests/w3/test_component_separator.py`'s matrix tests, G1.12 the unchanged suites.

The flash layer is `phase.flash.flash` on a `ComposedProvider`; the material layer is an XP point
(spec (("beta", "dimensionless"), ("P", "pressure"))) on a fresh `model_of(method)` on the
native convention. n = 1 mol/s unless stated.
"""

from __future__ import annotations

import functools
import json
import math
import re
import sys
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from typing import Any, Final

import pytest
from conftest import HOST_PLATFORM

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests" / d) for d in ("f5", "f6", "f4")]

from compose_support import composed  # noqa: E402
from material_support import model_of  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.compile.spec import DomainError  # noqa: E402
from openflowsheet.compiled import EvaluationContext  # noqa: E402
from openflowsheet.material.model import (  # noqa: E402
    ClaimedSlot,
    ClaimedState,
    OutputRequest,
    PhasePolicy,
    StateInputs,
    StatePointRefusedError,
)
from openflowsheet.material.point_eval import evaluate_state  # noqa: E402
from openflowsheet.phase.fixed_set import solve_fixed_set  # noqa: E402
from openflowsheet.phase.flash import flash  # noqa: E402
from openflowsheet.phase.types import FlashBasis, FlashRefusedError  # noqa: E402
from openflowsheet.verify.kind_tolerance import KIND_TOLERANCE  # noqa: E402
from openflowsheet.verify.phase_check import CLAIM_EXACT, PhasePoint, phase_check  # noqa: E402
from openflowsheet.verify.phase_report import (  # noqa: E402
    PhaseStabilityEntry,
    PointPhaseReport,
)
from openflowsheet.verify.v2_certificate import _off_claim  # noqa: E402

REFERENCE: Final = json.loads(
    (ROOT / "docs/derivations/scripts/f6gap_reference.json").read_text(encoding="utf-8")
)["gap1"]
STATES: Final = {s["id"]: s for s in REFERENCE["states"]}
PBETA: Final = (("beta", "dimensionless"), ("P", "pressure"))
IAPWS: Final = "composed.iapws95-v1"
COOLPROP: Final = "composed.coolprop-heos-v1"
#: G1.2, G1.4, G1.6's tolerance (rulings §2.7: measured 1.5e-16 to 6.5e-15).
REL: Final = 1e-12
POINT: Final = "G1#xp"


def _rel(a: float, b: float) -> float:
    return abs(a - b) / abs(b)


def _bits(x: float) -> str:
    return float(x).hex() if x != 0.0 else f"{math.copysign(1.0, x):+}0"


def _provider(method: str) -> Any:
    if method == COOLPROP:
        pytest.importorskip("CoolProp")
    return composed(method)


def _basis(method: str) -> FlashBasis:
    return FlashBasis((0.018015268,) if method == IAPWS else (0.102032,))


def _tsat(provider: Any, method: str, p: float) -> tuple[float, float]:
    """The method's own `Tsat`(P) and dTsat/dP (the C = 1 saturation route's capability)."""
    context = EvaluationContext(method, provider.describe().data_sha256)
    lo = provider.describe().domain["T"][0]
    found = evaluate_state(provider, "LIQUID", (1.0,), lo, p, ("Tsat",), context)
    assert not isinstance(found, str), found
    return float(found.values["Tsat"]), float(found.derivatives["Tsat"]["P"])


def _cases() -> list[tuple[str, str, float, float]]:
    """(state id, method, P, β) over G1.2's states and their listed β."""
    return [(s["id"], s["method"], s["P"], b) for s in REFERENCE["states"] for b in s["betas"]]


def _flash(method: str, n: float, beta: float, p: float) -> Any:
    return flash((n, beta, p), PBETA, "method", _provider(method), _basis(method))


def _model(method: str) -> tuple[Any, str]:
    if method == COOLPROP:
        pytest.importorskip("CoolProp")
    model = model_of(method, convention=None)
    (substream,) = model._compositions  # noqa: SLF001
    return model, substream


def _register(model: Any, substream: str, per_phase: tuple[str, ...] = ("h", "n")) -> None:
    model.state_point(
        POINT,
        StateInputs((("n0",),), ("beta", "P")),
        PBETA,
        substream,
        PhasePolicy("method", "equilibrium"),
        OutputRequest(per_phase=per_phase, mixture=("T", "enthalpy_flow")),
    )


def _point(
    method: str, n: float, beta: float, p: float, per_phase: tuple[str, ...] = ("h", "n")
) -> tuple[Any, Any]:
    """The material layer's XP point opened and evaluated: (model, evaluation). Values are
    (T, Ḣ, h_V, n_V, h_L, n_L) in the route's signature order (VAPOR, LIQUID)."""
    model, substream = _model(method)
    _register(model, substream, per_phase)
    model.open(POINT, (n, beta, p))
    return model, model.evaluate(POINT, (n, beta, p))


# -- G1.1 registration --------------------------------------------------------------------------


@pytest.mark.parametrize("method", [IAPWS, COOLPROP])
def test_g1_1_beta_p_registers_on_the_delegating_pure_fluids(method: str) -> None:
    """`cubic.pr-v1`'s registration is W3S1's (`tests/w3/test_w3s1_beta_point.py`)."""
    model, substream = _model(method)
    count = len(model._compositions[substream].provider.describe().components)  # noqa: SLF001
    model.state_point(
        POINT,
        StateInputs((tuple(f"n{c}" for c in range(count)),), ("beta", "P")),
        PBETA,
        substream,
        PhasePolicy("method", "equilibrium"),
        OutputRequest(per_phase=("h", "n")),
    )


@pytest.mark.parametrize("method", REFERENCE["refusals"]["mixture_face"]["methods"])
def test_g1_1_a_mixture_method_keeps_the_registration_refusal(method: str) -> None:
    model, substream = _model(method)
    count = len(model._compositions[substream].provider.describe().components)  # noqa: SLF001
    with pytest.raises(StatePointRefusedError) as refused:
        model.state_point(
            POINT,
            StateInputs((tuple(f"n{c}" for c in range(count)),), ("beta", "P")),
            PBETA,
            substream,
            PhasePolicy("method", "equilibrium"),
            OutputRequest(per_phase=("h", "n")),
        )
    coded = refused.value.coded
    rendered = f"{coded.code}({', '.join(str(v) for v in coded.params.values())})"
    assert rendered == REFERENCE["refusals"]["mixture_face"]["refusal"]


# -- G1.2, G1.3, G1.5 at the flash layer --------------------------------------------------------


@pytest.mark.parametrize(("state", "method", "p", "beta"), _cases())
def test_g1_2_t_is_the_methods_own_tsat_and_its_row_is_tau(
    state: str, method: str, p: float, beta: float
) -> None:
    t, slope = _tsat(_provider(method), method, p)
    found = _flash(method, 1.0, beta, p)
    assert found.route == "saturation"
    assert _bits(found.temperature) == _bits(t)
    reference = STATES[state]
    assert _rel(found.temperature, float(Decimal(reference["T"]))) <= REL
    assert [_bits(x) for x in found.temperature_row] == [_bits(0.0), _bits(0.0), _bits(slope)]
    if "dT_dP" in reference:  # the W states (S05)
        assert _rel(slope, float(Decimal(reference["dT_dP"]))) <= REL


@pytest.mark.parametrize(("n", "beta"), [(1.0, 0.0), (1.0, 0.25), (1.0, 1.0), (2.5, 0.25)])
def test_g1_3_g1_5_the_saturated_pair_its_lever_and_rows(n: float, beta: float) -> None:
    """The saturated pair at every β (edges included) in the C = 1 route's order; n_V = β·n,
    n_L = n − β·n bitwise; the amount rows (n, β, P) are §2.2's table bitwise."""
    found = _flash(IAPWS, n, beta, 101325.0)
    assert [p.phase.family for p in found.phases] == ["VAPOR", "LIQUID"]
    assert [f.family for f in found.signature] == ["VAPOR", "LIQUID"]
    (n_v,), (n_l,) = (p.n for p in found.phases)
    assert _bits(n_v) == _bits(beta * n) and _bits(n_l) == _bits(n - beta * n)
    row_v, row_l = found.amount_rows
    assert [_bits(x) for x in row_v] == [_bits(beta), _bits(n), _bits(0.0)]
    assert [_bits(x) for x in row_l] == [_bits(1.0 - beta), _bits(0.0 - n), _bits(0.0)]
    if (n, beta) == (2.5, 0.25):
        assert (n_v, n_l) == (0.625, 1.875)


@pytest.mark.parametrize(("n", "beta"), [(1.0, 0.0), (1.0, 0.25), (1.0, 1.0), (2.5, 0.25)])
def test_g1_3_the_lever_is_by_family_not_by_position(n: float, beta: float) -> None:
    """G1.3's falsifier "a lever on list position": `solve_fixed_set` with `active` reversed
    (LIQUID, VAPOR) gives each family the canonical order's amount and row bitwise, so a
    positional split (β·n, n − β·n) over `active` fails here (review F6GAP should-fix 2)."""
    provider, p = _provider(IAPWS), 101325.0
    context = EvaluationContext(IAPWS, provider.describe().data_sha256)
    canonical = tuple(_flash(IAPWS, n, beta, p).signature)
    assert [f.family for f in canonical] == ["VAPOR", "LIQUID"]
    by_family = []
    for active in (canonical, canonical[::-1]):
        found = solve_fixed_set(
            provider, active, (n, beta, p), PBETA, _basis(IAPWS).molar_masses, context
        )
        by_family.append(
            {
                phase.family: (_bits(amount), [_bits(x) for x in row])
                for phase, amount, row in zip(active, found.amounts, found.amount_rows, strict=True)
            }
        )
    assert by_family[1] == by_family[0]
    assert by_family[1]["VAPOR"][0] == _bits(beta * n)
    assert by_family[1]["LIQUID"][0] == _bits(n - beta * n)


@pytest.mark.parametrize("method", [IAPWS, COOLPROP])
def test_g1_3_the_empty_edge_slot_is_positive_zero(method: str) -> None:
    p = 101325.0 if method == IAPWS else 327353.0
    at_0 = _flash(method, 1.0, 0.0, p)
    at_1 = _flash(method, 1.0, 1.0, p)
    assert [_bits(p.n[0]) for p in at_0.phases] == [_bits(0.0), _bits(1.0)]
    assert [_bits(p.n[0]) for p in at_1.phases] == [_bits(1.0), _bits(0.0)]


# -- G1.4, G1.6, G1.8 at the material layer -----------------------------------------------------


@pytest.mark.parametrize("beta", [0.0, 0.25, 1.0])
def test_g1_4_values_at_w450(beta: float) -> None:
    """Per-phase h (the empty slot's too) within 1e-12 of S05's h_L, h_V; Ḣ/n of
    `enthalpy_flow_per_mol`; the empty slot's amount +0.0."""
    w = STATES["W-450"]
    _, found = _point(IAPWS, 1.0, beta, w["P"])
    t, flow, h_v, n_v, h_l, n_l = found.values
    # T is the saturation solve's at W-450's P, not an input: G1.4 registers no bitwise T, and
    # macOS's libm gives 449.9999999999998 (CI 50806480342); judged with G1.4's 1e-12 rel.
    assert _rel(t, 450.0) <= REL
    assert _rel(h_v, float(Decimal(w["h_V"]))) <= REL
    assert _rel(h_l, float(Decimal(w["h_L"]))) <= REL
    assert _rel(flow, float(Decimal(w["enthalpy_flow_per_mol"][repr(beta)]))) <= REL
    assert (_bits(n_v), _bits(n_l)) == (_bits(beta), _bits(1.0 - beta))


@pytest.mark.parametrize("beta", [0.0, 0.25, 1.0])
def test_g1_6_the_edge_column_is_the_latent(beta: float) -> None:
    """∂Ḣ/∂β at W-450 is n (h_V − h_L) at every β (Ḣ linear in β; the empty slot active).
    The dropped-slot falsifier (−h_L at β 0, h_V at β 1) is off by > 0.3 relative."""
    w = STATES["W-450"]
    _, found = _point(IAPWS, 1.0, beta, w["P"])
    column = float(found.jacobian[1][1])
    latent = float(Decimal(w["beta_column_per_mol"]))
    assert _rel(column, latent) <= REL
    if repr(beta) in w["dropped_zero_slot_column"]:
        dropped = float(Decimal(w["dropped_zero_slot_column"][repr(beta)]))
        assert _rel(dropped, latent) > 0.3


@pytest.mark.parametrize(("state", "method", "p", "beta"), _cases())
def test_g1_8_the_material_layer_reads_the_flash_layer(
    state: str, method: str, p: float, beta: float
) -> None:
    """T, amounts, per-phase h and their rows bitwise the flash layer's (one implementation)."""
    found = _flash(method, 1.0, beta, p)
    _, point = _point(method, 1.0, beta, p)
    assert _bits(point.temperature) == _bits(found.temperature)
    assert [_bits(a) for a in point.amounts] == [_bits(o.n[0]) for o in found.phases]
    assert [[_bits(x) for x in r] for (r,) in point.phase_amount_rows] == [
        [_bits(x) for x in r] for r in found.amount_rows
    ]
    t_row = point.jacobian[0]
    assert [_bits(x) for x in t_row] == [_bits(x) for x in found.temperature_row]


#: G1.5's served intensive outputs (rulings A4.1).
INTENSIVE: Final = ("h", "s", "v", "Z", "cp")


def test_g1_5_an_intensive_outputs_n_and_beta_columns_are_positive_zero() -> None:
    """G1.5 as amended by A4 (A4.1): the n and β columns of every served o_p (h, s, v, Z, cp) of
    both families bitwise +0.0 (§2.2's table, formed without the amount term, A4 §12.2), at
    G1.2's states and listed β, n 1 and 2.5. Every deviation is collected, then asserted empty.
    Before A4 h_L failed at W-101325 β 0.25 n 1 and four n 2.5 edges, s_L at W-450 β 0.25 n 2.5
    (DECISION F6GAP-S5-A4)."""
    deviations = []
    for state, method, p, beta in _cases():
        for n in (1.0, 2.5):
            model, point = _point(method, n, beta, p, (*INTENSIVE, "n"))
            names = model._points[POINT].outputs  # noqa: SLF001
            for name, row in zip(names, point.jacobian, strict=True):
                if name.split(".")[-1] not in INTENSIVE:
                    continue
                if [_bits(x) for x in row[:2]] != [_bits(0.0), _bits(0.0)]:
                    deviations.append((state, beta, n, name, row[:2]))
    assert deviations == []


@pytest.mark.parametrize(("beta", "family", "sign"), [(0.0, "VAPOR", 1.0), (1.0, "LIQUID", -1.0)])
def test_a4_4_the_empty_slots_amount_weighted_factors(
    beta: float, family: str, sign: float
) -> None:
    """A4.4 (G1.4's and G1.6's `amount_weighted` clauses through their factors, A4 §12.3) at
    W-450, n 2.5: the empty family's `<f>.n` is +0.0 and its β entry +n (β 0) or 0.0 − n (β 1)
    bitwise; that entry times the slot's raw `<f>.h` is +n h_V or −n h_L within 1e-12 rel of
    S05. The inactive-slot falsifier (β entry +0.0) gives 0."""
    w, n = STATES["W-450"], 2.5
    _, found = _point(IAPWS, n, beta, w["P"])
    h_at, n_at = (2, 3) if family == "VAPOR" else (4, 5)
    assert _bits(found.values[n_at]) == _bits(0.0)
    entry = found.jacobian[n_at][1]
    assert _bits(entry) == _bits(n if sign > 0.0 else 0.0 - n)
    expected = sign * n * float(Decimal(w["h_V" if family == "VAPOR" else "h_L"]))
    assert _rel(entry * found.values[h_at], expected) <= REL
    assert _rel(0.0 * found.values[h_at], expected) > 0.3  # the inactive slot


# -- A4.3 the claim's empty slot (F6GAP-7 as amended, A4 §12.4) -----------------------------


@pytest.mark.parametrize(("method", "p"), [(IAPWS, 101325.0), (COOLPROP, 327353.0)])
def test_a4_3_off_claim_skips_only_the_re_created_empty_slot(method: str, p: float) -> None:
    """A4.3 (a) to (c) at a β 1 edge: the claim as the capture writes it (the empty LIQUID slot
    dropped), opened on a fresh model through `open_claimed`; `_off_claim` against that fresh
    evaluation is 0 as captured, and >= 1 when the re-created slot's amount is the smallest
    double (b) or its family is the claimed bulk's (c). (d), the drop's route predicate, is by
    reading (A4.3) and `tests/w3`'s βP certificate tests."""
    inputs = (1.0, 1.0, p)
    solver, found = _point(method, *inputs)
    families = found.phase_models
    kept = [k for k, n in enumerate(found.phase_amounts) if sum(n) != 0.0]
    assert [families[k] for k in kept] == ["VAPOR"]
    signature = solver.signature(POINT)
    roots = found.roots or (None,) * len(families)
    claim = ClaimedState(
        tuple(signature[k] for k in kept),
        found.temperature,
        p,
        tuple(ClaimedSlot(families[k], roots[k], tuple(found.phase_amounts[k])) for k in kept),
    )
    fresh, substream = _model(method)
    _register(fresh, substream)
    fresh.open_claimed(POINT, inputs, claim)
    evaluation = fresh.evaluate(POINT, inputs)
    assert len(evaluation.phase_amounts) == 2  # the opening re-created the pair
    assert _off_claim(claim, evaluation) == 0
    empty = evaluation.phase_models.index("LIQUID")
    tiny = tuple((5e-324,) if k == empty else n for k, n in enumerate(evaluation.phase_amounts))
    assert _off_claim(claim, replace(evaluation, phase_amounts=tiny)) >= 1
    bulk = tuple("VAPOR" if k == empty else f for k, f in enumerate(evaluation.phase_models))
    assert _off_claim(claim, replace(evaluation, phase_models=bulk)) >= 1


# -- G1.9 refusals ------------------------------------------------------------------------------


@pytest.mark.parametrize("beta", [-0.001, 1.001, math.nan, math.inf])
def test_g1_9_a_beta_outside_the_unit_interval_is_invalid_spec(beta: float) -> None:
    model, substream = _model(IAPWS)
    _register(model, substream)
    with pytest.raises(StatePointRefusedError) as refused:
        model.open(POINT, (1.0, beta, 101325.0))
    assert refused.value.coded.code == "invalid_spec"
    assert dict(refused.value.coded.params) == {
        "point": POINT,
        "quantity": "beta",
        "value": repr(beta),
    }
    with pytest.raises(FlashRefusedError) as flashed:  # DECISION F6GAP-5: no point id
        _flash(IAPWS, 1.0, beta, 101325.0)
    assert flashed.value.coded.code == "invalid_spec"


@pytest.mark.parametrize("p", REFERENCE["refusals"]["pressure_outside_tsat_domain"]["P"])
def test_g1_9_a_pressure_outside_the_tsat_domain_serves_no_value(p: float) -> None:
    pattern = REFERENCE["refusals"]["pressure_outside_tsat_domain"]["pattern"]
    model, substream = _model(IAPWS)
    _register(model, substream)
    with pytest.raises(DomainError) as raised:
        model.open(POINT, (1.0, 0.5, p))
        model.evaluate(POINT, (1.0, 0.5, p))
    assert pattern.format(P=p) in str(raised.value)


def test_g1_9_r134a_above_its_tsat_domain_serves_no_value() -> None:
    model, substream = _model(COOLPROP)
    _register(model, substream)
    with pytest.raises(DomainError) as raised:
        model.open(POINT, (1.0, 0.5, 4.2e6))
        model.evaluate(POINT, (1.0, 0.5, 4.2e6))
    message = (
        "no_saturation: Tsat at 4200000.0 Pa outside [962.7481429511513, 4053023.446630308] Pa"
    )
    if HOST_PLATFORM == ("x86_64", "Linux"):
        # G1.9's digits were measured on ref-x86-64; there they hold exactly.
        assert message in str(raised.value)
        return
    # Elsewhere CoolProp's p_sigma bounds move in the last digits (aarch64, CI 50806480342:
    # 962.7481429511481, 4053023.446630397); the code, P and the bounds within 1e-12 rel
    # (DECISION F6GAP-CI1-4, for the design lane's ruling round).
    found = re.search(
        r"no_saturation: Tsat at 4200000\.0 Pa outside \[([^,]+), ([^\]]+)\] Pa", str(raised.value)
    )
    assert found is not None, str(raised.value)
    low, high = (float(x) for x in found.groups())
    assert _rel(low, 962.7481429511513) <= REL
    assert _rel(high, 4053023.446630308) <= REL


def test_g1_9_negative_zero_beta_is_the_positive_edge() -> None:
    _, minus = _point(IAPWS, 1.0, -0.0, 101325.0)
    _, plus = _point(IAPWS, 1.0, 0.0, 101325.0)
    assert [_bits(v) for v in minus.values] == [_bits(v) for v in plus.values]
    assert [[_bits(x) for x in r] for r in minus.jacobian] == [
        [_bits(x) for x in r] for r in plus.jacobian
    ]


# -- G1.7 P columns against central differences -----------------------------------------------

#: G1.7's states and β (W-101325 β 0, 0.25, 1; TH-C1/C β 0; TH-C2/E β 1).
P_CASES: Final = [("W-101325", IAPWS, 101325.0, b) for b in (0.0, 0.25, 1.0)] + [
    (s["id"], s["method"], s["P"], b)
    for s in REFERENCE["trial_states"]
    if s["id"] in ("TH-C1/C", "TH-C2/E")
    for b in s["betas"]
]
#: G1.7's bound on the column against the central difference, and the mutation's floor.
P_REL: Final = 1e-6
MUTATION_REL: Final = 1e-2
#: G1.7's relative step r of the fourth-order central difference (rulings A5 §13.3).
P_STEP: Final = 2e-3


@functools.cache
def _p_stencil(method: str, beta: float, p: float) -> tuple[tuple[str, ...], Any, dict[int, Any]]:
    """The XP point with per-phase h, s, v, Z, cp of both families at P and re-opened at
    P(1 + j r), j in (−2, −1, 1, 2), r = `P_STEP`: (output names, at P, {j: at P_j})."""
    model, at = _point(method, 1.0, beta, p, (*INTENSIVE, "n"))
    stencil = {
        j: _point(method, 1.0, beta, p * (1.0 + j * P_STEP), (*INTENSIVE, "n"))[1]
        for j in (-2, -1, 1, 2)
    }
    return tuple(model._points[POINT].outputs), at, stencil  # noqa: SLF001


def _p_partial(method: str, family: str, t: float, p: float, item: str) -> float:
    """∂o/∂P at constant T of one family at (T, P): the mutation's column (o_T τ' omitted)."""
    provider = _provider(method)
    context = EvaluationContext(method, provider.describe().data_sha256)
    found = evaluate_state(provider, family, (1.0,), t, p, (item,), context)
    assert not isinstance(found, str), found
    return float(found.derivatives[item]["P"])


@pytest.mark.parametrize(
    ("state", "method", "p", "beta", "item"),
    [
        pytest.param(*case, item, id=f"{case[0]}-{case[3]}-{item}")
        for case in P_CASES
        for item in ("enthalpy_flow", *INTENSIVE)
    ],
)
def test_g1_7_p_columns_against_central_differences(
    state: str, method: str, p: float, beta: float, item: str
) -> None:
    """G1.7 as amended by rulings A5 (§13.3): the P column of Ḣ and of each o_p (h, s, v, Z, cp,
    both families) against the fourth-order central difference D4 = (8 (o_1 − o_−1) −
    (o_2 − o_−2)) / (12 r P) of points re-opened at P(1 + j r), r = 2e-3: within 1e-6 rel, the
    worst quoted (`-s`). Mutation: o_T τ' omitted (o_P alone at constant T; Ḣ's from the two
    families' h_P) misses D4 by > 1e-2 rel. A5 fact 5: worst 4.68e-9 (cp_L, TH-C1/C), every
    other pair ≤ 1.54e-10, every non-cp pair ≤ 5.97e-11, Ḣ ≤ 1.08e-11; mutation ≥ 3.66e-2
    (Z_L, TH-C2/E), Ḣ's 0.999 to 1.42."""
    names, at, o = _p_stencil(method, beta, p)
    t = at.temperature
    worst = 0.0
    for k, name in enumerate(names):
        if name.split(".")[-1] != item:
            continue
        central = (
            8.0 * (o[1].values[k] - o[-1].values[k]) - (o[2].values[k] - o[-2].values[k])
        ) / (12.0 * P_STEP * p)
        column = float(at.jacobian[k][2])
        if item == "enthalpy_flow":
            h_l = _p_partial(method, "LIQUID", t, p, "h")
            h_v = _p_partial(method, "VAPOR", t, p, "h")
            mutation = (1.0 - beta) * h_l + beta * h_v
        else:
            mutation = _p_partial(method, name.split(".")[-2], t, p, item)
        error = _rel(column, central)
        worst = max(worst, error)
        print(
            f"\nG1.7 {state} beta {beta} {name}: rel {error:.3e}, mutation "
            f"{_rel(mutation, central):.3e}"
        )
        assert _rel(mutation, central) > MUTATION_REL, name
    assert worst <= P_REL


# -- G1.10 the certificate's rows ---------------------------------------------------------------


def _edge_cases() -> list[tuple[str, str, float, float]]:
    """(state id, method, P, β) at every edge of G1.2's states and the trial states."""
    states = (*REFERENCE["states"], *REFERENCE["trial_states"])
    return [(s["id"], s["method"], s["P"], b) for s in states for b in s["betas"]]


def _checked(method: str, beta: float, p: float, shift: float = 0.0) -> tuple[Any, dict[str, Any]]:
    """The claim as the capture writes it (the empty slot dropped on this route, A4 §12.4)
    and `phase_check`'s rows on check (5)'s state of it, built as `_phase_point` builds it (the
    claim's T moved by `shift` K for the falsifier); the report entry lists the point's
    signature, the stability claim `exact`. Rows keyed by name."""
    solver, found = _point(method, 1.0, beta, p)
    signature = solver.signature(POINT)
    labels = tuple(signature)
    kept = [k for k, n in enumerate(found.phase_amounts) if sum(n) != 0.0]
    roots = found.roots or (None,) * len(labels)
    claim = ClaimedState(
        tuple(signature[k] for k in kept),
        found.temperature,
        p,
        tuple(
            ClaimedSlot(found.phase_models[k], roots[k], tuple(found.phase_amounts[k]))
            for k in kept
        ),
    )
    point = PhasePoint(
        POINT,
        (1.0,),
        claim.temperature + shift,
        p,
        tuple((labels[k], sum(found.phase_amounts[k])) for k in kept),
        ("beta", beta),
        KIND_TOLERANCE["molar_flow"],
        (),
        tuple(slot.n for slot in claim.slots),
    )
    stable = PhaseStabilityEntry("stable", CLAIM_EXACT, None, "", "stable", False, None)
    entry = PointPhaseReport(POINT, "+".join(labels), labels, (), stable)
    provider = _provider(method)
    context = EvaluationContext(method, provider.describe().data_sha256)
    checks = phase_check(provider, point, entry, context)
    return claim, {c.id.rpartition(".")[2]: c for c in checks}


@pytest.mark.parametrize(
    ("state", "method", "p", "beta"), [c for c in _edge_cases() if c[3] in (0.0, 1.0)]
)
def test_g1_10_the_edge_certificate(state: str, method: str, p: float, beta: float) -> None:
    """G1.10 at every edge state: the claim has one slot and binds (opened through
    `open_claimed` on a fresh model, `_off_claim` 0); `spec` passes with value 0.0;
    `saturation` passes with |value| ≤ τ_tm (quoted; measured ≤ 4.8e-14, P3); no row
    `unsupported`."""
    claim, rows = _checked(method, beta, p)
    assert len(claim.slots) == 1
    fresh, substream = _model(method)
    _register(fresh, substream)
    fresh.open_claimed(POINT, (1.0, beta, p), claim)
    assert _off_claim(claim, fresh.evaluate(POINT, (1.0, beta, p))) == 0
    assert rows["spec"].result == "pass" and _bits(rows["spec"].value) == _bits(0.0)
    saturation = rows["saturation"]
    print(f"\nG1.10 {state} beta {beta}: saturation {saturation.value!r}")
    assert saturation.result == "pass"
    assert abs(saturation.value) <= float(REFERENCE["tau_tm"])
    assert [k for k, c in rows.items() if c.result == "unsupported"] == []


@pytest.mark.parametrize(("state", "beta"), [("W-101325", 0.25), ("W-450", 0.25)])
def test_g1_10_an_interior_beta_claims_both_slots(state: str, beta: float) -> None:
    """G1.10 at β 0.25: both slots claimed, `equilibrium` passes, no `saturation` row."""
    w = STATES[state]
    claim, rows = _checked(w["method"], beta, w["P"])
    assert [slot.model for slot in claim.slots] == ["VAPOR", "LIQUID"]
    assert rows["equilibrium"].result == "pass"
    assert "saturation" not in rows


@pytest.mark.parametrize("shift", [1e-5, -1e-5])
@pytest.mark.parametrize(("state", "beta"), [(s, b) for s in ("W-450", "R-327353") for b in (0, 1)])
def test_g1_10_the_claims_t_moved_fails_the_saturation_row(
    state: str, beta: float, shift: float
) -> None:
    """G1.10's falsifier: the claim's T moved by ±1e-5 K fails `saturation`, |value| the
    generator's `saturation_row_at_1e-5_K` to its three quoted digits (2.17e-7 at W-450,
    3.15e-7 at R-327353) and ≥ 21 τ_tm."""
    w = STATES[state]
    _, rows = _checked(w["method"], float(beta), w["P"], shift)
    saturation = rows["saturation"]
    print(f"\nG1.10 {state} beta {beta} T {shift:+} K: saturation {saturation.value!r}")
    assert saturation.result == "fail"
    expected = float(Decimal(w["saturation_row_at_1e-5_K"]))
    assert f"{abs(saturation.value):.2e}" == f"{expected:.2e}"
    assert abs(saturation.value) >= 21 * float(REFERENCE["tau_tm"])
