"""F5-W1: the tangent-plane test at C > 1 and the trial set `F5-trials-v1` (ADR 0064 D2, D7).

Assertions (`docs/roadmap/foundation-rulings.md` Q5; registration X08 §3, §6; reference values
`benchmarks/x08/reference.json`): the MG and SL inputs equal `inputs.MG`, `inputs.SL`; X08.A1's
MG part; Q5.A1 (SYN-001's closed forms), A2 (pure solid), A3 (witness recheck), A4 (converged
states), A5 (claim text), A6 (near-critical against near-spinodal), A7 and X08.A8 (the MG feeds),
A10 (a)'s service-level half and (b). Numbers are logged in `docs/F5_DECISIONS.md` (F5-W1).
"""

from __future__ import annotations

import ast
import json
import sys
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import x08_methods as xm  # noqa: E402

from openflowsheet.methods.cubic_pr import CubicParameters, CubicPR  # noqa: E402
from openflowsheet.phase.stability import (  # noqa: E402
    CLAIM_LOCAL,
    LOCAL_LIMITATION,
    NEAR_BAND,
    ActivePhase,
    TangentPlaneReport,
    stability_matrix,
    tangent_plane,
)
from openflowsheet.phase.trials import TRIAL_SET_ID, WILSON_SKIPPED, k_values  # noqa: E402
from openflowsheet.phase.types import CLAIM_EXACT  # noqa: E402
from openflowsheet.verify.tangent_plane import recheck_witness  # noqa: E402

ROOT: Final = Path(__file__).resolve().parents[2]
REFERENCE: Final = json.loads((ROOT / "benchmarks" / "x08" / "reference.json").read_text("utf-8"))
INPUTS: Final = REFERENCE["inputs"]
VALUES: Final = REFERENCE["values"]
MG_MODELS: Final = ("VAPOR", "LIQUID")


def _pr(components: tuple[str, ...]) -> CubicPR:
    """`cubic.pr-v1` on X08's PR inputs (`tests/f4/test_cubic_pr.py` pins the records to them)."""
    pr = INPUTS["PR"]
    kij = {frozenset(key.split("|")): float(value) for key, value in pr["k_ij"].items()}
    return CubicPR(
        CubicParameters(
            components=components,
            critical_temperature=tuple(float(pr["T_c"][c]) for c in components),
            critical_pressure=tuple(float(pr["P_c"][c]) for c in components),
            acentric_factor=tuple(float(pr["omega"][c]) for c in components),
            molar_mass=tuple(float(pr["M"][c]) for c in components),
            cp_coefficients=tuple(
                (float(pr["cp_ig_b0"][c]), 0.0, 0.0, 0.0, 0.0) for c in components
            ),
            kij=tuple(
                tuple(0.0 if i == j else kij.get(frozenset((i, j)), 0.0) for j in components)
                for i in components
            ),
        )
    )


def _liquid_feed(method: Any, z_a: float, t: float, p: float) -> TangentPlaneReport:
    return tangent_plane(method, t, p, [ActivePhase("LIQUID", (z_a, 1.0 - z_a))], MG_MODELS)


# -- the test-only methods --------------------------------------------------------------------


def test_mg_and_sl_inputs_equal_the_reference() -> None:
    mg, sl = INPUTS["MG"], INPUTS["SL"]
    assert tuple(mg["components"]) == xm.MG_COMPONENTS
    for name, held in (("M", xm.MG_M), ("cp", xm.MG_CP), ("L", xm.MG_L), ("T_b", xm.MG_TB),
                       ("v_L", xm.MG_VL)):  # fmt: skip
        assert tuple(float(mg[name][c]) for c in xm.MG_COMPONENTS) == held, name
    assert float(mg["A_margules"]) == xm.MG_A
    assert float(mg["P_r"]) == xm.MG_PR
    assert float(INPUTS["R"]) == xm.R
    assert float(INPUTS["T_ref"]) == xm.T_STD
    assert float(INPUTS["P_ref"]) == xm.P_STD
    assert tuple(sl["components"]) == xm.SL_COMPONENTS
    assert float(sl["dh_fus"]) == xm.SL_DH_FUS
    assert float(sl["T_m"]) == xm.SL_TM


