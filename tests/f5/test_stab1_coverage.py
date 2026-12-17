"""E-F5-12 (ADR 0064 Amendment 5; STAB1): the trial set `F5-trials-v2` reaches the vapour branch.

Assertions STAB1.A0 to A9, A13 (a) to (c), A15 to A18 of the exit test; A10 is `blocked` (VS1,
ADR 0081, is not on this base) and A11, A12, A13 (d), A14 are STAB1-WO2's. Setup as the
amendment states it: `cubic.pr-v1` on the X08 PR records (`test_stability_cgt1._pr`), SB-300 on
the synthetic records `inputs.synthetic.SB`; the states `inputs.states` of
`docs/derivations/scripts/stab1_reference.json`, z = n/Σn, the active set one FLUID phase at z on
its least-Gibbs root, the candidates `("FLUID",)`. *v1 forced*: `trial_set="F5-trials-v1"` (the
seam) or a face whose `stability_trial_set` names it (a method's selection). Seams: `skip`,
`retain`, `ideal_steps`. The face doubles (A6, A17, A18) are two-component evaluators with
composition-free ln φ per root and ln φ scripted at named W (`_Double`). Expected values are the
JSON's; tolerances the amendment's (tm* 1e-10 absolute; compositions 1e-8 absolute and
|Δ ln x| ≤ 1e-8 below 1e-2; T 1e-10 relative; β 1e-8).
"""

from __future__ import annotations

import dataclasses
import json
import math
import subprocess
import sys
from collections.abc import Callable, Mapping
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Final

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import x08_methods as xm  # noqa: E402
from test_stability_cgt1 import FEEDS, MG_MODELS, SYN_STATES, VALUES, _pr  # noqa: E402

from openflowsheet.compiled import EvaluationContext  # noqa: E402
from openflowsheet.methods.cubic_pr import CubicParameters, CubicPR  # noqa: E402
from openflowsheet.methods.phase_model import Field, PhaseModelValues  # noqa: E402
from openflowsheet.phase.indicators import open_tracking  # noqa: E402
from openflowsheet.phase.labels import label  # noqa: E402
from openflowsheet.phase.multiphase import FaceFlash, Slot, flash_face  # noqa: E402
from openflowsheet.phase.order import key_components  # noqa: E402
from openflowsheet.phase.stability import (  # noqa: E402
    CLAIM_INCONCLUSIVE,
    CLAIM_LOCAL,
    NEAR_BAND,
    ActivePhase,
    TangentPlaneReport,
    tangent_plane,
)
from openflowsheet.phase.trials import (  # noqa: E402
    IDEAL_VAPOUR,
    TRIAL_SET_ID,
    TRIAL_SET_V1,
    TRIAL_SET_V2,
    UNANSWERED,
    evaluate_point,
)
from openflowsheet.verify.phase_check import PhasePoint, phase_check  # noqa: E402
from openflowsheet.verify.phase_report import (  # noqa: E402
    UNSUPPORTED_REASONS,
    PhaseStabilityEntry,
    PointPhaseReport,
)
from openflowsheet.verify.tangent_plane import recheck_witness  # noqa: E402
from openflowsheet.verify.verdict import CheckPolicy, grade  # noqa: E402

ROOT: Final = Path(__file__).resolve().parents[2]
SCRIPTS: Final = ROOT / "docs" / "derivations" / "scripts"
STAB1: Final = json.loads((SCRIPTS / "stab1_reference.json").read_text("utf-8"))
STATES_IN: Final = STAB1["inputs"]["states"]
STATES: Final = STAB1["values"]["states"]
NAMES: Final = sorted(STATES_IN)
P_DEFAULT: Final = float(STAB1["inputs"]["P"])
TAU_TM_CHECK: Final = 1e-10
TAU_X: Final = 1e-8
TAU_T: Final = 1e-10
TAU_BETA: Final = 1e-8
V1_JOBS: Final = ("wilson_vapour", "wilson_liquid")


def _f(value: Any) -> float:
    return float(value)


def _x_close(found: float, expected: float) -> bool:
    """E-F5-4's composition rule on one mole fraction."""
    if abs(found - expected) > TAU_X:
        return False
    if expected < 1e-2:
        return found > 0.0 and abs(math.log(found) - math.log(expected)) <= TAU_X
    return True


def _method(name: str) -> CubicPR:
    spec = STATES_IN[name]
    if "system" not in spec:
        return _pr(tuple(spec["face"]))
    syn = STAB1["inputs"]["synthetic"][spec["system"]]
    comps = tuple(spec["face"])
    size = len(comps)
    kij = _f(syn["k_ij"])
    return CubicPR(
        CubicParameters(
            components=comps,
            critical_temperature=(_f(syn["T_c"]),) * size,
            critical_pressure=(_f(syn["P_c"]),) * size,
            acentric_factor=(_f(syn["omega"]),) * size,
            molar_mass=(_f(syn["M"]),) * size,
            cp_coefficients=((_f(syn["cp_ig_b0"]), 0.0, 0.0, 0.0, 0.0),) * size,
            kij=tuple(tuple(0.0 if i == j else kij for j in range(size)) for i in range(size)),
        )
    )


