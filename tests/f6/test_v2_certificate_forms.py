"""The v2 certificate at zero-flow forms (ruling LINE07-F6-cert, work order CERT-1, gates CF-1 to
CF-7; `docs/derivations/F6-certificate-forms-ruling.md`).

Checks (1) and (8) judge the system of the forms the verifier selects from `x` (R1, R2): a
selected form's swapped row keeps its check (R4), its label row follows it at the run's label
tolerance (R5), and check (8) screens the opened Jacobian (R6). After check (2) the run's claimed
forms are compared with the selection (R7). The cases are the sheet method's (`sheet_method`) and
FB-04 through the route:

- CF-1 FEED-Z `VERIFIED`, `REGULAR`; CF-2 the all-dormant mixer, the dormant heater (Q = 0) and
  FB-04 at feed amount 0.0, `VERIFIED` with each label row bitwise 0.0;
- CF-3 (N4) the dormant heater at Q_spec = 23 237.850 393 069 45 W: `FAILED` on `htr_energy`
  alone; CF-4 (N1) a label row off by 1e3 τ fails alone; CF-5 (N2, N3) a claim against the state,
  and a state against no claim; CF-6 (C5) the dormant T-mode heater;
- CF-7 the verifier's opened residual and Jacobian bitwise the run's at its final opening, its
  selection the run's, `_dormant` on N5's vectors, N6's mutations `RANK_DEFICIENT`.

Run with `-s` for the measured numbers.
"""

from __future__ import annotations

import json
import math
import struct
import sys
from dataclasses import replace
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest
from sheet_method import RUN_POLICY, evidence, ids
from test_std_feed import Feed, _solved
from test_std_feed import P as FEED_P
from test_std_feed import T as FEED_T
from test_std_heater import N1, Q_HTR, ZERO, run_heater
from test_std_heater_modes import _dormant as _t_mode_dormant
from test_std_mixer import N2, T1, T2, _h, run_mixer
from test_std_mixer import ZERO as MIX_ZERO

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "f4"))

from compose_support import stack  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.application.v2_compiled_run import run_v2_compiled  # noqa: E402
from openflowsheet.material import model as material_model  # noqa: E402
from openflowsheet.material.scales import PolicyScalesError  # noqa: E402
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1  # noqa: E402
from openflowsheet.units_v2 import forms  # noqa: E402
from openflowsheet.verify import dormant, v2_certificate  # noqa: E402
from openflowsheet.verify.v2_certificate import Certified, V2Evidence, certify  # noqa: E402

ROOT: Final = Path(__file__).resolve().parents[2]
FORM: Final = "phase_admissibility.feed.zero_flow_form.feed_dormant"


def _bits(value: float) -> bytes:
    return struct.pack("<d", value)


def _certify(found: V2Evidence, **changes: Any) -> Certified:
    return certify(replace(found, **changes))


def _checks(certified: Certified) -> dict[str, Any]:
    return {c.id: c for c in certified.certificate.checks}


def _failing(certified: Certified) -> set[str]:
    return {c.id for c in certified.certificate.checks if c.result == "fail"}


def _not_passing(certified: Certified) -> set[tuple[str, str, str | None]]:
    return {
        (c.id, c.result, c.reason)
        for c in certified.certificate.checks
        if c.result not in ("pass", "not_applicable")
    }


def _feed_z() -> tuple[Any, Any, Any]:
    sheet, problem, result = _solved(Feed(FEED_T, FEED_P), -3.0e5, (0.0, 0.0, 0.0))
    assert result.outcome == "CONVERGED", result.message
    return sheet, problem, result


def _mixer_dormant() -> tuple[Any, Any, Any]:
    sheet, problem, result = run_mixer([(MIX_ZERO, _h(N1, T1)), (MIX_ZERO, _h(N2, T2))], h0=1.0e6)
    assert result.outcome == "CONVERGED", result.message
    return sheet, problem, result


def _heater_dormant() -> tuple[Any, Any, Any]:
    sheet, problem, result = run_heater(ZERO, 0.0, h0=1.0e6)
    assert result.outcome == "CONVERGED", result.message
    return sheet, problem, result


def _with(problem: Any, x: Any, values: dict[str, float]) -> tuple[float, ...]:
    found = [float(v) for v in x]
    for vid, value in values.items():
        found[problem.variable_ids.index(vid)] = value
    return tuple(found)


def _fb04_zero_revision() -> dict[str, Any]:
    revision = json.loads((ROOT / "benchmarks/f5/fb04/revision.json").read_text(encoding="utf-8"))
    (spec,) = revision["specifications"]
    spec["value"] = 0.0
    return revision


