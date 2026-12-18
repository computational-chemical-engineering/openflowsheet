"""PRISMA-WO1: the phase model `langmuir-iast-v1` (`methods/isotherm.py`) against the
registered references (`benchmarks/prisma/reference.json`; registration
`docs/derivations/PrISMa-registration.md` §3.3, §6, §7 A1-A8, A18 model side).

The implementation's ln f is `ln_fugacity(values, P, n)` of its own fields; its derivatives of ln f
are those implied by `ln_phi`'s Field (A2). Every state carries the method's components
(CO2, N2, S); a set without N2 entries leaves N2 outside the support (amount 0, NaN fields).
The adsorbates' ideal gas is registration 3.2's (constant c_p, datum 0 at T°, P°), the form of
the composed method's `ideal_gas` (DECISION PRISMA-WO1-1).
"""

from __future__ import annotations

import json
import math
import re
import struct
import sys
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Final, Literal

import numpy as np
import pytest
import yaml

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "tests" / "f5"))

from test_f2_revision_v2 import _patched, _refusal, context  # noqa: E402

from openflowsheet.methods import isotherm  # noqa: E402
from openflowsheet.methods.isotherm import (  # noqa: E402
    KIND,
    AdsorbedMethod,
    IsothermParameters,
    IsothermRefusedError,
    LangmuirIast,
    check_kind,
    spreading_pressure,
)
from openflowsheet.methods.phase_model import Field, PhaseModelValues, ln_fugacity  # noqa: E402
from openflowsheet.phase.labels import confined_components  # noqa: E402
from openflowsheet.phase.multiphase import FaceFlash, flash_face  # noqa: E402
from openflowsheet.registry.tokens import Coded  # noqa: E402
from openflowsheet.revision_v2 import parse, validate  # noqa: E402

type Array = np.ndarray[Any, np.dtype[np.float64]]

REFERENCE: Final = json.loads((ROOT / "benchmarks/prisma/reference.json").read_text("utf-8"))
TOL: Final = REFERENCE["tolerances"]
R: Final = REFERENCE["constants"]["R"]
COMPONENTS: Final = ("CO2", "N2", "S")
GAS_PAIR: Final = ("CO2", "N2")
GAS: Final = REFERENCE["gas"]
SORBENT: Final = REFERENCE["sorbent"]
STATES: Final = {s["id"]: s for s in REFERENCE["phase_model_states"]}
#: Registration 6: Gibbs-Duhem relative to max(1, the column's largest term), symmetry relative
#: to the column's largest entry (A3).
GIBBS_DUHEM: Final = 1e-10
#: Registration 6: V and ρ, relative (A6).
VOLUME_REL: Final = 1e-14
#: The worst errors seen, by assertion (printed with `-s`; logged in docs/PRISMA_DECISIONS.md).
WORST: dict[str, float] = {}


def _record(name: str, error: float) -> float:
    WORST[name] = max(WORST.get(name, 0.0), error)
    return error


def ideal_gas(adsorbates: tuple[str, ...]) -> Any:
    """Registration 3.2's ideal gas in `IdealGas`'s form: h = c_p (T − T°), s = c_p ln(T/T°)."""
    cp = np.array([float(GAS[a]["cp"]) for a in adsorbates])
    t0 = REFERENCE["constants"]["T0"]

    def evaluate(t: Array) -> tuple[Array, Array, Array]:
        t = t[:, None]
        heat_capacity = np.broadcast_to(cp, t.shape[:1] + cp.shape).copy()
        return cp * (t - t0), heat_capacity, cp * np.log(t / t0)

    return evaluate


def parameters(
    name: str,
    *,
    sorbent: str = "S",
    validity: tuple[float, float] | None = None,
    molar_mass: float | None = None,
) -> IsothermParameters:
    """Registration 3.1's set `name` on sorbent S1 (3.2)."""
    entry = REFERENCE["parameter_sets"][name]
    ads = tuple(entry["ads"])
    m_s = float(SORBENT["M"]) if molar_mass is None else molar_mass
    # The sorbent's native datum is zero (registration 14.1): no h_s(T°), s_s(T°) to pass.
    assert float(SORBENT["h_T0"]) == float(SORBENT["s_T0"]) == 0.0
    return IsothermParameters(
        phase=f"SOLID(model={name.lower()})",
        sorbent=sorbent,
        adsorbates=ads,
        q_sat=tuple(float(entry["ads"][a][0]) for a in ads),
        b_ref=tuple(float(entry["ads"][a][1]) for a in ads),
        heat=tuple(float(entry["ads"][a][2]) for a in ads),
        t_ref=float(entry["T_ref"]),
        sorbent_molar_mass=m_s,
        sorbent_cp=m_s * float(SORBENT["cp_mass"]),
        sorbent_density=float(SORBENT["rho"]),
        adsorbate_molar_mass=tuple(float(GAS[a]["M"]) for a in ads),
        validity=validity,
    )


