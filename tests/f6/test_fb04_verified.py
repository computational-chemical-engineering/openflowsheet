"""SL-17 (F6-S3; LINE07-slice D-S6, S-2): FB-04 through the internal v2-compiled route
(`application/v2_compiled_run.py`) is `VERIFIED` with every one of D-S6's eight checks passing,
against the 50-digit `benchmarks/f5/fb04/reference.json` at S-2's tolerances (β 1e-9 absolute,
ĥ and W 1e-9 relative, T 3e-9 K); E-F4-5 (a +1e6 J/mol formation enthalpy moves no scale, step
bound, tolerance or verdict); E-F6-22 (an outlet ĥ outside the method's domain fails
`stream_point_refused(S2)`); and one mutation per D-S6 check 1 to 5 and 7 that fails it.

The policy is the route's registered one, `F6-compiled-v1` (`F6_COMPILED_V1`, SL-18a;
`orchestrator/compiled_policy.py` since SL-18d): SYN-001's
kind nominals with ĥ's c_ref·s_T and Ṡ's `heat_rate`/`temperature` (ruling F6-S1 §6 item 6),
SL-15's row tolerances (absolute, relative 0), and D6's registered `energy_check`. It replaced
SL-17's test-only `F6-S3-fb04`, which differed from it in the id alone (F6 decision S18a-6). Run
with `-s` for the numbers.

TB.2 (`docs/derivations/L07-SPEC1-rulings.md` 4.3): the case declares no phase, by either of its two
readings, the revision's and `std.turbine`'s registered state points.
"""

from __future__ import annotations

import copy
import json
import math
import sys
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from typing import Any, Final

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "f4"))

from compose_support import (  # type: ignore[import-not-found]  # noqa: E402
    stack,
    water_with_formation,
)

from openflowsheet.application.v2_compiled_run import (
    V2CompiledRun,
    run_v2_compiled,
)
from openflowsheet.material.scales import PolicyScalesError
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1
from openflowsheet.registry import default_registry
from openflowsheet.run.identity import floats_in, r0_projection
from openflowsheet.run.solution_state import inconsistencies_v2
from openflowsheet.verify.phase_report import PhaseReport
from openflowsheet.verify.v2_certificate import V2Evidence, certify

ROOT: Final = Path(__file__).resolve().parents[2]
REVISION: Final[dict[str, Any]] = json.loads(
    (ROOT / "benchmarks/f5/fb04/revision.json").read_text(encoding="utf-8")
)
REF: Final[dict[str, Any]] = json.loads(
    (ROOT / "benchmarks/f5/fb04/reference.json").read_text(encoding="utf-8")
)
POLICY: Final = F6_COMPILED_V1
H_S2, P_S1, N_S2, WORK = "S2~h", "S1~P", "S2@mixed~n[H2O]", "turbine~W[work]"
#: D-S6's eight checks by id prefix.
CHECKS: Final = {
    1: "residual.",
    2: "state_point.",
    3: "material_balance.",
    4: "energy_balance.",
    5: "phase_admissibility.turbine#",
    6: "stream_point.",
    7: "bounds_and_domain.turbine.",
}


@pytest.fixture(scope="module")
def run() -> V2CompiledRun:
    return run_v2_compiled(REVISION, stack(), POLICY)


def _ref(*path: str) -> Decimal:
    node: Any = REF
    for key in path:
        node = node[key]
    return Decimal(node)


def _check(found: V2CompiledRun | Any, check_id: str) -> Any:
    certificate = found.certificate
    (check,) = [c for c in certificate.checks if c.id == check_id]
    return check


# -- acceptance 2: VERIFIED, every check passes, the reference --