@pytest.fixture(scope="module")
def fb04_zero() -> Any:
    """FB-04 with the feed amount 0.0, through the route, under the sheet's policy (F6-compiled-v1
    with a `specific_enthalpy` residual tolerance, the label rows' kind; finding F6-CERT1-F2)."""
    return run_v2_compiled(_fb04_zero_revision(), stack(), RUN_POLICY)


# -- CF-1, CF-2 --


def test_cf1_feed_z_is_verified_on_its_label_row() -> None:
    sheet, problem, result = _feed_z()
    found = certify(evidence(sheet, problem, result))
    checks = _checks(found)
    regularity = found.certificate.regularity
    h = problem.at(ids(problem.topology.layouts["S1"])["h"], result.x)
    rows = [(i, checks[i].result, checks[i].value) for i in ("residual.feed.feed_h", FORM)]
    print(
        f"\nCF-1 FEED-Z: {found.certificate.verification_status}; {rows}; h_label "
        f"{checks['residual.feed.h_label'].value!r} at {checks['residual.feed.h_label'].tolerance}"
        f"; ĥ {h!r}; regularity {regularity.status} rcond_1 {regularity.rcond_1}"
    )
    assert found.certificate.verification_status == "VERIFIED"
    for check_id in ("residual.feed.feed_h", "residual.feed.h_label", FORM):
        assert (checks[check_id].result, checks[check_id].value) == ("pass", 0.0), check_id
    assert _bits(h) == _bits(0.0)
    assert regularity.status == "NO_RANK_LOSS_DETECTED"
    assert not any(c.near_threshold for c in found.certificate.checks)
    ids_in_order = [c.id for c in found.certificate.checks]
    assert ids_in_order.index("residual.feed.h_label") == (
        ids_in_order.index("residual.feed.feed_h") + 1
    )
    assert ids_in_order.index(FORM) == ids_in_order.index("state_point.feed#feed") + 1


@pytest.mark.parametrize(
    ("case", "label"),
    [("mixer", "residual.mixer.h_label"), ("heater", "residual.heater.h_label")],
)
def test_cf2_dormant_sheet_cases_are_verified(case: str, label: str) -> None:
    sheet, problem, result = _mixer_dormant() if case == "mixer" else _heater_dormant()
    found = certify(evidence(sheet, problem, result))
    check = _checks(found)[label]
    print(
        f"\nCF-2 {case}: {found.certificate.verification_status}; {label} {check.value!r}; "
        f"{_not_passing(found)}"
    )
    assert found.certificate.verification_status == "VERIFIED"
    assert check.result == "pass"
    assert _bits(check.value) == _bits(0.0)


def test_cf2_fb04_at_zero_feed_through_the_route(fb04_zero: Any) -> None:
    """FB-04 at feed amount 0.0: a refusal or non-convergence outside the certificate is a
    finding (the brief), so the outcome is printed before it is asserted."""
    found = fb04_zero.certified
    labels = {c.id: c.value for c in found.certificate.checks if c.id.endswith("_label")}
    print(
        f"\nCF-2 FB-04 zero: {fb04_zero.result.outcome}; {found.certificate.verification_status};"
        f" labels {labels}; {_not_passing(found)}; claimed {fb04_zero.evidence.claimed}"
    )
    assert fb04_zero.result.outcome == "CONVERGED", fb04_zero.result.message
    assert found.certificate.verification_status == "VERIFIED"
    assert labels
    assert all(_bits(v) == _bits(0.0) for v in labels.values())


@pytest.mark.xfail(
    strict=True,
    raises=PolicyScalesError,
    reason="finding F6-CERT1-F2: F6-compiled-v1 carries no residual tolerance for "
    "specific_enthalpy, so the solve's opening of a label row refuses (outside the certificate)",
)
def test_cf2_fb04_at_zero_feed_under_f6_compiled_v1() -> None:
    found = run_v2_compiled(_fb04_zero_revision(), stack(), F6_COMPILED_V1)
    assert found.certified.certificate.verification_status == "VERIFIED"


# -- CF-3 (N4) --