@pytest.mark.parametrize("phase", MG_MODELS)
def test_mg_face_derivatives_match_central_differences(phase: str) -> None:
    method = xm.mg()
    t, p, n = np.array([330.0]), np.array([1.3e5]), np.array([[0.3, 0.9]])
    base = method.evaluate(phase, t, p, n)
    worst = 0.0
    for name in ("ln_phi", "h", "s", "v", "rho"):
        field = getattr(base, name)
        for axis, (dt, dp, dn) in enumerate(
            [(1e-3, 0.0, None), (0.0, 1.0, None), *((0.0, 0.0, j) for j in range(2))]
        ):
            step_n = np.zeros_like(n)
            if dn is not None:
                step_n[0, dn] = 1e-6
            plus = getattr(method.evaluate(phase, t + dt, p + dp, n + step_n), name).value
            minus = getattr(method.evaluate(phase, t - dt, p - dp, n - step_n), name).value
            width = 2.0 * (dt + dp + (1e-6 if dn is not None else 0.0))
            numeric = (plus - minus) / width
            analytic = (field.d_t, field.d_p, field.d_n[..., 0], field.d_n[..., 1])[axis]
            scale = np.maximum(np.abs(analytic), 1e-3 * (np.abs(field.value) + 1.0))
            worst = max(worst, float(np.max(np.abs(numeric - analytic) / scale)))
    assert worst < 1e-6


def test_x08_a1_mg_method_evaluation_at_the_binodal() -> None:
    lle = VALUES["MG_LLE"]
    x_i, x_ii = float(lle["xA_I"]), float(lle["xA_II"])
    method = xm.mg()
    t, p = np.array([300.0]), np.array([1e5])
    n = np.array([[x_i, 1.0 - x_i], [x_ii, 1.0 - x_ii]])
    values = method.evaluate("LIQUID", np.repeat(t, 2), np.repeat(p, 2), n)
    ln_f = np.log(n) + values.ln_phi.value[0] + np.log(1e5)
    assert float(np.max(np.abs(ln_f[0] - ln_f[1]))) <= 1e-12
    for got, key in zip(values.rho.value[0], ("rho_I", "rho_II"), strict=True):
        assert abs(got / float(lle[key]) - 1.0) <= 1e-12
    activity = n[0, 0] * np.exp(xm.MG_A * n[0, 1] ** 2)
    assert abs(activity - float(lle["activity"])) <= 1e-12


# -- Q5.A1: SYN-001's closed forms ------------------------------------------------------------

#: Six SYN-001 states, equimolar at P_r: bubble 347.44 K, dew 374.27 K (SYN-001.md).
SYN_STATES: Final = (330.0, 340.0, 355.0, 365.0, 380.0, 390.0)


def test_q5_a1_ideal_closed_form() -> None:
    method = xm.syn001()
    z = (1.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0)
    signs = set()
    for t in SYN_STATES:
        k, source = k_values(method, t, 1e5, np.array(z))
        assert source == "composition_free_k"
        assert k is not None
        liquid = tangent_plane(method, t, 1e5, [ActivePhase("LIQUID", z)], MG_MODELS)
        vapour = tangent_plane(method, t, 1e5, [ActivePhase("VAPOR", z)], MG_MODELS)
        tm_v = 1.0 - float(np.dot(z, k))
        tm_l = 1.0 - float(np.dot(z, 1.0 / k))
        (found_v,) = [
            o.tm for o in liquid.trials if o.model == "VAPOR" and o.trial == "wilson_vapour"
        ]
        (found_l,) = [
            o.tm for o in vapour.trials if o.model == "LIQUID" and o.trial == "wilson_liquid"
        ]
        assert abs(found_v - tm_v) <= 1e-13
        assert abs(found_l - tm_l) <= 1e-13
        assert all(o.reached == 0 for o in liquid.trials if o.model == "LIQUID")
        # Rachford-Rice end signs: f(0) = Σ z K − 1, f(1) = 1 − Σ z/K
        assert (liquid.result == "fail") == (float(np.dot(z, k)) > 1.0)
        assert (vapour.result == "fail") == (float(np.dot(z, 1.0 / k)) > 1.0)
        for report in (liquid, vapour):
            if report.result == "pass":
                assert report.claim_level == CLAIM_EXACT
                assert report.limitation is None
        signs.add(tm_v > 0.0)
    assert signs == {True, False}


