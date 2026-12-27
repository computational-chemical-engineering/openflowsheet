"""F5-S1 (LINE07-slice SL-10, D-S3): the phase service at C = 1 against independent references.

References: FB-04's 50-digit IAPWS-95 values (`benchmarks/f5/fb04/reference.json`, the specifier's
generator) for a superheated and two wet states, and S05's 25-digit `L_ambient` liquid
(`docs/derivations/scripts/s05_reference.json`) for a subcooled one. Neither is produced by the
product. Tolerances: T 3e-9 K (class P), β 1e-10 (FB04 §4); IFT derivatives against central
differences of the same fixed-set solve within 1e-6 relative (FB04.A8, the slice note's risk 3).
Also here: Q1.A1 at its registered states (1e-9 K),
risk 2's 20-pressure table (|ln f_V − ln f_L| at T_σ(P) ≤ O-2's 1e-10), dT/dh = +0.0 at
π = 2, one float path for π = 1 (a discovered point equals the declared one bitwise), and C > 1
refused `construct_unavailable(flash:multicomponent, F5-WO2)`.
"""

from __future__ import annotations

import json
import math
import struct
import sys
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from typing import Any, Final

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "f4"))

from compose_support import SUBSTREAM, legacy_lock, method  # noqa: E402
from material_support import PH, PS, TP, model_of, point  # noqa: E402

from openflowsheet.compiled import EvaluationContext  # noqa: E402
from openflowsheet.material.model import OutputRequest, PhasePolicy, StateInputs  # noqa: E402
from openflowsheet.material.phase_id import PhaseId  # noqa: E402
from openflowsheet.material.point_eval import evaluate_state, extensive  # noqa: E402
from openflowsheet.methods.compose import ComposedProvider, compose  # noqa: E402
from openflowsheet.methods.delegated_face import delegated_face  # noqa: E402
from openflowsheet.phase import (  # noqa: E402
    EquilibriumResult,
    FlashBasis,
    FlashRefusedError,
    flash,
)
from openflowsheet.phase.fixed_set import solve_fixed_set  # noqa: E402

ROOT: Final = Path(__file__).resolve().parents[2]
FB04: Final[dict[str, Any]] = json.loads(
    (ROOT / "benchmarks/f5/fb04/reference.json").read_text(encoding="utf-8")
)
S05: Final[dict[str, Any]] = json.loads(
    (ROOT / "docs/derivations/scripts/s05_reference.json").read_text(encoding="utf-8")
)
WATER: Final = "composed.iapws95-v1"
M: Final = float(FB04["M"])
N: Final = float(FB04["inputs"]["n_H2O"]["double"])
P_IN: Final = float(FB04["inputs"]["P_in"]["double"])
P_OUT: Final = float(FB04["inputs"]["P_out"]["double"])
T_IN: Final = float(FB04["inputs"]["T_in"]["double"])
T_TOL: Final = 3e-9
BETA_TOL: Final = 1e-10
DERIVATIVE_TOL: Final = 1e-6
#: The fixed-set solve's resolution relative to a value (T: about 10 ulp of the π = 1 solve).
RESOLUTION: Final = 1e-12
#: The central differences' relative step, with Richardson on h and 2h: the output change stays
#: far above the solve's noise (at 1e-6, without Richardson, the subcooled dT/dP moves T by 4e-8 K
#: against 1e-12 K of noise: 2.7e-5 relative; at 1e-4, 8.4e-7).
STEP: Final = 1e-3
VAPOR: Final = PhaseId("VAPOR", None, 1)
LIQUID: Final = PhaseId("LIQUID", None, 1)
MOLAR_S: Final = (("s", "molar_entropy"), ("P", "pressure"))
MOLAR_H: Final = (("h", "molar_enthalpy"), ("P", "pressure"))


def _ref(*path: str) -> Decimal:
    node: Any = FB04
    for key in path:
        node = node[key]
    return Decimal(node)