def _where(name: str) -> tuple[float, float, tuple[float, ...], tuple[float, ...]]:
    spec = STATES_IN[name]
    n = tuple(_f(v) for v in spec["n_mol"])
    z = tuple(v / sum(n) for v in n)
    return _f(spec["T"]), _f(spec.get("P", P_DEFAULT)), n, z


_CACHE: dict[tuple[str, tuple[tuple[str, Any], ...]], TangentPlaneReport] = {}


def _test(name: str, **seams: Any) -> TangentPlaneReport:
    """The state's test under `seams` (`tangent_plane`'s keywords), once per process."""
    key = (name, tuple(sorted(seams.items())))
    if key not in _CACHE:
        t, p, _, z = _where(name)
        _CACHE[key] = tangent_plane(
            _method(name), t, p, [ActivePhase("FLUID", z)], ("FLUID",), **seams
        )
    return _CACHE[key]


def _v1(name: str) -> TangentPlaneReport:
    return _test(name, trial_set=TRIAL_SET_V1)


def _job(report: TangentPlaneReport, trial: str) -> Any:
    (found,) = [o for o in report.trials if o.trial == trial]
    return found


def _ideal(report: TangentPlaneReport) -> Any | None:
    found = [o for o in report.trials if o.trial == IDEAL_VAPOUR]
    return found[0] if found else None


def _retained(report: TangentPlaneReport, trial: str) -> Any:
    (index,) = [i for i, o in enumerate(report.trials) if o.trial == trial]
    return report.retained[index]


#: Float ties (DECISION STAB1-WO1-4, an open question): at HO-z5-500 with S off, job 2 and
#: `wilson_vapour` end at the same vapour minimum and job 2's tm* is 2.2e-16 lower, so the
#: exact-float rule "least, ties by job order" reports `ideal_vapour` where the reference's
#: exact tie gives `wilson_vapour`. The reported point is the reference's within tolerance.
FLOAT_TIES: Final = {("HO-z5-500", "wilson_vapour"): IDEAL_VAPOUR}


def _check_expected(
    report: TangentPlaneReport, expected: Mapping[str, Any], state: str | None = None
) -> None:
    """A report against `expected.v1`, `.v2` or `.v2_skip_off` (result, witness, tm_min)."""
    assert report.result == expected["result"]
    if expected["result"] == "fail":
        witness = expected["witness"]
        assert report.witness is not None
        tie = FLOAT_TIES.get((str(state), witness["trial"]))
        if tie is not None and report.witness.trial == tie:
            (named,) = [r for r in report.retained if r is not None and r.trial == witness["trial"]]
            assert 0.0 < named.tm - report.witness.tm <= 1e-15
        else:
            assert report.witness.trial == witness["trial"]
        assert abs(report.witness.tm - _f(witness["tm_star"])) <= TAU_TM_CHECK
        w = np.array(report.witness.w)
        assert _x_close(float(w[0] / w.sum()), _f(witness["x1"]))
    else:
        assert report.witness is None
        assert report.claim_level == CLAIM_LOCAL
    assert report.tm_min is not None
    assert abs(report.tm_min - _f(expected["tm_min"])) <= TAU_TM_CHECK


def _end_matches(outcome: Any, ends: Mapping[str, Any], *, held: bool = False) -> None:
    """A job's end against a descent end of the reference (`envelope_descent_ends` or
    `largest_descent_ends`): trivial iff it says so, else x1 and tm* (on the held root for
    job 2) within tolerance."""
    if ends["trivial"]:
        assert outcome.reached is not None
        assert outcome.end == "trivial"
        return
    assert outcome.reached is None
    tm = outcome.held[1] if held else outcome.tm
    assert abs(tm - _f(ends["tm_star"])) <= TAU_TM_CHECK
    assert _x_close(float(outcome.composition[0]), _f(ends["x1"]))


# -- STAB1.A0 ---------------------------------------------------------------------------------


def test_stab1_a0_reference_check() -> None:
    done = subprocess.run(
        [sys.executable, str(SCRIPTS / "stab1_reference.py"), "--check"],
        capture_output=True, text=True, check=False, timeout=900,
    )  # fmt: skip
    assert done.returncode == 0, done.stdout[-2000:] + done.stderr[-2000:]
    assert "PASS (111 claims)" in done.stdout


# -- STAB1.A1, A2: the defect, the stable side, the vanishing state ---------------------------


@pytest.mark.parametrize("name", ["WH-339", "WH-340", "WH-341"])
def test_stab1_a1_the_defect(name: str) -> None:
    expected = STATES[name]["expected"]
    report = _test(name)
    assert report.trial_set == TRIAL_SET_V2 == TRIAL_SET_ID
    _check_expected(report, expected["v2"])
    witness = report.witness
    assert witness is not None and witness.trial == IDEAL_VAPOUR
    assert witness.root == 2
    # A6 (c): its root is the least-Gibbs root at W
    t, p, _, z = _where(name)
    method = _method(name)
    assert evaluate_point(method, "FLUID", t, p, np.array(witness.w)).root == 2
    check = recheck_witness(
        _method(name), t, p, ("FLUID", z, None), (witness.w, "FLUID", witness.root), witness.tm
    )
    assert check.passed and check.error <= 1e-12
    forced = _v1(name)
    assert forced.trial_set == TRIAL_SET_V1
    assert forced.result == "pass" and forced.claim_level == CLAIM_LOCAL
    _check_expected(forced, expected["v1"])