def model(name: str, **kwargs: Any) -> LangmuirIast:
    p = parameters(name, **kwargs)
    return LangmuirIast(p, COMPONENTS, ideal_gas(p.adsorbates))


def evaluate(state: dict[str, Any]) -> tuple[LangmuirIast, PhaseModelValues, Array, Array]:
    m = model(state["set"])
    n = np.array([[float(state["n"].get(c, 0.0)) for c in COMPONENTS]])
    p = np.array([float(state["P"])])
    values = m.evaluate(m.phase, np.array([float(state["T"])]), p, n)
    return m, values, n, p


def support(m: LangmuirIast) -> list[int]:
    return [COMPONENTS.index(c) for c in m.support]


MODEL_STATES: Final = [f"M{i}" for i in range(1, 9)]


@pytest.mark.parametrize("sid", MODEL_STATES)
def test_a1_ln_f(sid: str) -> None:
    """A1: ln f of every support component within 1e-11 of `ln_f`; the sorbent's volume term
    v̂ (P − P°)/(RT) = ln f_s + M_s ψ exactly 0 at M1-M3 (P = P°), nonzero at M4-M8."""
    state = STATES[sid]
    m, values, n, p = evaluate(state)
    assert values.present.tolist() == [[True]]
    ln_f = ln_fugacity(values, p, n)[0, 0]
    for k in support(m):
        error = abs(ln_f[k] - state["ln_f"][COMPONENTS[k]])
        assert _record("A1 ln f abs", error) <= TOL["ln_f_abs"], (sid, COMPONENTS[k], error)
    q = n[:, :-1][:, [COMPONENTS.index(a) for a in m.parameters.adsorbates]] / (
        n[0, -1] * m.parameters.sorbent_molar_mass
    )
    psi = spreading_pressure(q, np.array(m.parameters.q_sat))[0]
    _record("psi rel", abs(psi - state["psi"]) / state["psi"])
    # the volume term's T-derivative −v̂ (P − P°)/(RT²) is exactly 0 iff P = P°
    volume_term = ln_f[2] + m.parameters.sorbent_molar_mass * psi
    if state["P"] == 1e5:
        assert values.ln_phi.d_t[0, 0, 2] == 0.0
        assert abs(volume_term) <= TOL["ln_f_abs"]
    else:
        assert values.ln_phi.d_t[0, 0, 2] != 0.0
        assert abs(volume_term) > TOL["ln_f_abs"]


def _d_ln_f(values: PhaseModelValues, n: Array, p: Array) -> tuple[Array, Array, Array]:
    """∂ln f/∂n (k, j), ∂ln f/∂T, ∂ln f/∂P implied by `ln_phi`'s Field (A2's identities)."""
    total = n[0].sum()
    with np.errstate(divide="ignore"):
        d_n = values.ln_phi.d_n[0, 0] + np.diag(1.0 / n[0]) - 1.0 / total
    return d_n, values.ln_phi.d_t[0, 0], values.ln_phi.d_p[0, 0] + 1.0 / p[0]


@pytest.mark.parametrize("sid", MODEL_STATES)
def test_a2_derivatives(sid: str) -> None:
    """A2: ∂ln f/∂n within 1e-9 of `d_ln_f_d_n` relative to each column's largest entry;
    T ∂ln f/∂T and P ∂ln f/∂P within 1e-9 absolute; adsorbates' ∂ln f/∂P = 0 within 1e-9/P."""
    state = STATES[sid]
    m, values, n, p = evaluate(state)
    d_n, d_t, d_p = _d_ln_f(values, n, p)
    t, pressure = float(state["T"]), float(p[0])
    held = support(m)
    for j in held:
        ref = state["d_ln_f_d_n"][COMPONENTS[j]]
        scale = max(abs(ref[COMPONENTS[k]]) for k in held)
        error = max(abs(d_n[k, j] - ref[COMPONENTS[k]]) for k in held) / scale
        assert _record("A2 d/dn row-rel", error) <= TOL["deriv_row_rel"], (sid, j, error)
    for k in held:
        c = COMPONENTS[k]
        e_t = abs(d_t[k] - state["d_ln_f_d_T"][c]) * t
        e_p = abs(d_p[k] - state["d_ln_f_d_P"][c]) * pressure
        assert _record("A2 T d/dT abs", e_t) <= TOL["deriv_row_rel"], (sid, c, e_t)
        assert _record("A2 P d/dP abs", e_p) <= TOL["deriv_row_rel"], (sid, c, e_p)
        if c != "S":
            assert abs(d_p[k]) <= TOL["deriv_row_rel"] / pressure