def test_fb04_is_verified_with_every_d_s6_check_passing(run: V2CompiledRun) -> None:
    certificate = run.certificate
    print(f"\n{run.result.render()}")
    assert run.result.outcome == "CONVERGED", run.result.message
    assert certificate.verification_status == "VERIFIED", certificate.limitations
    assert [c.id for c in certificate.checks if c.result not in ("pass", "not_applicable")] == []
    for number, prefix in CHECKS.items():
        assert any(c.id.startswith(prefix) and c.result == "pass" for c in certificate.checks), (
            number
        )
    assert certificate.regularity.status == "NO_RANK_LOSS_DETECTED"  # check (8)
    rows = [c for c in certificate.checks if c.category == "residual" and c.id.startswith("res")]
    worst = max(rows, key=lambda c: abs(c.value) / c.tolerance)
    energy = _check(run, "energy_balance.turbine")
    equilibrium = _check(run, "phase_admissibility.turbine#isen.equilibrium")
    print(
        f"  (1) max |r|/tol {abs(worst.value) / worst.tolerance:.3e} ({worst.id}, |r| "
        f"{abs(worst.value):.3e})\n  (2) recomposed floats bitwise equal: "
        f"{run.certified.recomposed_floats}\n  (4) energy residual {energy.value:.3e} W vs tau_E "
        f"{energy.tolerance:.6e} W (reference {float(_ref('tau_E_turbine')):.6e})\n"
        f"  (5) |ln f_V - ln f_L| at isen {abs(equilibrium.value):.3e} (<= 1e-10)\n"
        f"  (8) regularity {certificate.regularity.status}, rcond_1 "
        f"{certificate.regularity.rcond_1:.3e}"
    )
    # ADR 0081 D3 (WO-VS1-2; re-taken on wp/STAB1, ADR 0080 D4): `state_point` compares every
    # output of each claimed phase model (`MaterialModel.phase_outputs`), 48 floats; before D3 the
    # point evaluation's 11 (feed 4, in 3, isen 4 outputs)
    assert run.certified.recomposed_floats == 48
    assert abs(energy.value) <= energy.tolerance  # E-F6-16
    assert math.isclose(energy.tolerance, float(_ref("tau_E_turbine")), rel_tol=1e-12)
    model_version = run.problem.backend.metadata.model_version
    assert model_version == run.problem.compiled.model_version  # G2 on the route


def test_fb04_outlet_matches_the_reference_at_s2_tolerances(run: V2CompiledRun) -> None:
    at = run.state()
    (outlet,) = [s for s in run.certified.stream_points if s.connection == "S2"]
    amounts = dict(outlet.amounts)
    beta = amounts["VAPOR"] / at[N_S2]
    found = {
        "beta": abs(float(Decimal(beta) - _ref("outlet", "beta_VAPOR"))),
        "h_rel": abs(
            float(
                (Decimal(at[H_S2]) - _ref("outlet", "h_mass_elemental"))
                / _ref("outlet", "h_mass_elemental")
            )
        ),  # noqa: E501
        "T": abs(float(Decimal(outlet.temperature) - _ref("outlet", "T"))),
        "W_rel": abs(float((Decimal(at[WORK]) - _ref("W")) / _ref("W"))),
    }
    print(
        f"\n  outlet beta {beta!r} h {at[H_S2]!r} J/kg T {outlet.temperature!r} K W {at[WORK]!r} W"
        f" {outlet.signature}\n  |d| beta {found['beta']:.3e} h_rel {found['h_rel']:.3e} T "
        f"{found['T']:.3e} W_rel {found['W_rel']:.3e}"
    )
    assert outlet.signature == ("VAPOR", "LIQUID")
    assert found["beta"] <= 1e-9
    assert found["h_rel"] <= 1e-9
    assert found["T"] <= 3e-9
    assert found["W_rel"] <= 1e-9
    assert at[WORK] < 0.0


def test_fb04_phase_report_and_solution_state(run: V2CompiledRun) -> None:
    report = run.certificate.phase_report
    assert report is not None
    found = {p.point_id: (set(p.labels), p.phase_stability.claim_level) for p in report.points}
    assert found == {
        "feed#feed": ({"VAPOR"}, "exact"),
        "turbine#in": ({"VAPOR"}, "exact"),
        "turbine#isen": ({"VAPOR", "LIQUID"}, "exact"),
    }
    certificate = run.artifacts["solution-certificate.json"]
    assert inconsistencies_v2(run.solution_state, certificate) == ()
    projection = r0_projection(run.artifacts)
    assert floats_in(projection) == []
    assert [p["signature"] for p in projection["solution_state"]["state_points"]] == [
        "VAPOR",
        "VAPOR",
        "VAPOR+LIQUID",
    ]


# -- TB.2: no phase is declared --


def _declared_phases(node: Any, at: str = "") -> list[str]:
    """The path of every `phase_assertion` and `phase_capability` member anywhere under `node`."""
    if isinstance(node, dict):
        here = [f"{at}/{k}" for k in node if k in ("phase_assertion", "phase_capability")]
        return here + [p for k, v in node.items() for p in _declared_phases(v, f"{at}/{k}")]
    if isinstance(node, list):
        return [p for i, v in enumerate(node) for p in _declared_phases(v, f"{at}/{i}")]
    return []