def test_stab1_a2_stable_side_and_the_vanishing_state() -> None:
    expected = STATES["WH-338"]["expected"]
    report = _test("WH-338")
    _check_expected(report, expected["v2"])
    assert abs(_f(expected["v2"]["tm_min"]) - 0.0137120896) <= 1e-10
    assert not report.near_threshold  # STAB1.A2 (ADR 0064 Am. 6): tm_min 0.0137 > 1e-7
    assert report.tm_min is not None and report.tm_min > NEAR_BAND[1]
    _check_expected(_v1("WH-338"), expected["v1"])
    bubble = STAB1["values"]["bubble"]
    _, p, _, z = _where("WH-340")
    found = tangent_plane(
        _method("WH-340"), _f(bubble["T_double"]), p, [ActivePhase("FLUID", z)], ("FLUID",)
    )
    print(f"\nA2 bubble: tm_min {found.tm_min!r} (reference {bubble['tm_star_at_T_double']})")
    assert found.result == "pass"
    job = _ideal(found)
    assert job is not None and found.tm_min == job.tm
    assert found.tm_min is not None and abs(found.tm_min) <= 1e-12
    assert found.near_threshold  # STAB1.A2 (ADR 0064 Am. 6): the boundary is in the band


# -- STAB1.A3, A4, A5: the panel --------------------------------------------------------------


@pytest.mark.parametrize("name", NAMES)
def test_stab1_a3_the_panel_against_the_oracle(name: str) -> None:
    state = STATES[name]
    expected = state["expected"]
    report = _test(name)
    assert report.result == state["oracle"]["result"] == expected["v2"]["result"]
    _check_expected(report, expected["v2"])
    job = _ideal(report)
    ideal = expected["ideal_vapour_job"]
    if not ideal["run"]:
        assert job is None
    else:
        assert job is not None and job.end == ideal["class"]
        assert (_retained(report, IDEAL_VAPOUR) is not None) == ideal["witness"]
    forced = _v1(name)
    _check_expected(forced, expected["v1"])
    assert _ideal(forced) is None
    wrong = forced.result != state["oracle"]["result"]
    assert wrong == (name in ("WH-339", "WH-340", "WH-341"))


@pytest.mark.parametrize("name", NAMES)
def test_stab1_a4_each_jobs_end_against_the_descent_basins(name: str) -> None:
    starts = STATES[name]["starts"]
    report, forced = _test(name), _v1(name)
    for outcome in forced.trials:
        _end_matches(outcome, starts[outcome.trial]["envelope_descent_ends"])
        twin = _job(report, outcome.trial)
        for field in ("w", "tm", "root", "ln_v", "converged", "iterations", "gradient"):
            assert getattr(twin, field) == getattr(outcome, field), field
        assert twin.reached == outcome.reached
    job = _ideal(report)
    if job is not None:
        _end_matches(job, starts[IDEAL_VAPOUR]["largest_descent_ends"], held=True)


@pytest.mark.parametrize("name", NAMES)
def test_stab1_a5_the_skip_rule(name: str) -> None:
    state = STATES[name]
    expected = state["expected"]
    report = _test(name)
    skipped = state["skip_rule_predicts_skip"]
    assert skipped == (name in ("WH-z2-335", "WO-z5-380", "HO-z5-500", "SB-300"))
    assert (_ideal(report) is None) == skipped
    off = _test(name, skip=False)
    _check_expected(off, expected["v2_skip_off"], name)
    job = _ideal(off)
    assert job is not None
    _end_matches(job, state["starts"][IDEAL_VAPOUR]["largest_descent_ends"], held=True)
    ideal = expected["ideal_vapour_job_skip_off"]
    assert job.end == ideal["class"]
    assert (_retained(off, IDEAL_VAPOUR) is not None) == ideal["witness"]
    gained = len(off.minima) - len(report.minima)
    assert off.minima[: len(report.minima)] == report.minima
    assert gained == (1 if skipped and ideal["adds_a_minimum"] else 0)
    assert (gained == 1) == (name == "WH-z2-335")


# -- STAB1.A6, A7 -----------------------------------------------------------------------------


def test_stab1_a6_b_superseded_on_the_one_root_feed() -> None:
    report, forced = _test("WO-340"), _v1("WO-340")
    job = _ideal(report)
    ends = STATES["WO-340"]["starts"][IDEAL_VAPOUR]["largest_descent_ends"]
    assert job is not None and job.end == "superseded"
    assert abs(job.tm - _f(ends["rescored_tm_star"])) <= TAU_TM_CHECK
    assert job.held is not None and job.held[0] != job.root
    assert _retained(report, IDEAL_VAPOUR) is None
    assert report.tm_min == forced.tm_min
    assert report.minima == forced.minima
    assert report.result == forced.result