@pytest.mark.parametrize("sid", MODEL_STATES)
def test_a3_gibbs_duhem_symmetry(sid: str) -> None:
    """A3: Σ_k n_k ∂ln f_k/∂n_j = 0 within 1e-10 of max(1, the column's largest |n_k ∂ln f_k/∂n_j|)
    (A2's identity adds back terms of size 1; ruling on FINDING PRISMA-WO1-F1) and ∂ln f_k/∂n_j =
    ∂ln f_j/∂n_k within 1e-10 of the column's largest |∂ln f_k/∂n_j|, from the implementation's
    own derivatives."""
    m, values, n, p = evaluate(STATES[sid])
    d_n, _, _ = _d_ln_f(values, n, p)
    held = support(m)
    for j in held:
        terms = [n[0, k] * d_n[k, j] for k in held]
        gd = abs(sum(terms)) / max(1.0, *(abs(x) for x in terms))
        sym = max(abs(d_n[k, j] - d_n[j, k]) for k in held) / max(abs(d_n[k, j]) for k in held)
        assert _record("A3 Gibbs-Duhem", gd) <= GIBBS_DUHEM, (sid, j, gd)
        assert _record("A3 symmetry", sym) <= GIBBS_DUHEM, (sid, j, sym)


def _extensive(field: Field, n: Array) -> tuple[float, Array]:
    """(X = n_tot x, x̄_k = x + n_tot ∂x/∂n_k) of a molar field."""
    total = n[0].sum()
    value = float(field.value[0, 0])
    return total * value, value + total * field.d_n[0, 0]


@pytest.mark.parametrize("sid", MODEL_STATES)
def test_a4_a5_enthalpy_entropy(sid: str) -> None:
    """A4: H, h̄_k within 1e-11 relative to abs(value) + RT; n_tot ∂h/∂T within 1e-9 of `Cp`.
    A5: S, s̄_k within 1e-11 relative to abs(value) + R (DECISION PRISMA-WO1-3)."""
    state = STATES[sid]
    m, values, n, _ = evaluate(state)
    rt = R * float(state["T"])
    held = support(m)
    big_h, h_bar = _extensive(values.h, n)
    big_s, s_bar = _extensive(values.s, n)
    checks = [("A4 H", big_h, state["H"], rt), ("A5 S", big_s, state["S"], R)]
    for k in held:
        c = COMPONENTS[k]
        checks.append(("A4 h_bar", h_bar[k], state["h_bar"][c], rt))
        checks.append(("A5 s_bar", s_bar[k], state["s_bar"][c], R))
    for name, got, ref, floor in checks:
        error = abs(got - ref) / (abs(ref) + floor)
        assert _record(name, error) <= TOL["h_rel"], (sid, name, got, ref)
    cp = n[0].sum() * values.h.d_t[0, 0]
    error = abs(cp - state["Cp"]) / state["Cp"]
    assert _record("A4 Cp rel", error) <= TOL["deriv_row_rel"], (sid, cp)


@pytest.mark.parametrize("sid", MODEL_STATES)
def test_a6_volume_density(sid: str) -> None:
    """A6: V = n_tot v within 1e-14 relative of `V`; ρ = (m_s + Σ n_i M_i)/V within 1e-14."""
    state = STATES[sid]
    m, values, n, _ = evaluate(state)
    volume = n[0].sum() * float(values.v.value[0, 0])
    error_v = abs(volume - state["V"]) / state["V"]
    mass = n[0, 2] * float(SORBENT["M"]) + sum(
        n[0, COMPONENTS.index(a)] * float(GAS[a]["M"]) for a in m.parameters.adsorbates
    )
    error_rho = abs(float(values.rho.value[0, 0]) - mass / state["V"]) / (mass / state["V"])
    assert _record("A6 V rel", error_v) <= VOLUME_REL
    assert _record("A6 rho rel", error_rho) <= VOLUME_REL


@pytest.mark.parametrize("sid", ["X1", "X2"])
def test_a7_outside_the_domain(sid: str) -> None:
    """A7: Σ q/q_sat ≥ 1: `present` False, every field value NaN, no exception."""
    _, values, _, _ = evaluate(STATES[sid])
    assert values.present.tolist() == [[False]]
    for field in (values.ln_phi, values.h, values.s, values.v, values.rho):
        for part in (field.value, field.d_t, field.d_p, field.d_n):
            assert np.isnan(part).all()


