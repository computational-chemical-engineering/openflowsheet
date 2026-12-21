"""F4-WO5: `cubic.pr-v1` (`methods/cubic_pr.py`) on the phase-model face (`methods/phase_model.py`).

Assertions: the X08 records equal `benchmarks/x08/reference.json`'s `inputs.PR` (X08-WO1, A26's PR
half); X08.A1's PR part (registration §6); the face's derivatives against central differences and
the thermodynamic identities they must satisfy; E-F4-3's `cubic.pr-v1` clause on the M01 records
(N2, CH4) with its mutation; E-F4-1 (iii), the registered difference record against `pr-c1-v1`.
"""

from __future__ import annotations

import json
import math
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import numpy as np
import pytest
import yaml
from compose_support import legacy_lock
from test_schemas_p01 import validator_for

from openflowsheet.methods.convention import (
    ELEMENTAL,
    P_STD,
    T_STD,
    ConventionRefusedError,
    shifts,
)
from openflowsheet.methods.cubic_pr import (
    CubicAnchors,
    CubicParameters,
    CubicPR,
    R,
    cubic_roots,
    parameters_from_records,
)
from openflowsheet.methods.phase_model import LIQUID_LIKE_ABOVE, ln_fugacity, select_roots

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import f4_cubic_difference  # noqa: E402

RECORDS = ROOT / "benchmarks" / "x08" / "components.yaml"
REFERENCE = json.loads((ROOT / "benchmarks" / "x08" / "reference.json").read_text("utf-8"))
INPUTS = REFERENCE["inputs"]["PR"]


def x08_document() -> Mapping[str, Any]:
    loaded: Mapping[str, Any] = yaml.safe_load(RECORDS.read_text(encoding="utf-8"))
    return loaded


def x08_parameters(components: tuple[str, ...]) -> CubicParameters:
    """The X08 records' parameters for `components` (the legacy record file, read directly)."""
    document = x08_document()
    by_id = {row["id"]: row for row in document["components"]}
    kij = {(row["i"], row["j"]): float(row["value"]) for row in document["pr_kij"]}
    pairs = {frozenset(key): value for key, value in kij.items()}

    def value(c: str, name: str) -> float:
        return float(by_id[c]["parameters"][name]["value"])

    return CubicParameters(
        components=components,
        critical_temperature=tuple(value(c, "critical_temperature") for c in components),
        critical_pressure=tuple(value(c, "critical_pressure") for c in components),
        acentric_factor=tuple(value(c, "acentric_factor") for c in components),
        molar_mass=tuple(float(by_id[c]["molecular_weight"]["value"]) for c in components),
        cp_coefficients=tuple(
            tuple(value(c, f"ideal_gas_cp_b{k}") for k in range(5))  # type: ignore[misc]
            for c in components
        ),
        kij=tuple(
            tuple(0.0 if i == j else pairs.get(frozenset((i, j)), 0.0) for j in components)
            for i in components
        ),
    )


# -- X08-WO1: the records ----------------------------------------------------------------------


def test_x08_records_equal_the_reference_inputs() -> None:
    document = x08_document()
    validator = validator_for("component_record")
    assert document["synthetic"] is True
    ids = [row["id"] for row in document["components"]]
    assert ids == INPUTS["components"]
    for row in document["components"]:
        validator.validate(row)
        assert row["synthetic"] is True
    params = x08_parameters(tuple(ids))
    for i, c in enumerate(ids):
        assert params.critical_temperature[i] == float(INPUTS["T_c"][c])
        assert params.critical_pressure[i] == float(INPUTS["P_c"][c])
        assert params.acentric_factor[i] == float(INPUTS["omega"][c])
        assert params.molar_mass[i] == float(INPUTS["M"][c])
        assert params.cp_coefficients[i] == (float(INPUTS["cp_ig_b0"][c]), 0.0, 0.0, 0.0, 0.0)
    held = {f"{row['i']}|{row['j']}": float(row["value"]) for row in document["pr_kij"]}
    assert held == {key: float(value) for key, value in INPUTS["k_ij"].items()}
    assert [row["synthetic"] for row in document["pr_kij"]] == [True] * len(held)
    assert REFERENCE["inputs"]["R"] == repr(R)
    assert (INPUTS["Omega_a"], INPUTS["Omega_b"]) == ("0.45724", "0.07780")
    by_id = {row["id"]: row for row in document["components"]}
    assert by_id["W"]["identifiers"]["inchikey"] == "XLYOFNOQVPJJNP-UHFFFAOYSA-N"