def _certificate(report: TangentPlaneReport, name: str) -> tuple[str, Any, str]:
    """The test's `phase_stability` row in a certificate and the run's status (ADR 0064 D7: the
    run's phase-report entry as `application.v2_compiled_run` builds it from the report)."""
    t, p, n, _ = _where(name)
    face = _method(name)
    result = (
        "witness"
        if report.witness is not None
        else "unsupported"
        if report.reason in UNSUPPORTED_REASONS
        else "stable"
    )
    entry = PointPhaseReport(
        name, "FLUID", ("FLUID",), (),
        PhaseStabilityEntry(
            result, str(report.claim_level or report.result), None, report.trial_set,  # type: ignore[arg-type]
            report.reason, report.near_threshold, report.tm_min,
        ),
    )  # fmt: skip
    point = PhasePoint(name, n, t, p, (("FLUID", sum(n)),), compositions=(n,), roots=(0,))
    method = SimpleNamespace(
        face=face,
        describe=lambda: SimpleNamespace(components=face.components, data_sha256=""),
        describe_method=lambda: SimpleNamespace(
            fluid_model=face.fluid_model,
            phase_models=tuple(SimpleNamespace(phase=m) for m in face.phase_models),
            shifts={},
            entropy_shifts={},
        ),
    )
    checks = phase_check(method, point, entry, EvaluationContext("stab1", ""))  # type: ignore[arg-type]
    (row,) = [c for c in checks if c.id.endswith(".stability")]
    status, limitations = grade(checks, policy=CheckPolicy())
    codes = [lim.kind for lim in limitations]
    return row.result, codes, status


def test_stab1_a7_inconclusive_is_a_result() -> None:
    capped = _test("WH-338", ideal_steps=(0, 0))
    job = _ideal(capped)
    assert job is not None and job.end == "capped" and not job.converged
    assert job.held is not None
    exp_d = _f(STATES["WH-338"]["tm_star_at_exp_d_on_largest"])
    assert abs(job.held[1] - exp_d) <= TAU_TM_CHECK
    assert abs(exp_d - 0.0144863221) <= 1e-10
    assert capped.result == "unsupported"
    assert capped.reason == "trial_search_incomplete"
    assert capped.claim_level == CLAIM_INCONCLUSIVE
    assert capped.limitation is None
    (record,) = [r for r in capped.records if r.startswith("trial_search_incomplete(")]
    assert f"FLUID: {IDEAL_VAPOUR}," in record
    row, codes, status = _certificate(capped, "WH-338")
    assert row == "unsupported"
    assert "unsupported_check" in codes
    assert status == "UNVERIFIED"
    control = _test("WH-340", ideal_steps=(0, 0))
    assert control.result == "fail" and control.witness is not None
    assert control.witness.trial == IDEAL_VAPOUR and control.witness.evaluation == 0
    assert control.witness.terminal
    target = _f(STATES["WH-340"]["tm_star_at_exp_d_on_largest"])
    assert abs(control.witness.tm - target) <= TAU_TM_CHECK
    assert abs(target - -0.0424767048) <= 1e-10


# -- STAB1.A8, A9: the flashes ----------------------------------------------------------------


class _Selected:
    """A face whose method selects a trial set (`stability_trial_set`, 64-l)."""

    def __init__(self, inner: Any, trial_set: str) -> None:
        self.inner = inner
        self.stability_trial_set = trial_set

    def __getattr__(self, name: str) -> Any:
        return getattr(self.inner, name)


WH_KEYS: Final = key_components(("W", "H"), water="W")


def _two_slots(found: FaceFlash, reference: Mapping[str, Any], n: tuple[float, ...]) -> None:
    assert [s.model for s in found.slots] == ["FLUID", "FLUID"]
    assert sorted(s.root for s in found.slots) == [0, 2]
    (liquid,) = [s for s in found.slots if s.root == 0]
    (vapour,) = [s for s in found.slots if s.root == 2]
    beta = sum(vapour.n) / sum(n)
    print(f"\nbeta_V {beta!r} (reference {reference['beta_V']}), T {found.temperature!r}")
    assert abs(beta - _f(reference["beta_V"])) <= TAU_BETA
    for slot, key in ((liquid, "x"), (vapour, "y")):
        x = np.array(slot.n) / sum(slot.n)
        for found_x, expected_x in zip(x, reference[key], strict=True):
            assert _x_close(float(found_x), _f(expected_x))
    assert found.stability.result == "pass" and found.stability.claim_level == CLAIM_LOCAL


def test_stab1_a8_tp_flash() -> None:
    t, p, n, _ = _where("WH-340")
    pr = _method("WH-340")
    found = flash_face(pr, n, "TP", p, t, pr.molar_masses, keys=WH_KEYS)
    _two_slots(found, STAB1["values"]["tp340"], n)
    forced = flash_face(
        _Selected(pr, TRIAL_SET_V1),
        n,
        "TP",
        p,
        t,
        pr.molar_masses,
        keys=WH_KEYS,
    )
    assert [s.model for s in forced.slots] == ["FLUID"]
    assert forced.stability.trial_set == TRIAL_SET_V1


def test_stab1_a9_ph_flash() -> None:
    _, p, n, z = _where("WH-340")
    pr = _method("WH-340")
    t_target = _f(STAB1["inputs"]["ph"]["T_target"])
    root = evaluate_point(pr, "FLUID", t_target, p, np.array(z)).root
    values = pr.evaluate("FLUID", np.array([t_target]), np.array([p]), np.array(z)[None])
    h = sum(n) * float(values.h.value[root, 0])
    reference = STAB1["values"]["ph"]
    print(f"\nA9 target H {h!r} (reference {reference['H_target_J']})")
    assert abs(h - _f(reference["H_target_J"])) <= 1e-6 * abs(h)
    found = flash_face(pr, n, "PH", p, h, pr.molar_masses, t_box=(250.0, 450.0), keys=WH_KEYS)
    assert abs(found.temperature - _f(reference["T"])) <= TAU_T * _f(reference["T"])
    _two_slots(found, reference, n)
    forced = flash_face(
        _Selected(pr, TRIAL_SET_V1), n, "PH", p, h, pr.molar_masses, t_box=(250.0, 450.0),
        keys=WH_KEYS,
    )  # fmt: skip
    assert [s.model for s in forced.slots] == ["FLUID"]
    assert abs(forced.temperature - t_target) <= TAU_T * t_target