# -- Q5.A2: the pure solid; SL's registered tm_S ----------------------------------------------


def _tm_solid(
    method: xm.PureSolidMethod, t: float, x: tuple[float, float], solid: str
) -> TangentPlaneReport:
    return tangent_plane(method, t, 1e5, [ActivePhase("LIQUID", x)], ("LIQUID", f"SOLID({solid})"))


def test_q5_a2_pure_solid() -> None:
    method = xm.sl(("W", "X"), "W", 6009.5, 273.15)
    x = (0.95, 0.05)
    expected = 267.955774920

    def tm(t: float) -> float:
        report = _tm_solid(method, t, x, "W")
        assert report.claim_level in (CLAIM_EXACT, None)
        ((_model, value),) = report.solids
        return value

    low, high = tm(expected - 0.01), tm(expected + 0.01)
    assert low < 0.0 < high
    assert min(abs(low), abs(high)) > 10 * NEAR_BAND[1]
    a, b = expected - 0.01, expected + 0.01
    fa, fb = low, high
    for _ in range(50):  # secant on the implementation's tm_S
        c = b - fb * (b - a) / (fb - fa)
        a, fa, b, fb = b, fb, c, tm(c)
        if abs(b - a) < 1e-12:
            break
    assert abs(b - expected) <= 1e-9
    report = _tm_solid(method, expected + 0.01, x, "W")
    assert report.result == "pass" and report.claim_level == CLAIM_EXACT
    assert report.records == (WILSON_SKIPPED,)
    failing = _tm_solid(method, expected - 0.01, x, "W")
    assert failing.result == "fail" and failing.witness is not None
    assert failing.witness.trial == "pure_solid"


def test_sl_dilution_tm_solid() -> None:
    sl = VALUES["SL_DILUTION"]
    method = xm.sl()
    for n_sw, key in ((1.5, None), (3.0, "tm_S_at_to")):
        report = _tm_solid(method, 300.0, (n_sw, 1.0), "S")
        ((_model, value),) = report.solids
        expected = float(sl["at_from"]["tm_S_one_liquid"] if key is None else sl[key])
        assert abs(value - expected) <= 1e-13
    assert abs(method.ln_x_sat(300.0) - float(sl["ln_x_sat"])) <= 1e-14


# -- Q5.A3, A7, X08.A8: the MG feeds -----------------------------------------------------------

FEEDS: Final = VALUES["MG_FEEDS"]


@pytest.mark.parametrize("feed", FEEDS, ids=[f["id"] for f in FEEDS])
def test_x08_a8_feeds(feed: dict[str, Any]) -> None:
    z_a, t, p = float(feed["zA"]), float(feed["T"]), float(feed["P"])
    method = xm.mg()
    report = _liquid_feed(method, z_a, t, p)
    assert report.result == feed["result"]
    assert report.tm_min is not None
    assert abs(report.tm_min - float(feed["tm_min"])) <= 1e-8
    assert not NEAR_BAND[0] <= abs(report.tm_min) <= NEAR_BAND[1]
    assert not report.near_threshold
    assert report.trial_set == TRIAL_SET_ID
    if feed["tmL_min"] == "all trivial":
        assert all(o.reached == 0 for o in report.trials if o.model == "LIQUID")
    if feed["result"] == "fail":
        witness = report.witness
        assert witness is not None
        assert abs(report.tm_min) >= 1e-6  # Q5.A4's unstable feeds
        assert abs(witness.tm - float(feed["tm_min"])) <= 1e-8
        if feed["W_A_liquid"] != "none":
            w = np.array(witness.w)
            assert abs(w[0] / w.sum() - float(feed["W_A_liquid"])) <= 1e-8
        fresh = xm.mg()  # Q5.A3: a fresh provider
        check = recheck_witness(
            fresh, t, p, ("LIQUID", (z_a, 1.0 - z_a), None),
            (witness.w, witness.model, witness.root), witness.tm,
        )  # fmt: skip
        assert check.passed and check.error <= 1e-12
        # one W component perturbed (the first factor that makes tm* > 0) fails the recheck
        for factor in (10.0, 0.1, 100.0, 0.01):
            bad = (witness.w[0] * factor, witness.w[1])
            rebad = recheck_witness(
                fresh, t, p, ("LIQUID", (z_a, 1.0 - z_a), None), (bad, witness.model, None),
                witness.tm,
            )  # fmt: skip
            if rebad.tm > 0.0:
                break
        assert rebad.tm > 0.0 and not rebad.passed
    else:
        assert report.witness is None
        assert report.claim_level == CLAIM_LOCAL