def test_a7_nonpositive_amount_absent() -> None:
    """Registration 2.3: an amount of the support ≤ 0 is an absent root, not an exception."""
    m = model("NE")
    n = np.array([[1.0, 0.0, 16.0], [1.0, 1.0, 0.0], [1.0, 1.0, 16.0]])
    values = m.evaluate(m.phase, np.full(3, 310.15), np.full(3, 1e5), n)
    assert values.present.tolist() == [[False, False, True]]


# -- A8: Q8.A7 on the production model (F6) ----------------------------------------------------

A8_COMPONENTS: Final = ("CO2", "sorbent")
A8_M: Final = (float(GAS["CO2"]["M"]), float(SORBENT["M"]))
SORBENT_KG: Final = 2.0
N_SORBENT: Final = SORBENT_KG / A8_M[1]


class IdealVapor:
    """A `split` VAPOR face with ln φ = 0 over the gas components (A8's gas; the enthalpy is not
    read at TP and is left NaN)."""

    def __init__(self, components: tuple[str, ...]) -> None:
        self._components = components

    @property
    def components(self) -> tuple[str, ...]:
        return self._components

    @property
    def fluid_model(self) -> Literal["split", "single"]:
        return "split"

    @property
    def phase_models(self) -> tuple[str, ...]:
        return ("VAPOR",)

    def evaluate(
        self, phase: str, temperature: Array, pressure: Array, n: Array
    ) -> PhaseModelValues:
        points, comps = n.shape
        zero = np.zeros((1, points, comps))
        nan = np.full((1, points), np.nan)
        unread = Field(nan, nan, nan, np.full((1, points, comps), np.nan))
        return PhaseModelValues(
            phase=phase,
            present=np.ones((1, points), dtype=bool),
            character=nan,
            ln_phi=Field(zero, zero, zero, np.zeros((1, points, comps, comps))),
            h=unread,
            s=unread,
            v=unread,
            rho=unread,
        )


class A8Face(AdsorbedMethod):
    """Ideal CO2 gas beside the production isotherm with set A8 (Q8.A7's face)."""

    def __init__(self) -> None:
        p = parameters("A8", sorbent="sorbent")
        isotherm = LangmuirIast(p, A8_COMPONENTS, ideal_gas(p.adsorbates))
        super().__init__(A8_COMPONENTS, IdealVapor(("CO2",)), (isotherm,))

    def describe_method(self) -> SimpleNamespace:
        models = self.phase_model_supports()
        return SimpleNamespace(fluid_model=self.fluid_model, phase_models=models)


def _flash(pressure: float, sorbent: float = N_SORBENT) -> FaceFlash:
    return flash_face(A8Face(), (10.0, sorbent), "TP", pressure, 298.15, A8_M)


@pytest.mark.parametrize(("pressure", "q"), [(1e5, 2.5), (1e4, 0.4545454545454545)])
def test_a8_q8_a7_production(pressure: float, q: float) -> None:
    """A8: q = 2.5 and 0.4545454545454545 mol/kg within 1e-12 relative (F6)."""
    found = _flash(pressure)
    (sorbed,) = [s for s in found.slots if s.model == "SOLID(model=a8)"]
    (gas,) = [s for s in found.slots if s.model == "VAPOR"]
    error = abs(sorbed.n[0] / SORBENT_KG - q) / q
    assert _record("A8 q rel", error) <= TOL["q8a7_rel"], error
    assert struct.pack("<d", gas.n[1]) == struct.pack("<d", 0.0)
    assert abs(sorbed.n[1] - N_SORBENT) / N_SORBENT <= TOL["q8a7_rel"]


def test_a8_dormant_sorbent() -> None:
    """A8 (Q8.A7 C2): a dormant sorbent leaves the adsorbed phase inactive, no record of it."""
    found = _flash(1e5, sorbent=0.0)
    (gas,) = found.slots
    assert struct.pack("<2d", *gas.n) == struct.pack("<2d", 10.0, 0.0)
    report = found.stability
    assert report.witness is None and report.solids == ()
    assert [o.model for o in report.trials] == ["VAPOR"]
    assert not [r for r in (*found.records, *report.records) if "SOLID" in r]


def test_a8_role_conflict() -> None:
    """A8 (Q8.A7 C3): `confined` from the production face's description refuses the sorbent in
    a `solid` substream."""
    confined = confined_components(A8Face().describe_method())  # type: ignore[arg-type]
    assert confined == ("sorbent",)
    derived = replace(context(), confined=frozenset(confined))
    errors, _ = validate(parse(_patched(_refusal("solid_role_conflict_confined"))), derived)
    assert list(errors) == [Coded("solid_role_conflict", {"component": "sorbent"})]