def test_stab1_a10_vs1_is_blocked() -> None:
    """STAB1.A10 needs ADR 0081's verifier (VS1), which is not on this base: `blocked`."""
    pytest.skip("STAB1.A10 blocked: ADR 0081 (VS1) is not on this base")


# -- STAB1.A13: unchanged paths ---------------------------------------------------------------


def _same_but_the_set(v2: TangentPlaneReport, v1: TangentPlaneReport) -> None:
    for field in (f.name for f in dataclasses.fields(TangentPlaneReport)):
        if field != "trial_set":
            assert getattr(v2, field) == getattr(v1, field) or (
                field == "c3" and v2.c3 is None and v1.c3 is None
            ), field
    assert v2.trial_set == TRIAL_SET_V2 and v1.trial_set == TRIAL_SET_V1


@pytest.mark.parametrize("feed", FEEDS, ids=[f["id"] for f in FEEDS])
def test_stab1_a13_a_mg_feeds(feed: dict[str, Any]) -> None:
    z_a, t, p = float(feed["zA"]), float(feed["T"]), float(feed["P"])
    active = [ActivePhase("LIQUID", (z_a, 1.0 - z_a))]
    _same_but_the_set(
        tangent_plane(xm.mg(), t, p, active, MG_MODELS),
        tangent_plane(xm.mg(), t, p, active, MG_MODELS, trial_set=TRIAL_SET_V1),
    )


def test_stab1_a13_a_mg_lle_and_syn001() -> None:
    lle = VALUES["MG_LLE"]
    x_i, x_ii = float(lle["xA_I"]), float(lle["xA_II"])
    active = [ActivePhase("LIQUID", (x_i, 1.0 - x_i)), ActivePhase("LIQUID", (x_ii, 1.0 - x_ii))]
    _same_but_the_set(
        tangent_plane(xm.mg(), 300.0, 1e5, active, MG_MODELS),
        tangent_plane(xm.mg(), 300.0, 1e5, active, MG_MODELS, trial_set=TRIAL_SET_V1),
    )
    z = (1.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0)
    for t in SYN_STATES:
        for family in ("LIQUID", "VAPOR"):
            active = [ActivePhase(family, z)]
            _same_but_the_set(
                tangent_plane(xm.syn001(), t, 1e5, active, MG_MODELS),
                tangent_plane(xm.syn001(), t, 1e5, active, MG_MODELS, trial_set=TRIAL_SET_V1),
            )


def test_stab1_a13_b_e_f5_1_and_2_take_no_trial_set() -> None:
    """E-F5-1 and E-F5-2 are unaffected: their runs are C = 1 or v1-path (legacy dispatch) and
    never reach the C > 1 test, so their bitwise pins in `tests/f5` stand as they are (the suite
    run of this work order; `docs/STAB1_DECISIONS.md`). Here: the C = 1 reports keep their set."""
    from openflowsheet.phase.stability import TRIAL_SET_SCALAR

    report = tangent_plane(
        _pr(("W", "H")), 300.0, 1e5, [ActivePhase("FLUID", (1.0, 0.0))], ("FLUID",)
    )
    assert report.trial_set == TRIAL_SET_SCALAR


# -- STAB1.A15: determinism -------------------------------------------------------------------

_SEAMS: Final = ({}, {"trial_set": TRIAL_SET_V1}, {"skip": False})
_FRESH: Final = """
import sys
sys.path[:0] = [{src!r}, {tests!r}]
import test_stab1_coverage as s
print(s._lines())
"""


def _lines() -> str:
    return "\n".join(
        f"{name} {sorted(seams)} {_test(name, **seams)!r}"
        for name in ("WH-339", "WH-340", "WH-341", *NAMES)
        for seams in _SEAMS
    )


def test_stab1_a15_determinism_in_fresh_processes() -> None:
    """A1, A3 and A16 (SB-300 is in the panel) rerun in two fresh processes are bitwise equal
    (ADR 0080 D2.1): the reports' reprs, floats in full."""
    code = _FRESH.format(src=str(ROOT / "src"), tests=str(Path(__file__).resolve().parent))
    runs = [
        subprocess.run(
            [sys.executable, "-c", code], capture_output=True, text=True, check=True, timeout=900
        ).stdout
        for _ in range(2)
    ]
    assert runs[0] == runs[1] == _lines() + "\n"
    assert runs[0].count("\n") == len(_SEAMS) * (3 + len(NAMES))


# -- STAB1.A16: a trivial end at a composition maximum (SB-300) --------------------------------