# -- Q5.A4: registered converged states --------------------------------------------------------


def test_q5_a4_mg_lle_state() -> None:
    lle = VALUES["MG_LLE"]
    x_i, x_ii = float(lle["xA_I"]), float(lle["xA_II"])
    report = tangent_plane(
        xm.mg(), 300.0, 1e5,
        [ActivePhase("LIQUID", (x_i, 1.0 - x_i)), ActivePhase("LIQUID", (x_ii, 1.0 - x_ii))],
        MG_MODELS,
    )  # fmt: skip
    assert report.result == "pass"
    assert {o.reached for o in report.trials if o.model == "LIQUID"} == {0, 1}
    assert report.tm_min is not None
    assert abs(report.tm_min - float(VALUES["MG_LL"]["tmV_at_LL"])) <= 1e-8


def test_q5_a4_pr_lle_state() -> None:
    ll = VALUES["PR_LL300"]
    x_w, x_h = float(ll["xW_L1"]), float(ll["xH_L2"])
    report = tangent_plane(
        _pr(("W", "H")), 300.0, 5e5,
        [ActivePhase("FLUID", (x_w, 1.0 - x_w)), ActivePhase("FLUID", (1.0, x_h))],
        ("FLUID",),
    )  # fmt: skip
    assert report.result == "pass"
    assert report.claim_level == CLAIM_LOCAL
    # every trial reaches an active phase; near_pure[W] the aqueous one. None: STAB1's job 2
    # runs and is superseded, recorded in the trials only (64-l item 2, 64-n; re-taken on
    # wp/STAB1, ADR 0080 D4); result and tm_min unchanged
    assert {o.reached for o in report.trials} == {0, 1, None}
    (aqueous,) = [o for o in report.trials if o.trial == "near_pure[W]"]
    assert aqueous.reached == 1
    assert report.lambda_min > 1e-4


# -- Q5.A5: claim text -------------------------------------------------------------------------


def test_q5_a5_claim_text() -> None:
    local = _liquid_feed(xm.mg(), 0.1, 300.0, 1e5)
    assert local.result == "pass" and local.claim_level == CLAIM_LOCAL
    assert local.limitation == LOCAL_LIMITATION == "local search; global stability not established"
    assert local.trial_set == TRIAL_SET_ID
    exact = tangent_plane(xm.syn001(), 330.0, 1e5, [ActivePhase("LIQUID", (1, 1, 1))], MG_MODELS)
    assert exact.result == "pass" and exact.claim_level == CLAIM_EXACT
    assert exact.limitation is None
    unsupported = _near(2.0, 0.501)
    assert unsupported.result == "unsupported" and unsupported.reason == "near_critical"
    assert unsupported.claim_level is None and "pass" not in unsupported.reason


# -- Q5.A6: near-critical against near-spinodal ------------------------------------------------


def _near(a: float, z1: float, *, forced: bool = False) -> TangentPlaneReport:
    method = xm.mg(a, ("LIQUID",))
    starts = [("at_z", np.array([z1, 1.0 - z1]))] if forced else None
    return tangent_plane(
        method, 300.0, 1e5, [ActivePhase("LIQUID", (z1, 1.0 - z1))], ("LIQUID",), starts=starts
    )


@pytest.mark.parametrize(
    ("a", "z1", "lam", "c3"),
    [
        (2.0, 0.501, 4.000000e-6, 4.000008e-3),
        (2.4, 0.29585, 5.0668e-5, -0.894563),
        (2.0, 0.3, 0.16, None),
    ],
)
def test_q5_a6_closed_forms(a: float, z1: float, lam: float, c3: float | None) -> None:
    z2 = 1.0 - z1
    found_lam, u, found_c3 = stability_matrix(xm.mg(a, ("LIQUID",)), "LIQUID", 300.0, 1e5,
                                              np.array([z1, z2]), None)  # fmt: skip
    assert abs(found_lam - (1.0 - 2.0 * a * z1 * z2)) <= 1e-12
    assert abs(found_lam - lam) <= 5e-6 * lam
    assert np.allclose(u, np.array([np.sqrt(z2), -np.sqrt(z1)]), atol=1e-12)
    assert abs(found_c3 - (z1 - z2) / np.sqrt(z1 * z2)) <= 1e-4
    if c3 is not None:
        assert abs(found_c3 - c3) <= 1e-4