def _water(convention: str | None) -> ComposedProvider:
    return compose(method(WATER), legacy_lock(WATER), SUBSTREAM, convention=convention)


@pytest.fixture(scope="module")
def elemental() -> ComposedProvider:
    return _water("ELEMENTAL-ref-v1")


@pytest.fixture(scope="module")
def native() -> ComposedProvider:
    return _water(None)


def _flash(provider: ComposedProvider, inputs: tuple[float, ...], spec: Any) -> EquilibriumResult:
    return flash(inputs, spec, "method", provider, FlashBasis((M,)))


def _s_in_molar_elemental() -> float:
    """s₁ on the elemental convention, J/(mol K): native plus Δ_s (the FB04 shift)."""
    return float(_ref("inlet", "s_native_molar") + _ref("shift", "Delta_s_molar"))


def _assert_t(found: float, expected: Decimal) -> None:
    error = float(Decimal(found) - expected)
    assert abs(error) <= T_TOL, (found, str(expected), error)


def _assert_beta(result: EquilibriumResult, expected: Decimal) -> None:
    error = float(Decimal(result.fraction(VAPOR)) - expected)
    assert abs(error) <= BETA_TOL, (result.fraction(VAPOR), str(expected), error)


# -- the 50-digit reference ---------------------------------------------------------------------


def test_tp_at_the_superheated_inlet_is_the_methods_tp_flash(elemental: ComposedProvider) -> None:
    result = _flash(elemental, (N, T_IN, P_IN), TP)
    assert result.signature == (VAPOR,)
    assert result.route == "tp_flash"
    assert result.temperature == T_IN
    assert result.fraction(VAPOR) == 1.0
    assert result.stability.claim == "exact"
    assert result.stability.witness is None


def test_ph_and_ps_at_the_superheated_inlet(elemental: ComposedProvider) -> None:
    by_h = _flash(elemental, (N, float(_ref("inlet", "h_mass_elemental")), P_IN), PH)
    by_s = _flash(elemental, (N, _s_in_molar_elemental(), P_IN), MOLAR_S)
    for result in (by_h, by_s):
        assert result.signature == (VAPOR,)
        assert result.route == "one_phase"
        _assert_t(result.temperature, _ref("inlet", "T"))
        assert result.fraction(VAPOR) == 1.0


def test_ps_at_the_wet_isentropic_point(elemental: ComposedProvider) -> None:
    result = _flash(elemental, (N, _s_in_molar_elemental(), P_OUT), MOLAR_S)
    assert result.signature == (VAPOR, LIQUID)
    assert result.route == "saturation"
    _assert_t(result.temperature, _ref("isen", "T"))
    _assert_beta(result, _ref("isen", "beta_VAPOR"))
    error = float(Decimal(result.fraction(LIQUID)) - _ref("isen", "beta_LIQUID"))
    assert abs(error) <= BETA_TOL
    assert result.stability.claim == "exact"
    assert result.stability.active_tm_max <= 1e-10


@pytest.mark.parametrize("where", ["isen", "outlet"])
def test_ph_at_the_wet_points(elemental: ComposedProvider, where: str) -> None:
    result = _flash(elemental, (N, float(_ref(where, "h_mass_elemental")), P_OUT), PH)
    assert result.signature == (VAPOR, LIQUID)
    _assert_t(result.temperature, _ref(where, "T"))
    _assert_beta(result, _ref(where, "beta_VAPOR"))