def test_stab1_a16_sb300() -> None:
    state = STATES["SB-300"]
    starts = state["starts"]
    t, p, _, z = _where("SB-300")
    method = _method("SB-300")
    report = _test("SB-300")
    present = method.evaluate("FLUID", np.array([t]), np.array([p]), np.array(z)[None]).present
    assert int(present[:, 0].sum()) == 3
    # (a)
    for trial in V1_JOBS:
        job = _job(report, trial)
        assert starts[trial]["envelope_descent_ends"]["stationary_start"]
        assert job.converged and job.end == "trivial" and job.root == 2
        assert float(np.max(np.abs(job.composition - np.array(z)))) <= TAU_X
        assert _retained(report, trial) is None
    assert report.lambda_min < 0.0
    assert state["reference_stationary"]["kind"] == "maximum"
    # (b)
    expected = state["expected"]["v2"]
    _check_expected(report, expected)
    assert report.witness is not None and report.witness.trial == "near_pure[S1]"
    _end_matches(_job(report, "near_pure[S2]"), starts[IDEAL_VAPOUR]["largest_descent_ends"])
    # (c)
    assert _ideal(report) is None
    # (d)
    off = _test("SB-300", skip=False)
    job = _ideal(off)
    ends = starts[IDEAL_VAPOUR]["largest_descent_ends"]
    assert job is not None and job.end == "stationary"
    assert _retained(off, IDEAL_VAPOUR) is not None
    assert abs(float(job.composition[0]) - _f(ends["x1"])) <= TAU_X
    assert abs(job.tm - _f(ends["tm_star"])) <= TAU_TM_CHECK
    at = method.evaluate("FLUID", np.array([t]), np.array([p]), np.array(job.composition)[None])
    assert int(at.present[:, 0].sum()) == ends["root_count"] == 1
    _check_expected(off, state["expected"]["v2_skip_off"])
    assert off.minima == report.minima
    # (e) v1 forced: (a) and (b) bitwise
    forced = _v1("SB-300")
    for trial in (*V1_JOBS, "near_pure[S1]", "near_pure[S2]"):
        mine, theirs = _job(report, trial), _job(forced, trial)
        for field in ("w", "tm", "root", "converged", "gradient", "reached", "end"):
            assert getattr(mine, field) == getattr(theirs, field), (trial, field)
    assert forced.witness is not None and report.witness is not None
    assert forced.witness.w == report.witness.w and forced.witness.tm == report.witness.tm
    assert forced.witness.trial == report.witness.trial and forced.lambda_min == report.lambda_min


# -- the face doubles (A6 (a), A17, A18) --------------------------------------------------------

#: The double's reference: z = (0.5, 0.5) on root 0, whose ln φ is (ALPHA, ALPHA).
Z: Final = (0.5, 0.5)
ALPHA: Final = 0.5


class _Double:
    """A two-component face whose roots have composition-free ln φ (`base[r]`, so ∂ln φ/∂n = 0)
    and molar volume `volumes[r]`, every root present, except where `script(W)` returns
    {root: ln φ, or `None` for an absent root, or NaN} for that exact W. `split` makes it a
    VAPOR/LIQUID method of one root each, `refuse(model, W)` an absent root there."""

    def __init__(
        self,
        base: tuple[tuple[float, float], ...],
        volumes: tuple[float, ...],
        script: Callable[[tuple[float, ...]], dict[int, Any]] = lambda w: {},
        *,
        split: bool = False,
        refuse: Callable[[str, tuple[float, ...]], bool] = lambda model, w: False,
    ) -> None:
        self.base, self.volumes, self.script, self.refuse = base, volumes, script, refuse
        self.components = ("A", "B")
        self.fluid_model = "split" if split else "single"
        self.phase_models = ("VAPOR", "LIQUID") if split else ("FLUID",)

    def evaluate(self, phase: str, t: Any, p: Any, n: Any) -> PhaseModelValues:
        roots, points = len(self.base), np.asarray(n).shape[0]
        ln_phi = np.zeros((roots, points, 2))
        v = np.zeros((roots, points))
        present = np.ones((roots, points), dtype=bool)
        for k in range(points):
            w = tuple(float(x) for x in np.asarray(n)[k])
            override = self.script(w)
            for r in range(roots):
                ln_phi[r, k] = self.base[r]
                v[r, k] = self.volumes[r]
                if r in override:
                    if override[r] is None:
                        present[r, k] = False
                    else:
                        ln_phi[r, k] = override[r]
                if self.refuse(phase, w):
                    present[r, k] = False
        ln_phi_out = np.where(present[:, :, None], ln_phi, np.nan)
        v_out = np.where(present, v, np.nan)

        def field(value: Any) -> Field:
            shape = np.shape(value)
            return Field(value, np.zeros(shape), np.zeros(shape), np.zeros((*shape, 2)))

        zero = np.where(present, 0.0, np.nan)
        return PhaseModelValues(
            phase,
            present,
            zero,
            field(ln_phi_out),
            field(zero),
            field(zero),
            field(v_out),
            field(zero),
        )


def _double_test(
    face: Any, models: tuple[str, ...] = ("FLUID",), **seams: Any
) -> TangentPlaneReport:
    model = models[0] if face.fluid_model == "single" else "LIQUID"
    return tangent_plane(face, 300.0, 1e5, [ActivePhase(model, Z, 0)], models, **seams)


#: The first v1 job of a double without a K source: near_pure[A], W = (1, 1e-10).
START_A: Final = (1.0, 1e-10)
#: d of the reference and job 2's start W0 = exp(d), in `reference_plane`'s and
#: `run_trial_set`'s arithmetic (W0 has the composition z; v1's iterates near z never equal it).
_D: Final = np.log(np.array(Z)) + np.array([ALPHA, ALPHA])
D_REF: Final = tuple(float(v) for v in _D)
W0: Final = tuple(float(v) for v in np.exp(_D))