def _turbine_candidates(revision: dict[str, Any]) -> dict[str, Any]:
    """State point id -> `candidates` of the turbine the revision names, from the registered
    manifest the route resolves (model and version exact)."""
    (model,) = [i["model"] for i in revision["instances"] if i["id"] == "turbine"]
    assert model["id"] == "std.turbine"
    found = default_registry().resolve("unit_model", model["id"], model["version"])
    return {p["id"]: p["candidates"] for p in found.document["payload"]["state_points"]}


def test_tb_2_no_phase_is_declared() -> None:
    """TB.2 reads both: the revision has no `phase_assertion` and no `phase_capability`, and every
    state point of `std.turbine` leaves its phases to the method. Controls: one of either member
    planted on a connection is found."""
    assert _declared_phases(REVISION) == []
    assert _turbine_candidates(REVISION) == {"in": "method", "isen": "method"}
    for member, value in (("phase_assertion", "VAPOR"), ("phase_capability", "vapor")):
        planted = copy.deepcopy(REVISION)
        planted["connections"][1][member] = value
        assert _declared_phases(planted) == [f"/connections/1/{member}"]


# -- acceptance 3: E-F4-5 --


def _with_record(offset: float) -> V2CompiledRun:
    store = stack()
    lock = water_with_formation(store, offset)
    revision = copy.deepcopy(REVISION)
    revision["component_set"]["components"][0]["record"] = lock.document["components"][0]["record"]
    return run_v2_compiled(revision, store, POLICY)


def test_e_f4_5_a_formation_shift_moves_no_scale_bound_tolerance_or_verdict() -> None:
    base, shifted = _with_record(0.0), _with_record(1.0e6)
    for found in (base, shifted):
        assert found.certificate.verification_status == "VERIFIED", found.certificate.limitations
    assert base.problem.scaling == shifted.problem.scaling
    assert base.problem.row_tolerance == shifted.problem.row_tolerance
    bounds = [
        (base.problem.model.point_scales(p), shifted.problem.model.point_scales(p))
        for p in base.problem.compiled.points
    ]
    assert all(a == b for a, b in bounds)
    tolerances = [
        (c.id, c.tolerance, d.tolerance)
        for c, d in zip(base.certificate.checks, shifted.certificate.checks, strict=True)
    ]
    # E-F4-5 names scales, step bounds and the verdict. τ_E reads |W| (D6), a solved value whose
    # last digits move with the shifted ĥ's rounding (ĥ ~ 5.6e7 J/kg after the shift): it may move
    # by rounding, never by the shift itself.
    moved = [(i, a, b) for i, a, b in tolerances if a != b]
    worst = max((abs(b - a) / a for _, a, b in moved), default=0.0)
    print(f"\n  tolerances moved by rounding: {len(moved)}, worst relative {worst:.3e}")
    assert worst <= 1e-12
    h0, h1 = base.state()[H_S2], shifted.state()[H_S2]
    print(
        f"\n  E-F4-5: S2~h {h0!r} -> {h1!r} J/kg (shift {h1 - h0:.6e}); point scales "
        f"{[str(a) for a, _ in bounds]}; tau_E {_check(base, 'energy_balance.turbine').tolerance!r}"
        f" -> {_check(shifted, 'energy_balance.turbine').tolerance!r}; verdict "
        f"{base.certificate.verification_status} -> {shifted.certificate.verification_status}"
    )
    assert h1 - h0 == pytest.approx(1.0e6 / 0.018015268, rel=1e-6)


# -- acceptance 4: E-F6-22 and one mutation per check --


def _mutated(run: V2CompiledRun, **changes: Any) -> Any:
    return certify(replace(run.evidence, **changes))


def _x(run: V2CompiledRun, **values: float) -> tuple[float, ...]:
    at = run.state()
    at.update(values)
    return tuple(at[v] for v in run.problem.variable_ids)


def _failed(certified: Any, check_id: str) -> None:
    check = _check(certified, check_id)
    print(f"  {check_id}: {check.result} {check.value} {check.tolerance} {check.reason}")
    assert check.result == "fail"
    assert certified.certificate.verification_status != "VERIFIED"