# -- X08.A1, the PR part -----------------------------------------------------------------------


def test_x08_a1_pr_vlle_method_evaluation() -> None:
    ref = REFERENCE["values"]["PR_VLLE"]
    model = CubicPR(x08_parameters(("W", "H")))
    t3, p = float(ref["T3"]), float(ref["P"])
    x_w, x_h, y_w = float(ref["xW_L1"]), float(ref["xH_L2"]), float(ref["yW"])
    n = np.array([[x_w, 1.0 - x_w], [1.0 - x_h, x_h], [y_w, 1.0 - y_w]])
    values = model.evaluate("FLUID", np.full(3, t3), np.full(3, p), n)
    count = values.present.sum(axis=0)
    # L1 and L2 at the smallest root, V at the largest (the registration's roots).
    picked = select_roots(values, np.array([0, 0, count[2] - 1]))
    ln_f = ln_fugacity(picked, np.full(3, p), n)[0]
    worst = max(abs(ln_f[a, i] - ln_f[b, i]) for a, b in ((0, 1), (0, 2), (1, 2)) for i in (0, 1))
    assert worst <= 1e-12
    for k, key in enumerate(("L1", "L2", "V")):
        expected = float(ref[f"rho_{key}"])
        assert abs(picked.rho.value[0, k] - expected) <= 1e-12 * expected
        pi_ref = float(ref[f"Pi_{key}"])
        assert (picked.character[0, k] > LIQUID_LIKE_ABOVE) == (pi_ref > LIQUID_LIKE_ABOVE)
        assert abs(picked.h.value[0, k] - float(ref[f"h_molar_{key}"])) <= 1e-9 * 5e4
    print(f"X08.A1 PR: worst |d ln f| {worst:.3e}")


# -- the face: derivatives and identities ------------------------------------------------------

STATE_T = np.array([300.0, 420.0, 600.0])
STATE_P = np.array([5.0e5, 2.0e6, 1.0e5])
STATE_N = 2.0 * np.array([[0.2, 0.5, 0.3], [0.6, 0.3, 0.1], [0.1, 0.1, 0.8]])
FIELDS = ("ln_phi", "h", "s", "v", "rho")


def _ternary() -> CubicPR:
    params = x08_parameters(("W", "H", "HO"))
    # Non-zero b_1..b_4 for one component so the c_p polynomial's every term is exercised.
    cps = list(params.cp_coefficients)
    cps[1] = (17.0, 1.0, -2.0, 0.5, 0.1)
    return CubicPR(
        CubicParameters(
            params.components,
            params.critical_temperature,
            params.critical_pressure,
            params.acentric_factor,
            params.molar_mass,
            tuple(cps),
            params.kij,
        )
    )


def _fd_error(analytic: np.ndarray, plus: np.ndarray, minus: np.ndarray, step: np.ndarray) -> float:
    fd = (plus - minus) / (2.0 * step)
    scale = np.abs(analytic) + 1e-3 * np.nanmax(np.abs(analytic))
    return float(np.nanmax(np.abs(fd - analytic) / scale))