def _shift_to(
    w: tuple[float, ...], target: float, base: tuple[float, float]
) -> tuple[float, float]:
    """ln φ = base + c (c on both components) that gives tm*(w) = target against D_REF."""
    ideal = 1.0 + sum(
        wi * (math.log(wi) + b - di - 1.0) for wi, b, di in zip(w, base, D_REF, strict=False)
    )
    c = (target - ideal) / sum(w)
    return (base[0] + c, base[1] + c)


def _first_scores(target: float) -> Callable[[tuple[float, ...]], dict[int, Any]]:
    """near_pure[A]'s first evaluation scores `target` on root 0 (its least-Gibbs root)."""
    return lambda w: {0: _shift_to(w, target, (ALPHA, ALPHA))} if w == START_A else {}


def test_stab1_a6_a_retention_on_a_face_double() -> None:
    face = _Double(((ALPHA, ALPHA),), (1.0,), _first_scores(-0.01))
    report = _double_test(face)
    assert report.result == "fail"
    witness = report.witness
    assert witness is not None and witness.trial == "near_pure[A]"
    assert abs(witness.tm - -0.01) <= 1e-12
    assert witness.evaluation == 0 and not witness.terminal and witness.w == START_A
    assert _job(report, "near_pure[A]").end == "trivial"
    off = _double_test(face, retain=False)
    assert off.result == "pass" and off.claim_level == CLAIM_LOCAL and off.witness is None
    assert _ideal(report) is None  # one root: no job 2


# A17: coverage and refusals


def test_stab1_a17_coverage_and_refusals() -> None:
    def every(model: str, w: tuple[float, ...]) -> bool:
        return w != Z  # the reference answers; every trial iterate is refused

    single = _Double(((ALPHA, ALPHA),), (1.0,), refuse=every)
    found = _double_test(single)
    assert {o.end for o in found.trials} == {"refused"}
    assert found.result == "unsupported" and found.reason == "trial_search_refused"
    assert found.claim_level == CLAIM_INCONCLUSIVE
    assert "trial_search_refused((300.0, 100000.0), FLUID)" in found.records
    row, codes, status = _double_certificate(single, found)
    assert row == "unsupported" and "unsupported_check" in codes and status == "UNVERIFIED"
    assert _double_test(single, trial_set=TRIAL_SET_V1).result == "pass"  # v1: unchanged
    # (b) split: every LIQUID job refused, VAPOR answers without a witness
    split = _Double(
        ((ALPHA, ALPHA),), (1.0,), split=True,
        refuse=lambda model, w: model == "LIQUID" and w != Z,
    )  # fmt: skip
    found = _double_test(split, ("VAPOR", "LIQUID"))
    assert found.result == "unsupported" and found.reason == "trial_search_refused"
    assert "trial_search_refused((300.0, 100000.0), LIQUID)" in found.records
    assert all(o.end != "refused" for o in found.trials if o.model == "VAPOR")
    # (c) control: some refused on each candidate, the others answered without a witness
    some = _Double(((ALPHA, ALPHA),), (1.0,), split=True, refuse=lambda model, w: w == START_A)
    found = _double_test(some, ("VAPOR", "LIQUID"))
    for model in ("VAPOR", "LIQUID"):
        ends = [o.end for o in found.trials if o.model == model]
        assert "refused" in ends and any(e != "refused" for e in ends)
    assert found.result == "pass" and found.claim_level == CLAIM_LOCAL
    assert sum(r.startswith(UNANSWERED) for r in found.records) == sum(
        o.end == "refused" for o in found.trials
    )
    # (d) a refused job before a job that finds a witness
    start_b = (1e-10, 1.0)
    late = _Double(
        ((ALPHA, ALPHA),), (1.0,),
        lambda w: {0: _shift_to(w, -0.02, (ALPHA, ALPHA))} if w == start_b else {},
        refuse=lambda model, w: w == START_A,
    )  # fmt: skip
    found = _double_test(late)
    assert _job(found, "near_pure[A]").end == "refused"
    assert found.result == "fail" and found.witness is not None
    assert found.witness.trial == "near_pure[B]" and abs(found.witness.tm - -0.02) <= 1e-12


def _double_certificate(face: Any, report: TangentPlaneReport) -> tuple[str, Any, str]:
    result = "unsupported" if report.reason in UNSUPPORTED_REASONS else "stable"
    entry = PointPhaseReport(
        "d", "FLUID", ("FLUID",), (),
        PhaseStabilityEntry(
            result, str(report.claim_level), None, report.trial_set, report.reason,  # type: ignore[arg-type]
            report.near_threshold, report.tm_min,
        ),
    )  # fmt: skip
    point = PhasePoint("d", Z, 300.0, 1e5, (("FLUID", 1.0),), compositions=(Z,), roots=(0,))
    method = SimpleNamespace(
        face=face,
        describe=lambda: SimpleNamespace(components=face.components, data_sha256=""),
        describe_method=lambda: SimpleNamespace(
            fluid_model=face.fluid_model,
            phase_models=tuple(SimpleNamespace(phase=m) for m in face.phase_models),
            shifts={},
            entropy_shifts={},
        ),
    )
    checks = phase_check(method, point, entry, EvaluationContext("stab1", ""))  # type: ignore[arg-type]
    (row,) = [c for c in checks if c.id.endswith(".stability")]
    status, limitations = grade(checks, policy=CheckPolicy())
    return row.result, [lim.kind for lim in limitations], status