@pytest.mark.parametrize("convention", ["elemental", "native"])
def test_q1_a1_pure_fluid_degeneracy(convention: str, request: pytest.FixtureRequest) -> None:
    """Q1.A1 as registered: 1 mol/s of water at 101 325 Pa, h at beta 0.25, 0.5 and 0.75 of the
    saturation interval. T is the method's T_sat within 1e-9 K, beta the lever rule's within
    1e-10; between the off-centre points beta differs by 0.5 and T by at most 2e-9 K. T_sat and
    the two saturation enthalpies come from the method's one-phase evaluations, not a flash."""
    provider: ComposedProvider = request.getfixturevalue(convention)
    context = EvaluationContext(WATER, provider.describe().data_sha256)
    pressure = 101325.0

    def at(phase: str, temperature: float, output: str) -> Any:
        return evaluate_state(provider, phase, (1.0,), temperature, pressure, (output,), context)

    t_sat = at("VAPOR", 300.0, "Tsat").values["Tsat"]
    h_vapor, h_liquid = (
        extensive(provider, "h", at(phase, t_sat, "h"), (1.0,))[0] / M
        for phase in ("VAPOR", "LIQUID")
    )
    assert 2.2e6 < h_vapor - h_liquid < 2.3e6
    found = {}
    for beta in (0.25, 0.5, 0.75):
        result = _flash(provider, (1.0, h_liquid + beta * (h_vapor - h_liquid), pressure), PH)
        found[beta] = (result.temperature, result.fraction(VAPOR))
        print(
            f"Q1.A1 {convention} beta {beta}: T - T_sat {result.temperature - t_sat:.3e} K, "
            f"beta error {result.fraction(VAPOR) - beta:.3e}"
        )
        assert result.signature == (VAPOR, LIQUID)
        assert abs(result.temperature - t_sat) <= 1e-9
        assert abs(result.fraction(VAPOR) - beta) <= 1e-10
    assert abs(found[0.75][1] - found[0.25][1] - 0.5) <= 1e-10
    assert abs(found[0.75][0] - found[0.25][0]) <= 2e-9


@pytest.mark.parametrize("spec", ["PH", "PS"])
def test_the_subcooled_liquid_against_s05(native: ComposedProvider, spec: str) -> None:
    """S05's `L_ambient` (300 K, 1e5 Pa, native molar h and s at 25 digits)."""
    state = S05["tp_states"]["L_ambient"]
    value = float(state["h"] if spec == "PH" else state["s"])
    result = _flash(native, (1.0, value, float(state["P"])), MOLAR_H if spec == "PH" else MOLAR_S)
    assert result.signature == (LIQUID,)
    _assert_t(result.temperature, Decimal(state["T"]))
    assert result.fraction(VAPOR) == 0.0


# -- risk 2 and O-2 -----------------------------------------------------------------------------


def test_risk_2_the_saturation_equality_at_twenty_pressures(elemental: ComposedProvider) -> None:
    """|ln f_V − ln f_L| at the method's T_σ(P), 20 pressures log-spaced over FB-04's range."""
    context = EvaluationContext(WATER, elemental.describe().data_sha256)
    worst = 0.0
    print("\nrisk 2: P [Pa], T_sigma [K], |ln f_V - ln f_L|")
    for k in range(20):
        pressure = P_OUT * (P_IN / P_OUT) ** (k / 19)
        found = evaluate_state(elemental, "VAPOR", (1.0,), 300.0, pressure, ("Tsat",), context)
        temperature = found.values["Tsat"]
        ln_phi = [
            evaluate_state(
                elemental, phase, (1.0,), temperature, pressure, ("lnphi_H2O",), context
            ).values["lnphi_H2O"]
            for phase in ("VAPOR", "LIQUID")
        ]
        gap = abs(ln_phi[0] - ln_phi[1])
        worst = max(worst, gap)
        print(f"  {pressure:.6e} {temperature:.12f} {gap:.3e}")
    print(f"risk 2: max {worst:.3e} (O-2 bound 1e-10)")
    assert worst <= 1e-10


# -- derivatives (IFT against central differences) -----------------------------------------------

#: (name, convention, inputs, spec): a superheated, a wet and a subcooled state.
DERIVATIVE_STATES: Final = (
    ("superheated", "elemental", (N, float(FB04["inlet"]["h_mass_elemental"]), P_IN), PH),
    ("wet", "elemental", (N, None, P_OUT), MOLAR_S),
    (
        "subcooled",
        "native",
        (1.0, float(S05["tp_states"]["L_ambient"]["h"]), 1.0e5),
        MOLAR_H,
    ),
)