@pytest.mark.parametrize("name", FIELDS)
def test_face_derivatives_match_central_differences(name: str) -> None:
    model = _ternary()
    base = getattr(model.evaluate("FLUID", STATE_T, STATE_P, STATE_N), name)
    extra = (None,) * (base.value.ndim - 2)

    def at(t: np.ndarray, p: np.ndarray, n: np.ndarray) -> np.ndarray:
        value: np.ndarray = getattr(model.evaluate("FLUID", t, p, n), name).value
        return value

    step_t, step_p = 1e-6 * STATE_T, 1e-6 * STATE_P
    errors = [
        _fd_error(
            base.d_t,
            at(STATE_T + step_t, STATE_P, STATE_N),
            at(STATE_T - step_t, STATE_P, STATE_N),
            step_t[None, :, *extra] if extra else step_t[None, :],
        ),
        _fd_error(
            base.d_p,
            at(STATE_T, STATE_P + step_p, STATE_N),
            at(STATE_T, STATE_P - step_p, STATE_N),
            step_p[None, :, *extra] if extra else step_p[None, :],
        ),
    ]
    for j in range(3):
        step = 1e-6 * STATE_N[:, j]
        plus, minus = STATE_N.copy(), STATE_N.copy()
        plus[:, j] += step
        minus[:, j] -= step
        errors.append(
            _fd_error(
                base.d_n[..., j],
                at(STATE_T, STATE_P, plus),
                at(STATE_T, STATE_P, minus),
                step[None, :, *extra] if extra else step[None, :],
            )
        )
    assert max(errors) <= 1e-6, errors


def test_face_thermodynamic_identities() -> None:
    model = _ternary()
    values = model.evaluate("FLUID", STATE_T, STATE_P, STATE_N)
    x = STATE_N / STATE_N.sum(axis=1, keepdims=True)
    d_n = values.ln_phi.d_n
    # Gibbs-Duhem, symmetry and degree-0 homogeneity of ln φ.
    assert np.nanmax(np.abs(np.einsum("rnij,ni->rnj", d_n, x))) <= 1e-13
    assert np.nanmax(np.abs(d_n - np.swapaxes(d_n, 2, 3))) <= 1e-13
    assert np.nanmax(np.abs(np.einsum("rnij,nj->rni", d_n, STATE_N))) <= 1e-13
    # Gibbs-Helmholtz: Σ x_i ∂ln φ_i/∂T = −h_res/(RT²); Σ x_i ∂ln φ_i/∂P = (v − RT/P)/(RT).
    h_ig = (x * model.ideal_gas(STATE_T)[0]).sum(axis=1)
    h_res = (values.h.value - h_ig) / (R * STATE_T**2)
    gh = np.einsum("rni,ni->rn", values.ln_phi.d_t, x) + h_res
    assert np.nanmax(np.abs(gh) / np.abs(h_res)) <= 1e-12
    v_res = (values.v.value - R * STATE_T / STATE_P) / (R * STATE_T)
    vp = np.einsum("rni,ni->rn", values.ln_phi.d_p, x) - v_res
    assert np.nanmax(np.abs(vp) / np.abs(v_res)) <= 1e-12
    # ∂s/∂T = (∂h/∂T)/T at fixed P, n.
    st = values.s.d_t - values.h.d_t / STATE_T
    assert np.nanmax(np.abs(st) / np.abs(values.s.d_t)) <= 1e-12
    # Absent roots are NaN everywhere; present ones finite.
    assert np.all(np.isfinite(values.h.value[values.present]))
    assert np.all(np.isnan(values.h.value[~values.present]))


def test_w3_r1_7_entropy_column_at_an_exact_zero() -> None:
    """W3-R1-7 (W3-round1-rulings §6): at n_j = +0.0 the ideal-mixing term contributes 0 to
    ∂s/∂n_j; the column is the ideal-gas and residual parts' limit as n_j -> 0, every other
    entry of s is continuous there, and the column of every other field is untouched."""
    model = _ternary()
    zero = STATE_N.copy()
    zero[:, 1] = 0.0
    at_zero = model.evaluate("FLUID", STATE_T, STATE_P, zero)
    s = at_zero.s
    assert np.all(np.isfinite(s.d_n[at_zero.present]))
    # The limit: the column at n_1 = eps * n_tot less the ideal-mixing term there.
    eps = 1e-10
    near = zero.copy()
    near[:, 1] = eps * zero.sum(axis=1)
    off = model.evaluate("FLUID", STATE_T, STATE_P, near)
    total = near.sum(axis=1)
    x = near / total[:, None]
    mixing = -R * (np.log(x[:, 1]) - (x * np.log(x)).sum(axis=1)) / total
    limit = off.s.d_n[..., 1] - mixing[None, :]
    scale = np.nanmax(np.abs(s.d_n), axis=-1)
    assert np.nanmax(np.abs(s.d_n[..., 1] - limit) / scale) <= 1e-8
    # The value and the other columns are continuous at the face (x ln x -> 0).
    assert np.nanmax(np.abs(s.value - off.s.value) / np.abs(s.value)) <= 1e-8
    for k in (0, 2):
        assert np.nanmax(np.abs(s.d_n[..., k] - off.s.d_n[..., k]) / scale) <= 1e-8
    # Every other field is evaluated as before: finite at the zero (no mixing term).
    for name in ("ln_phi", "h", "v", "rho"):
        assert np.all(np.isfinite(getattr(at_zero, name).d_n[at_zero.present]))