def test_cf3_duty_into_a_dormant_inlet_fails_htr_energy(monkeypatch: pytest.MonkeyPatch) -> None:
    """The residual checks fail on `htr_energy` alone. Check (4)'s energy balances of the heater
    and the flowsheet fail too (Q into no flow); the ruling's CF-3 named `htr_energy` alone and
    its mutation "does not grade FAILED" (finding F6-CERT1-F1), so the mutation is judged on the
    swapped row's check: skipped, it fails no more."""
    sheet, problem, result = run_heater(ZERO, Q_HTR)
    assert result.outcome == "SPECIFICATION_CONFLICT", result.message
    found = certify(evidence(sheet, problem, result))
    checks = _checks(found)
    energy = checks["residual.heater.htr_energy"]
    print(
        f"\nCF-3 HTR dormant Q {Q_HTR!r}: {found.certificate.verification_status}; failing "
        f"{_failing(found)}; htr_energy {energy.value!r} {energy.reason}; h_label "
        f"{checks['residual.heater.h_label'].result}"
    )
    assert found.certificate.verification_status == "FAILED"
    assert {i for i in _failing(found) if i.startswith("residual.")} == {
        "residual.heater.htr_energy"
    }
    assert _failing(found) == {
        "residual.heater.htr_energy",
        "energy_balance.heater",
        "energy_balance.overall",
    }
    assert _bits(energy.value) == _bits(Q_HTR)
    assert energy.reason == "zero_flow_conflict(heater.htr_energy)"
    assert checks["residual.heater.h_label"].result == "pass"
    # the mutation: a verifier that skips swapped rows
    monkeypatch.setattr(
        v2_certificate,
        "_swapped_check",
        lambda label, declared: dormant(
            id=declared.id, category="residual", subject=declared.subject
        ),
    )
    mutated = certify(evidence(sheet, problem, result))
    print(
        f"CF-3 mutation (swapped rows skipped): {mutated.certificate.verification_status}; "
        f"failing {_failing(mutated)}"
    )
    assert "residual.heater.htr_energy" not in _failing(mutated)


# -- CF-4 (N1), CF-5 (N2, N3) --


def _feed_z_off() -> tuple[V2Evidence, float]:
    sheet, problem, result = _feed_z()
    found = evidence(sheet, problem, result)
    tau = found.label_tolerance["feed.h_label"]
    h = ids(problem.topology.layouts["S1"])["h"]
    return replace(found, x=_with(problem, result.x, {h: 1e3 * tau})), tau


def test_cf4_feed_z_label_row_off_fails_alone() -> None:
    off, tau = _feed_z_off()
    found = certify(off)
    print(
        f"\nCF-4 FEED-Z ĥ = 1e3 τ ({1e3 * tau!r}): {found.certificate.verification_status}; "
        f"failing {_failing(found)}"
    )
    assert found.certificate.verification_status == "FAILED"
    assert _failing(found) == {"residual.feed.h_label"}


@pytest.mark.parametrize(("delta", "failing"), [(1e3, {"residual.mixer.h_label"}), (0.5, set())])
def test_cf4_all_dormant_mixer_label_row_at_tolerance(delta: float, failing: set[str]) -> None:
    sheet, problem, result = _mixer_dormant()
    found = evidence(sheet, problem, result)
    tau = found.label_tolerance["mixer.h_label"]
    h1 = _h(N1, T1)
    x = _with(problem, result.x, {ids(problem.topology.layouts["O"])["h"]: h1 + delta * tau})
    certified = _certify(found, x=x)
    print(
        f"\nCF-4 mixer ĥ_O = ĥ_1 + {delta} τ (τ {tau!r}): "
        f"{certified.certificate.verification_status}; failing {_failing(certified)}"
    )
    assert _failing(certified) == failing
    if not failing:
        assert certified.certificate.verification_status == "VERIFIED"


def test_cf5_n2_a_present_claim_against_a_flowing_feed_fails() -> None:
    sheet, problem, result = _solved(Feed(FEED_T, FEED_P), 0.0)
    assert result.outcome == "CONVERGED", result.message
    claim = (("zero_flow_form", "feed:feed_dormant", "present"),)
    found = _certify(evidence(sheet, problem, result), claimed=claim)
    check = _checks(found)[FORM]
    print(f"\nCF-5 N2: {found.certificate.verification_status}; {_failing(found)}; {check.reason}")
    assert found.certificate.verification_status == "FAILED"
    assert _failing(found) == {FORM}
    assert check.reason == "selection_mismatch(run=present, state=absent)"