def test_e_f6_22_an_outlet_outside_the_domain_fails_stream_point_refused(
    run: V2CompiledRun,
) -> None:
    certified = _mutated(run, x=_x(run, **{H_S2: 5.0e7}))
    _failed(certified, "stream_point.S2")
    assert _check(certified, "stream_point.S2").reason == "stream_point_refused(S2)"
    # E-VS1-7.4: S2 has no claim source (ADR 0081 D5 (c)), so its re-flash still refuses it
    assert dict(certified.stream_sources)["S2"] == "rediscovered"


def test_mutation_1_a_moved_outlet_fails_its_row(run: V2CompiledRun) -> None:
    certified = _mutated(run, x=_x(run, **{H_S2: run.state()[H_S2] + 1.0}))
    _failed(certified, "residual.turbine.mch_energy")


class _OneUlp:
    """The solver model with its face's ln φ moved by one ulp at one phase (check (2)'s mutation,
    re-targeted by ADR 0081 E-VS1-9.3 from the point evaluation to the solver face: D3 compares
    the phase models' outputs at each claimed phase). `point` names the point whose first
    claimed phase moves (`None`: every point's); `on_values` moves the point evaluation's first
    value instead (the seam before VS1)."""

    def __init__(self, model: Any, point: str | None = None, on_values: bool = False) -> None:
        self._model = model
        self._point = point
        self._on_values = on_values
        self._moved: set[str] = set()

    def signature(self, point: str) -> Any:
        return self._model.signature(point)

    def point_composition(self, point: str) -> Any:
        return self._model.point_composition(point)

    def evaluate(self, point: str, inputs: Any) -> Any:
        found = self._model.evaluate(point, inputs)
        if not self._on_values:
            return found
        values = (math.nextafter(found.values[0], math.inf), *found.values[1:])
        return replace(found, values=values)

    def phase_outputs(self, point: str, *arguments: Any) -> Any:
        found = self._model.phase_outputs(point, *arguments)
        if self._on_values or (self._point not in (None, point)) or point in self._moved:
            return found
        self._moved.add(point)
        return tuple(
            (
                name,
                (math.nextafter(values[0], math.inf), *values[1:]) if name == "ln_phi" else values,
            )
            for name, values in found
        )


def test_e_vs1_2_1_every_id_result_as_the_parent(run: V2CompiledRun) -> None:
    """ADR 0081 E-VS1-2.1: VERIFIED, every (id, result) the parent's (bad82fdd, before WO-VS1-2;
    `tests/f5/data/vs1_parent_certificates.json`)."""
    parent = json.loads(
        (ROOT / "tests/f5/data/vs1_parent_certificates.json").read_text(encoding="utf-8")
    )["FB-04"]
    assert run.certificate.verification_status == "VERIFIED" == parent["status"]
    # VR's rows (main, merged on wp/STAB1 at the close-out; ADR 0065 Amendment VR, ADR 0064
    # Amendment VR D7; DECISION LINE07-PERF-M-repin) postdate the parent: judged apart
    checks = [[c.id, c.result] for c in run.certificate.checks]
    assert [c for c in checks if not _vr(c[0])] == parent["checks"]
    assert [c for c in checks if _vr(c[0])] == [
        ["specification.n_feed", "pass"],
        ["phase_admissibility.phase_report", "pass"],
    ]


def _vr(check_id: str) -> bool:
    return check_id.startswith("specification.") or check_id == "phase_admissibility.phase_report"


def test_mutation_2_a_recomposed_value_one_ulp_off_fails(run: V2CompiledRun) -> None:
    """E-VS1-9.3: one ulp of ln φ on the solver face at one phase fails `state_point`."""
    certified = _mutated(run, solver_model=_OneUlp(run.evidence.solver_model, "turbine#isen"))
    _failed(certified, "state_point.turbine#isen")
    assert _check(certified, "state_point.turbine#isen").value >= 1.0


def test_e_vs1_9_3_one_ulp_on_the_point_evaluation_is_a_valid_claim(run: V2CompiledRun) -> None:
    """E-VS1-9.3's twin (the seam's move, recorded): the same ulp on the solver model's point
    evaluation (the seam before VS1) passes `state_point` and every row: the claim (T, slots)
    does not carry the outputs."""
    certified = _mutated(run, solver_model=_OneUlp(run.evidence.solver_model, on_values=True))
    found = [(c.id, c.result) for c in certified.certificate.checks]
    assert found == [(c.id, c.result) for c in run.certificate.checks]
    assert certified.certificate.verification_status == "VERIFIED"