@pytest.mark.parametrize("case", DERIVATIVE_STATES, ids=[c[0] for c in DERIVATIVE_STATES])
def test_ift_derivatives_against_central_differences(
    elemental: ComposedProvider, native: ComposedProvider, case: Any
) -> None:
    name, convention, inputs, spec = case
    provider = elemental if convention == "elemental" else native
    if inputs[1] is None:
        inputs = (inputs[0], _s_in_molar_elemental(), inputs[2])
    result = _flash(provider, inputs, spec)
    context = EvaluationContext(provider.describe().provider_id, provider.describe().data_sha256)
    rows = (result.temperature_row, *result.amount_rows)
    amounts = tuple(sum(outlet.n) for outlet in result.phases)
    worst, vanishing = 0.0, 0
    for j, x in enumerate(inputs):
        step = STEP * abs(x)

        def central(h: float, j: int = j) -> tuple[float, ...]:
            up = solve_fixed_set(
                provider, result.signature, _moved(inputs, j, h), spec, (M,), context
            )
            down = solve_fixed_set(
                provider, result.signature, _moved(inputs, j, -h), spec, (M,), context
            )
            ups, downs = (up.temperature, *up.amounts), (down.temperature, *down.amounts)
            return tuple((a - b) / (2.0 * h) for a, b in zip(ups, downs, strict=True))

        # Richardson on h and 2h: the O(h²) term cancels, leaving O(h⁴) and the solve's noise.
        fine, coarse = central(step), central(2.0 * step)
        richardson = tuple((4.0 * f - c) / 3.0 for f, c in zip(fine, coarse, strict=True))
        for row, difference, value in zip(
            rows, richardson, (result.temperature, *amounts), strict=True
        ):
            if row[j] == 0.0 and difference == 0.0:
                continue
            if abs(difference) * step <= RESOLUTION * abs(value):
                # A derivative that vanishes analytically (dT/dn at an intensive spec): the
                # difference is the solve's rounding noise, so both sides are held to it.
                assert abs(row[j]) * step <= RESOLUTION * abs(value), (name, j, row[j])
                vanishing += 1
                continue
            error = abs(row[j] - difference) / abs(difference)
            worst = max(worst, error)
            assert error <= DERIVATIVE_TOL, (name, j, row[j], difference)
    print(
        f"\nIFT vs central differences at {name}: max relative error {worst:.2e}"
        f" ({vanishing} vanishing entries held to {RESOLUTION:g} of the value)"
    )


def _moved(inputs: tuple[float, ...], j: int, step: float) -> tuple[float, ...]:
    return tuple(x + step if i == j else x for i, x in enumerate(inputs))


def test_dt_dh_is_exactly_plus_zero_at_two_phases(elemental: ComposedProvider) -> None:
    result = _flash(elemental, (N, float(_ref("isen", "h_mass_elemental")), P_OUT), PH)
    assert result.signature == (VAPOR, LIQUID)
    for value in result.temperature_row[:2]:
        assert struct.pack("<d", value) == struct.pack("<d", 0.0)
    assert result.temperature_row[2] > 0.0  # dT_σ/dP


# -- one π = 1 path, and the refusals ------------------------------------------------------------