# A18: end classes, the reporting root and the witness record


#: Three roots: root 0 the reference's, root 1 never least-Gibbs unless scripted (its ln v
#: differs), root 2 (the largest) a branch with a non-uniform shift, so job 2's end lies off z
#: and its least-Gibbs root there is root 0 (`superseded`).
THREE: Final = ((ALPHA, ALPHA), (5.0, 5.0), (0.6, 0.9))
VOLUMES: Final = (1.0, 2.0, 3.0)


def _at_w0(target: float) -> Callable[[tuple[float, ...]], dict[int, Any]]:
    """Job 2's first evaluation (W0): root 1 least-Gibbs and non-trivial, scoring `target`."""
    return lambda w: {1: _shift_to(W0, target, (0.0, 0.0))} if w == W0 else {}


def _no_tracked_w(face: Any, report: TangentPlaneReport) -> None:
    """64-n: the retained witness is in neither `minima` nor D5's tracked W."""
    assert report.witness is not None
    assert all(m.w != report.witness.w for m in report.minima)
    slots = [Slot(label("FLUID"), "FLUID", 0, Z)]
    tracked = open_tracking(face, slots, 300.0, 1e5, report)
    assert all(entry.w != report.witness.w for entry in tracked)


@pytest.mark.parametrize(
    ("end", "face", "seams", "trial"),
    [
        ("trivial", _Double(((ALPHA, ALPHA),), (1.0,), _first_scores(-0.01)), {}, "near_pure[A]"),
        (
            "refused",
            _Double(((ALPHA, ALPHA),), (1.0,), _first_scores(-0.01),
                    refuse=lambda model, w: w not in (START_A, Z)),
            {},
            "near_pure[A]",
        ),
        ("superseded", _Double(THREE, VOLUMES, _at_w0(-0.01)), {}, IDEAL_VAPOUR),
        ("capped", _Double(THREE, VOLUMES, _at_w0(-0.01)), {"ideal_steps": (0, 1)}, IDEAL_VAPOUR),
    ],
    ids=["trivial", "refused", "superseded", "capped"],
)  # fmt: skip
def test_stab1_a18_b_a_retained_witness_before_each_terminal(
    end: str, face: Any, seams: dict[str, Any], trial: str
) -> None:
    report = _double_test(face, **seams)
    job = _job(report, trial)
    assert job.end == end
    first = START_A if trial == "near_pure[A]" else W0
    assert report.result == "fail"
    witness = report.witness
    assert witness is not None and witness.trial == trial
    assert witness.w == first and witness.evaluation == 0 and not witness.terminal
    assert abs(witness.tm - -0.01) <= 1e-12
    assert witness.root == (0 if trial == "near_pure[A]" else 1)
    assert _retained(report, trial) is not None
    if end != "refused":
        assert job.w != witness.w
        _no_tracked_w(face, report)


def test_stab1_a18_a_priority_nonfinite_before_trivial() -> None:
    """Job 2 capped at its start W0 (composition z): a NaN ln φ on the reporting root there
    is `nonfinite` (v1's reading would call it trivial) and the test `inconclusive`; finite,
    it is `trivial` and the test passes."""
    two = ((ALPHA, ALPHA), (5.0, 5.0))
    nan = _Double(two, (1.0, 2.0), lambda w: {0: (math.nan, math.nan)} if w == W0 else {})
    found = _double_test(nan, ideal_steps=(0, 0))
    job = _ideal(found)
    assert job is not None and job.end == "nonfinite" and job.reached is not None
    assert found.result == "unsupported" and found.reason == "trial_search_incomplete"
    assert found.claim_level == CLAIM_INCONCLUSIVE
    control = _double_test(_Double(two, (1.0, 2.0)), ideal_steps=(0, 0))
    job = _ideal(control)
    assert job is not None and job.end == "trivial"
    assert control.result == "pass" and control.claim_level == CLAIM_LOCAL


def test_stab1_a18_c_the_skip_rule_reads_a_retained_witness() -> None:
    face = _Double(THREE, VOLUMES, _first_scores(-0.01))
    report = _double_test(face)
    assert report.witness is not None and not report.witness.terminal
    assert report.witness.trial == "near_pure[A]"
    assert _ideal(report) is None
    assert _ideal(_double_test(face, skip=False)) is not None


def test_stab1_a18_d_job_2_trivial_on_the_reporting_root() -> None:
    """Root 2 (held) has root 0's ln φ and another ln v: job 2 ends at z, trivial on the
    reporting root (root 0, the reference's: a Gibbs tie goes to the first root)."""
    face = _Double(((ALPHA, ALPHA), (5.0, 5.0), (ALPHA, ALPHA)), VOLUMES)
    report = _double_test(face)
    job = _ideal(report)
    assert job is not None and job.end == "trivial" and job.root == 0
    assert job.held is not None and job.held[0] == 2
    assert abs(job.tm) <= 1e-15
    assert _retained(report, IDEAL_VAPOUR) is None
    assert report.result == "pass"