@pytest.mark.parametrize("which", ["T", "n"])
def test_a_faceless_claim_one_ulp_off_its_evaluation_fails(run: V2CompiledRun, which: str) -> None:
    """STAB1 review should-fix 2: `turbine#isen` (C = 1 on a delegating method: faceless, its
    evaluation re-solved at the claim's signature). A claim whose T or first slot amount is one
    ulp off what that evaluation holds fails `state_point` by one float, so checks (1), (5) and (8)
    judge one state; the unmoved claim passes with value 0."""
    point = "turbine#isen"

    def seam(claims: Any) -> Any:
        claim = claims[point]
        if which == "T":
            moved = replace(claim, temperature=math.nextafter(claim.temperature, math.inf))
        else:
            first = claim.slots[0]
            n = (math.nextafter(first.n[0], math.inf), *first.n[1:])
            moved = replace(claim, slots=(replace(first, n=n), *claim.slots[1:]))
        return {**claims, point: moved}

    assert _check(run, f"state_point.{point}").value == 0.0
    certified = certify(run.evidence, claim_override=seam)
    _failed(certified, f"state_point.{point}")
    assert _check(certified, f"state_point.{point}").value == 1.0


def test_mutation_3_an_unbalanced_amount_fails_the_material_balance(run: V2CompiledRun) -> None:
    certified = _mutated(run, x=_x(run, **{N_S2: 100.0 + 1e-6}))
    _failed(certified, "material_balance.turbine.H2O")


def test_mutation_4_work_off_by_two_tau_e_fails_the_energy_balance(run: V2CompiledRun) -> None:
    tau = _check(run, "energy_balance.turbine").tolerance
    certified = _mutated(run, x=_x(run, **{WORK: run.state()[WORK] + 2.0 * tau}))
    _failed(certified, "energy_balance.turbine")


def test_mutation_5_a_one_phase_report_at_isen_fails_the_phase_check(run: V2CompiledRun) -> None:
    report = run.certificate.phase_report
    assert report is not None
    points = tuple(
        replace(p, signature="VAPOR", labels=("VAPOR",)) if p.point_id == "turbine#isen" else p
        for p in report.points
    )
    certified = _mutated(run, phase_report=PhaseReport(points))
    _failed(certified, "phase_admissibility.turbine#isen.signature")


def test_mutation_7_an_outlet_pressure_above_the_inlet_fails_p_out(run: V2CompiledRun) -> None:
    units = tuple(
        replace(u, parameters={**(u.parameters or {}), "p_spec": run.state()[P_S1] + 1.0})
        if u.instance == "turbine"
        else u
        for u in run.evidence.units
    )
    certified = _mutated(run, units=units)
    _failed(certified, "bounds_and_domain.turbine.p_out")


def test_a_policy_without_energy_check_is_refused_before_the_solve() -> None:
    """DECISION S3-4: the material model needs D6's constants to solve a PH or PS point, so a
    policy without `energy_check` cannot reach the certificate; the route refuses it typed."""
    with pytest.raises(PolicyScalesError, match="energy_check"):
        run_v2_compiled(REVISION, stack(), replace(POLICY, energy_check=None))


def test_the_evidence_type_is_the_route_s(run: V2CompiledRun) -> None:
    assert isinstance(run.evidence, V2Evidence)


def test_e_vs1_10_2_fb04_audit(run: V2CompiledRun) -> None:
    """ADR 0081 E-VS1-10.2, the audit's FB-04 CI test (D6): every audit row passes, `stability`
    and `scan` `not_applicable` (C = 1); the default (id, result) and status kept."""
    certified = certify(run.evidence, audit=True)
    checks = {c.id: c for c in certified.certificate.checks}
    rows = {c.id: c for c in certified.certificate.checks if c.id.startswith("audit.")}
    for check in rows.values():
        print(f"\n10.2 {check.id}: {check.result} {check.value!r} {check.reason}")
    default = [(c.id, c.result) for c in run.certificate.checks]
    assert [(c.id, c.result) for c in certified.certificate.checks][: len(default)] == default
    assert certified.certificate.verification_status == run.certificate.verification_status
    assert rows
    for check_id, check in rows.items():
        kind = check_id.split(".")[1]
        if kind in ("stability", "scan"):
            assert check.result == "not_applicable", check
        else:
            assert check.result == "pass", check
    scans = [c for i, c in checks.items() if i.startswith("audit.scan.")]
    assert scans and all(c.reason == "scan_support_not_binary" for c in scans)