def test_cf5_n3_no_claim_at_a_dormant_feed_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    off, _ = _feed_z_off()
    found = _certify(off, claimed=())
    check = _checks(found)[FORM]
    print(f"\nCF-5 N3: {found.certificate.verification_status}; {_failing(found)}; {check.reason}")
    assert found.certificate.verification_status == "FAILED"
    assert _failing(found) == {FORM, "residual.feed.h_label"}
    assert check.reason == "selection_mismatch(run=unclaimed, state=present)"

    # the mutation: a verifier that replays the claim instead of selecting from `x`
    def replay(self: Any, fresh: Any, model: Any, refused: Any) -> dict[Any, str | None]:
        claimed = {s: v for _, s, v in self.e.claimed}
        return {k: claimed.get(f"{k[0]}:{k[1]}", forms.ABSENT) for k in fresh.compiled.forms}

    monkeypatch.setattr(v2_certificate._Verifier, "select", replay)
    replayed = _certify(off, claimed=())
    print(f"CF-5 N3 replayed: {replayed.certificate.verification_status}")
    assert replayed.certificate.verification_status == "UNVERIFIED"


# -- CF-6 (C5) --


def test_cf6_dormant_t_mode_specification_row_is_not_applicable() -> None:
    sheet, problem, result = _t_mode_dormant()
    found = certify(evidence(sheet, problem, result))
    checks = _checks(found)
    spec = checks["residual.htr_out#xform"]
    energy = checks["residual.heater.htr_energy"]
    print(
        f"\nCF-6 HTR-T dormant: {found.certificate.verification_status}; spec row {spec.result} "
        f"{spec.reason}; htr_energy {energy.value!r}; h_label "
        f"{checks['residual.heater.h_label'].value!r}"
    )
    assert (spec.result, spec.scope, spec.reason) == (
        "not_applicable",
        "not_applicable",
        "ZERO_FLOW",
    )
    assert energy.result == "pass"
    assert checks["residual.heater.h_label"].result == "pass"
    assert found.certificate.verification_status == "VERIFIED"


# -- CF-7 (construction, N5, N6) --


def _opened(found: V2Evidence) -> v2_certificate._Verifier:
    verifier = v2_certificate._Verifier(found)
    verifier.compiled_checks()
    return verifier


def _bitwise(verifier: v2_certificate._Verifier, problem: Any, x: Any) -> None:
    assert verifier.opened is not None
    residual, matrix = verifier.opened
    x = np.array(x, dtype=np.float64)
    run_residual = problem.residual(x)
    run_matrix = problem.jacobian(x)
    assert [_bits(v) for v in residual] == [_bits(float(v)) for v in run_residual]
    for field in ("data", "indices", "indptr"):
        assert getattr(matrix, field).tobytes() == getattr(run_matrix, field).tobytes(), field
    run_selection = {
        key: problem.zero_flow_form(f"{key[0]}:{key[1]}", x) for key in verifier.selection
    }
    assert verifier.selection == run_selection
    assert forms.PRESENT in run_selection.values()


@pytest.mark.parametrize("case", ["feed_z", "mixer", "heater"])
def test_cf7_the_opened_system_is_the_run_s(case: str) -> None:
    build = {"feed_z": _feed_z, "mixer": _mixer_dormant, "heater": _heater_dormant}[case]
    sheet, problem, result = build()
    verifier = _opened(evidence(sheet, problem, result))
    print(f"\nCF-7 {case}: selection {verifier.selection}; rows {len(verifier.opened[0])}")
    _bitwise(verifier, problem, result.x)


def test_cf7_the_opened_system_is_the_run_s_on_fb04(fb04_zero: Any) -> None:
    verifier = _opened(fb04_zero.evidence)
    print(f"\nCF-7 FB-04 zero: selection {verifier.selection}")
    _bitwise(verifier, fb04_zero.problem, fb04_zero.result.x)


@pytest.mark.parametrize(
    ("values", "expected"),
    [
        ((+0.0, +0.0), True),
        ((-0.0,), True),
        ((5e-324,), False),
        ((math.nan,), False),
        ((), False),
    ],
)
def test_cf7_n5_dormant_is_exact(values: tuple[float, ...], expected: bool) -> None:
    assert v2_certificate._dormant(values) is expected
    assert forms.port_dormant(values) is expected
    assert material_model._dormant(values, len(values)) is expected


@pytest.mark.parametrize("mutation", ["declared_system", "label_entries_dropped"])
def test_cf7_n6_mutations_are_rank_deficient(
    mutation: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    sheet, problem, result = _feed_z()
    if mutation == "declared_system":
        monkeypatch.setattr(v2_certificate, "_opened", lambda matrix, swaps, columns: matrix)
    else:
        monkeypatch.setattr(v2_certificate, "_label_entries", lambda swaps: [])
    found = certify(evidence(sheet, problem, result))
    status = found.certificate.verification_status
    print(f"\nCF-7 N6 {mutation}: {status}; {found.certificate.regularity.status}")
    assert status == "UNVERIFIED"
    assert found.certificate.regularity.status == "RANK_DEFICIENT"