def test_q5_a6_classification() -> None:
    nc = _near(2.0, 0.501)
    assert nc.result == "unsupported" and nc.reason == "near_critical"
    assert all(o.reached == 0 for o in nc.trials)
    ns = _near(2.4, 0.29585)
    assert ns.result == "fail" and ns.witness is not None
    forced = _near(2.4, 0.29585, forced=True)
    assert forced.result == "unsupported" and forced.reason == "near_spinodal"
    control = _near(2.0, 0.3)
    assert control.result == "pass"
    for report in (nc, ns, control):
        assert report.tm_min is None or not NEAR_BAND[0] <= abs(report.tm_min) <= NEAR_BAND[1]


# -- Q5.A10: FLUID roots -----------------------------------------------------------------------


def test_q5_a10_a_service_level_root_witness() -> None:
    water = _pr(("W",))
    t = float(VALUES["PR_WATER_SAT"]["T_sat"]) + 5.0
    p = 101325.0
    values = water.evaluate("FLUID", np.array([t]), np.array([p]), np.array([[1.0]]))
    assert values.present[:, 0].all()
    ln_phi = values.ln_phi.value[:, 0, 0]
    liquid, vapour = 0, 2
    assert values.character[liquid, 0] > 1.0 > values.character[vapour, 0]
    held = [ActivePhase("FLUID", (1.0,), root=liquid)]
    report = tangent_plane(water, t, p, held, ("FLUID",))
    assert report.result == "fail" and report.witness is not None
    assert report.witness.root == vapour and report.witness.w == (1.0,)
    assert abs(report.witness.tm - (ln_phi[vapour] - ln_phi[liquid])) <= 1e-12
    assert 0.1 < abs(report.witness.tm) < 0.3
    check = recheck_witness(
        _pr(("W",)), t, p, ("FLUID", (1.0,), liquid), ((1.0,), "FLUID", vapour), report.witness.tm
    )
    assert check.passed
    mutated = tangent_plane(water, t, p, held, ("FLUID",), root_rule=False)
    assert mutated.result == "pass" and mutated.witness is None
    assert all(o.reached == 0 for o in mutated.trials)


def test_q5_a10_b_two_distinct_minima() -> None:
    """PR-LL300's feed (W/H, z_W = 0.5, 300 K, 5e5 Pa) as one FLUID: the trials reach two
    distinct non-trivial minima (hexane-rich and aqueous); ι is the lower tm* (DECISION F5-W1-7)."""
    report = tangent_plane(
        _pr(("W", "H")), 300.0, 5e5, [ActivePhase("FLUID", (0.5, 0.5))], ("FLUID",)
    )
    assert report.result == "fail"
    assert len(report.minima) == 2
    compositions = sorted(float(m.composition[0]) for m in report.minima)
    assert compositions[0] < 0.1 and compositions[1] > 0.99
    assert report.iota == min(m.tm for m in report.minima)
    assert report.witness is not None and report.witness.tm == report.iota


# -- the verifier is independent ---------------------------------------------------------------


def test_verifier_recheck_imports_nothing_of_phase() -> None:
    source = (ROOT / "src" / "openflowsheet" / "verify" / "tangent_plane.py").read_text("utf-8")
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.ImportFrom):
            assert not (node.module or "").startswith("openflowsheet.phase")
        elif isinstance(node, ast.Import):
            assert not any(alias.name.startswith("openflowsheet.phase") for alias in node.names)


def test_k_sources() -> None:
    z = np.array([0.5, 0.5])
    assert k_values(xm.mg(), 300.0, 1e5, z)[1] == "Psat/P"
    assert k_values(_pr(("W", "H")), 300.0, 5e5, z)[1] == "wilson"
    assert k_values(xm.sl(), 300.0, 1e5, z) == (None, WILSON_SKIPPED)