def test_roots_are_the_cubics() -> None:
    rng = np.random.default_rng(20261204)
    big_a, big_b = rng.uniform(0.0, 2.0, 2000), rng.uniform(1e-4, 0.3, 2000)
    roots = cubic_roots(big_a, big_b)
    for k in range(2000):
        coefficients = [
            1.0,
            -(1.0 - big_b[k]),
            big_a[k] - 3.0 * big_b[k] ** 2 - 2.0 * big_b[k],
            -(big_a[k] * big_b[k] - big_b[k] ** 2 - big_b[k] ** 3),
        ]
        found = np.roots(coefficients)
        real = np.sort(found[np.abs(found.imag) < 1e-7].real)
        real = real[real > big_b[k]]
        got = roots[k][~np.isnan(roots[k])]
        if len(real) == len(got):
            assert np.allclose(got, real, rtol=1e-7, atol=1e-9), (k, got, real)
        else:  # a near-double root resolved differently by the two methods
            assert len(got) >= 1 and abs(got[-1] - real[-1]) <= 1e-6 * real[-1]


# -- E-F4-3 (A3-a), the cubic.pr-v1 clause -----------------------------------------------------


def _m01() -> tuple[list[tuple[str, Mapping[str, Any]]], CubicParameters]:
    lock = legacy_lock("composed.pr-c1-v1")
    records = [(ident, lock.record(sha)) for ident, sha in lock.components("mixed")]
    return records, parameters_from_records(records)


@pytest.mark.parametrize("component", ["N2", "CH4"])
def test_e_f4_3_cubic_ideal_gas_anchor(component: str) -> None:
    records, params = _m01()
    constants = shifts(CubicAnchors(params), ELEMENTAL, records)
    record = dict(records)[component]
    df_h = float(record["formation"][0]["h"]["value"])
    index = params.components.index(component)
    model = CubicPR(params)
    h_ig = float(model.ideal_gas(np.array([T_STD]))[0][0, index])
    ulp2 = 2.0 * math.ulp(abs(df_h))
    shifted = h_ig + constants.enthalpy[component]
    assert abs(shifted - df_h) <= ulp2
    pure = np.zeros((1, len(params.components)))
    pure[0, index] = 1.0
    values = model.evaluate("FLUID", np.array([T_STD]), np.array([P_STD]), pure)
    vapour = float(values.h.value[int(values.present[:, 0].sum()) - 1, 0])
    departure = (vapour + constants.enthalpy[component]) - df_h
    assert abs(departure) >= 1.0
    # Mutation: anchoring at the vapour root moves the first difference beyond 2 ulp.
    mutated = h_ig + (df_h - vapour)
    assert abs(mutated - df_h) > ulp2
    # The S shift exists (the method provides s); m01 gives no s°, so the datum notice.
    assert component in constants.entropy
    assert any(notice.params["component"] == component for notice in constants.notices)
    print(
        f"E-F4-3 cubic {component}: shifted - Δf h° = {shifted - df_h!r}, departure {departure!r}"
    )


def test_cubic_has_no_native_convention() -> None:
    records, params = _m01()
    with pytest.raises(ConventionRefusedError) as raised:
        shifts(CubicAnchors(params), "PR-C1-ref-v1", records)
    assert raised.value.coded.code == "convention_mismatch"


# -- E-F4-1 (iii) ------------------------------------------------------------------------------


def test_e_f4_1_iii_difference_record_against_pr_c1() -> None:
    ok, summary = f4_cubic_difference.check()
    print(f"E-F4-1 (iii): {summary}")
    assert ok, summary