@pytest.mark.parametrize("spec", [TP, PH, PS], ids=["TP", "PH", "PS"])
def test_a_discovered_one_phase_point_is_the_declared_one_bitwise(spec: Any) -> None:
    """D-S3: π = 1 has one solver; the opened point evaluates the declared-phase path."""
    model = model_of(WATER)
    outputs = OutputRequest(per_phase=("h", "v", "n"), mixture=("T", "enthalpy_flow"))
    point(model, "declared", spec, "VAPOR", 1, outputs)
    model.state_point(
        "found",
        StateInputs((("found_n0",),), ("found_a", "found_b")),
        spec,
        SUBSTREAM,
        PhasePolicy("method", "equilibrium"),
        outputs,
    )
    inputs = {
        "T": (N, T_IN, P_IN),
        "h": (N, float(_ref("inlet", "h_mass_elemental")), P_IN),
        "s": (N, _s_in_molar_elemental() / M, P_IN),
    }[spec[0][0]]
    opened = model.open("found", inputs)
    assert opened.signature == (VAPOR,)
    declared = model.evaluate("declared", inputs)
    found = model.evaluate("found", inputs)
    vapour = [i for i, o in enumerate(found_outputs(outputs)) if not o.startswith("LIQUID.")]
    assert [found.values[i] for i in vapour] == list(declared.values)
    assert [found.jacobian[i] for i in vapour] == list(declared.jacobian)
    assert found.temperature == declared.temperature
    liquid = [i for i, o in enumerate(found_outputs(outputs)) if o.startswith("LIQUID.")]
    for i in liquid:
        assert struct.pack("<d", found.values[i]) == struct.pack("<d", 0.0)
        assert all(struct.pack("<d", d) == struct.pack("<d", 0.0) for d in found.jacobian[i])


def found_outputs(outputs: OutputRequest) -> tuple[str, ...]:
    return tuple(outputs.mixture) + tuple(
        f"{family}.{item}" for family in ("VAPOR", "LIQUID") for item in outputs.per_phase
    )


def test_more_than_one_component_is_refused() -> None:
    """A delegating method at C > 1 without a delegated face (here wilson-ig-v2 described as
    vapour-only, a test-local stub: every registered C > 1 method has a face) is refused."""
    provider = _without_face(_two_component())
    assert delegated_face(provider) is None
    count = len(provider.describe().components)
    inputs = (*(1.0 for _ in range(count)), 300.0, 1.0e5)
    masses = tuple(0.03 for _ in range(count))
    with pytest.raises(FlashRefusedError) as raised:
        flash(inputs, TP, "method", provider, FlashBasis(masses))
    assert raised.value.coded.code == "construct_unavailable"
    assert dict(raised.value.coded.params) == {
        "construct": "flash:multicomponent",
        "foundation": "F5-WO2",
    }


def test_more_than_one_component_with_a_face_flashes() -> None:
    """The twin: wilson-ig-v2 at C > 1 has a delegated face and flashes (note 5.3 last bullet)."""
    provider = _two_component()
    assert delegated_face(provider) is not None
    count = len(provider.describe().components)
    inputs = (*(1.0 for _ in range(count)), 300.0, 1.0e5)
    result = flash(inputs, TP, "method", provider, FlashBasis(tuple(0.03 for _ in range(count))))
    assert result.signature == (LIQUID,)
    assert result.temperature == 300.0
    assert all(math.isfinite(x) for row in result.amount_rows for x in row)


def _two_component() -> ComposedProvider:
    identifier = "composed.wilson-ig-v2"
    provider = compose(method(identifier), legacy_lock(identifier), SUBSTREAM)
    assert len(provider.describe().components) > 1
    return provider


def _without_face(provider: ComposedProvider) -> ComposedProvider:
    """`provider` whose description keeps only its VAPOR model: no delegated face."""
    description = provider.describe_method()
    vapour = tuple(model for model in description.phase_models if model.phase == "VAPOR")
    return ComposedProvider(
        provider._delegate,
        provider._capabilities,
        replace(description, phase_models=vapour),
        provider._adapter,
    )


def test_isentropic_beta_is_finite_and_inside(elemental: ComposedProvider) -> None:
    result = _flash(elemental, (N, _s_in_molar_elemental(), P_OUT), MOLAR_S)
    assert all(math.isfinite(x) for row in result.amount_rows for x in row)
    assert 0.0 < result.fraction(VAPOR) < 1.0