# -- A18 (model side) and the kind ----------------------------------------------------------------


def test_a18_validity() -> None:
    """A18: validity T ∈ [273.15, 473.15] K: 393.15 K evaluates; 500 K is `out_of_domain` with
    what = temperature, the value and the range's ends, its detail in the catalogue's form."""
    m = model("NE", validity=(273.15, 473.15))
    n = np.array([[0.2, 0.05, 16.0]])
    inside = m.evaluate(m.phase, np.array([393.15]), np.array([101325.0]), n)
    assert inside.present.tolist() == [[True]]
    with pytest.raises(IsothermRefusedError) as raised:
        m.evaluate(m.phase, np.array([500.0]), np.array([101325.0]), n)
    params = raised.value.params
    assert raised.value.code == "out_of_domain"
    assert (params["what"], params["value"], params["low"], params["high"]) == (
        "temperature", "500.0", "273.15", "473.15",
    )  # fmt: skip
    catalogue = yaml.safe_load(
        (ROOT / "src/openflowsheet/messages/catalogue/refusals.yaml").read_text("utf-8")
    )
    (entry,) = [e for e in catalogue["entries"] if e["code"] == "out_of_domain"]
    match = re.fullmatch(entry["detail_pattern"], params["detail"])
    assert match is not None and match["value"] == "500.0" and match["high"] == "473.15"


def test_ln_f_finite_near_saturation_at_unequal_capacities() -> None:
    """Review N1: q_sat (1, 1000) mol/kg at q (0.5, 499) mol/kg (Σθ within about 1e-15 of 1)
    puts ψ/q_sat,1 above 709: ln expm1 is taken as x + ln(−expm1(−x)), so ln f stays finite."""
    m = LangmuirIast(
        replace(parameters("NE"), q_sat=(1.0, 1000.0)), COMPONENTS, ideal_gas(GAS_PAIR)
    )
    n = np.array([[1.0, 998.0, 16.0]])  # m_s = 2 kg
    values = m.evaluate(m.phase, np.array([298.15]), np.array([101325.0]), n)
    assert values.present.tolist() == [[True]]
    assert np.isfinite(ln_fugacity(values, np.array([101325.0]), n)[0, 0]).all()


def test_n2_the_psi_newton_cap_is_a_typed_refusal(monkeypatch: pytest.MonkeyPatch) -> None:
    """Review N2: an iterate still moving at the step cap is refused `construct_unavailable`
    (`isotherm:langmuir-iast-v1:psi_newton_cap`, design-lane), never returned; at the
    production cap the same state (N1's, Σθ within about 1e-15 of 1) converges."""
    loading, q_sat = np.array([[0.5, 499.0]]), np.array([1.0, 1000.0])
    assert np.isfinite(spreading_pressure(loading, q_sat)).all()
    monkeypatch.setattr(isotherm, "_NEWTON_STEPS", 1)
    with pytest.raises(IsothermRefusedError) as raised:
        spreading_pressure(loading, q_sat)
    assert (raised.value.code, raised.value.params) == (
        "construct_unavailable",
        {"construct": f"isotherm:{KIND}:psi_newton_cap", "foundation": "design-lane"},
    )


def test_other_kind_refused() -> None:
    """Registration 8, 9.3: an isotherm kind other than `langmuir-iast-v1` is refused."""
    check_kind(KIND)
    with pytest.raises(IsothermRefusedError) as raised:
        check_kind("dual-site-langmuir")
    assert (raised.value.code, raised.value.params) == (
        "construct_unavailable",
        {"construct": "isotherm:dual-site-langmuir", "foundation": "design-lane"},
    )


def test_invalid_parameters_refused() -> None:
    """Registration 1.5: a parameter ≤ 0 where 1.4 requires > 0 is refused at construction."""
    with pytest.raises(ValueError, match="isotherm_q_sat"):
        replace(parameters("NE"), q_sat=(0.0, 6.0))
    with pytest.raises(ValueError, match="isotherm_b_ref"):
        replace(parameters("NE"), b_ref=(-1e-5, 3e-7))
    with pytest.raises(ValueError, match="isotherm_t_ref"):
        replace(parameters("NE"), t_ref=0.0)
    assert not math.isnan(parameters("NE").t_ref)


def test_zz_worst_errors() -> None:
    """Prints the worst error of each assertion (run last in this module)."""
    worst = ", ".join(f"{k} {v:.2e}" for k, v in sorted(WORST.items()))
    print(f"\nPRISMA-WO1 worst errors: {worst}")
