"""LINE07 F6-WO7s (ADR 0065 D10, signal part): probes, parameter and specification sinks and the
`{signal: c}` specification target on the compiled route (`units_v2.signals`).

The cases are W3-WO3b's heaters in T mode (`test_w3_heaters.heater_revision`: E-101, streams
5 -> 6, 515.15 K; V-100, streams 7 -> 8, 443.15 K) run through `run_v2_compiled` under
F6-compiled-v1, with signal connections added. Run with `-s` for the numbers.
"""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path
from typing import Any, Final

import pytest
from test_component_separator import _run, _spec, separator_revision, stack
from test_w3_heaters import heater_revision
from test_w3_pr_states import _instance, _quantity

from openflowsheet.application.v2_compiled_run import V2RunRefusedError
from openflowsheet.application.validation import v2_admission
from openflowsheet.material.vid import VariableId
from openflowsheet.revision_v2 import parse
from openflowsheet.units_v2.signals import signal_variable_id

SRC: Final = Path(__file__).resolve().parents[2] / "src" / "openflowsheet"
#: E-101's registered outlet T (K) and stream 5's registered EDC amount (mol/s).
T_6: Final = 515.15
N_5_EDC: Final = 335.99434814814816


def _signal(ident: str, probe: dict[str, Any], sink: dict[str, Any], kind: str) -> dict[str, Any]:
    return {
        "id": ident,
        "kind": "signal",
        "from": {"probe": probe},
        "to": sink,
        "definition": "signal-v1",
        "quantity_kind": kind,
    }


def _two_trains() -> dict[str, Any]:
    """E-101 (T mode on S6) and V-100 (T mode on S8, its specification `T_8`) side by side."""
    document, other = heater_revision("E-101"), heater_revision("V-100")
    document["instances"] += other["instances"]
    document["connections"] += other["connections"]
    document["specifications"] += [
        {**s, "id": "T_8"} if s["id"] == "T_out" else s for s in other["specifications"]
    ]
    return document


def _checks(run: Any) -> dict[str, Any]:
    return {c.id: c for c in run.certificate.checks}


def test_2_4_a_probe_on_a_derived_t_sinks_into_a_specification() -> None:
    """(2) `C1` probes S6's T through its state point; (4) it sinks into `T_8`, whose row reads
    `C1~s` in place of its declared 443.15 K: S8 leaves at S6's T."""
    document = _two_trains()
    probe = {"derived": "T", "version": "1.0.0", "stream": "S6"}
    document["connections"].append(_signal("C1", probe, {"specification": "T_8"}, "temperature"))
    run = _run(document)
    state, checks = run.state(), _checks(run)
    temperatures = {p.connection: p.temperature for p in run.certified.stream_points}
    tau = float(checks["residual.C1#probe"].tolerance)
    print(
        f"\n{run.result.outcome} {run.certificate.verification_status}: C1~s {state['C1~s']!r} K, "
        f"T(S6) {temperatures['S6']!r} K, T(S8) {temperatures['S8']!r} K, tau {tau!r} K; "
        f"specification.T_8 {checks['specification.T_8'].reason}"
    )
    assert run.certificate.verification_status == "VERIFIED"
    assert "C1~s" in run.problem.variable_ids and "C1#probe" in run.problem.compiled.rows
    assert abs(state["C1~s"] - temperatures["S6"]) <= tau
    assert abs(temperatures["S8"] - state["C1~s"]) <= tau
    assert "T_8~p" not in run.problem.compiled.spec.parameter_ids
    assert checks["specification.T_8"].reason == f"target {state['C1~s']!r} K"


def test_a_signal_target_pins_the_probed_variable() -> None:
    """`{signal: C2}` pins `C2~s`, so the feed amount `C2` probes (its own specification
    removed); `C2` sinks into V-100's feed amount `n_7_EDC`."""
    document = _two_trains()
    document["specifications"] = [s for s in document["specifications"] if s["id"] != "n_5_EDC"]
    sink = {"specification": "n_7_EDC"}
    document["connections"].append(
        _signal("C2", {"variable": "S5@mixed~n[EDC]"}, sink, "molar_flow")
    )
    target = {"signal": "C2"}
    document["specifications"].append(_spec("N_sig", target, "molar_flow", "mol/s", N_5_EDC))
    run = _run(document)
    state = run.state()
    n_5, n_7 = state["S5@mixed~n[EDC]"], state["S7@mixed~n[EDC]"]
    print(f"\nC2~s {state['C2~s']!r} mol/s, S5 {n_5!r}, S7 {n_7!r}")
    assert run.certificate.verification_status == "VERIFIED"
    assert state["C2~s"] == n_5 == n_7 == N_5_EDC


def test_3_a_parameter_sink_makes_the_parameter_a_column() -> None:
    """(3) `C3` probes S6's P into E-101's manipulable `pressure_drop`: one variable `C3~s`, no
    parameter, so `P_6 = P_5 - P_6`."""
    document = heater_revision("E-101")
    sink = {"instance": "E-101", "parameter": "pressure_drop"}
    document["connections"].append(_signal("C3", {"variable": "S6~P"}, sink, "pressure"))
    run = _run(document)
    state = run.state()
    print(f"\nC3~s {state['C3~s']!r} Pa, P5 {state['S5~P']!r} Pa, P6 {state['S6~P']!r} Pa")
    assert run.certificate.verification_status == "VERIFIED"
    assert "E-101~p[pressure_drop]" not in run.problem.compiled.spec.parameter_ids
    assert state["C3~s"] == state["S6~P"] == state["S5~P"] / 2


def test_3_a_sink_into_a_parameter_that_is_not_manipulable_is_refused() -> None:
    document = separator_revision("T-100")
    sink = {"instance": "T-100", "parameter": "p_top"}
    document["connections"].append(_signal("C4", {"variable": "S10~P"}, sink, "pressure"))
    expected = "parameter_not_manipulable"
    with pytest.raises(V2RunRefusedError) as refused:
        _run(document)
    assert expected in {c.code for c in refused.value.refusals}
    admission = v2_admission(parse(document))
    assert admission.outcome == "refused"
    assert expected in {c.code for c in admission.refusals}


def test_5_the_compiled_route_refuses_no_signal_construct() -> None:
    """(5) No `construct_unavailable` for a signal, probe, parameter sink or specification sink on
    the compiled route (DECISION F6-WO7-1's scope), nor for an energy connection, target or
    probe (F6-WO7c item 3)."""
    files = [*SRC.glob("units_v2/**/*.py"), *SRC.glob("application/v2_*.py")]
    files += SRC.glob("verify/v2_*.py")
    construct = re.compile(r'(?:_unavailable\(\s*|"construct":\s*)f?"(\w+):')
    found = {m.group(1) for f in files for m in construct.finditer(f.read_text(encoding="utf-8"))}
    assert "derived" in found  # the scan reads the refusals that remain
    assert not found & {"energy", "signal", "probe", "parameter", "specification_sink"}


def test_the_signal_variable_is_the_vid_rendering() -> None:
    """`units_v2.signals.signal_variable_id` spells `material.vid`'s rendering (uid alphabet)."""
    for connection in ("C1", "a.b:c-d_e", "9"):
        assert signal_variable_id(connection) == VariableId((connection,), "s").render()


# -- F6-WO7b: `std.pid` on the compiled route (registration, refusals, compile) ----------------

#: (L, M, t, Theta, N, I, J) dimension vectors of the pid's parameters.
_TEMPERATURE: Final = [0, 0, 0, 1, 0, 0, 0]
_HEAT_RATE: Final = [2, 1, -3, 0, 0, 0, 0]


def _pid_loop(
    out_min: float = 0.0,
    out_max: float = 1.0e9,
    law: str = "pi",
    sp: float = T_6,
) -> dict[str, Any]:
    """E-101 with `T_out` replaced by a duty specification `Q_E101` sunk from `P-1`'s `out`, and
    `P-1`'s `pv` a probe of S6's derived T (setpoint E-101's registered T_6, reverse acting)."""
    document = heater_revision("E-101")
    document["specifications"] = [s for s in document["specifications"] if s["id"] != "T_out"]
    duty = {"variable": "E-101~Q[duty]"}
    document["specifications"].append(_spec("Q_E101", duty, "heat_rate", "W", 0.0))
    meaning = "F6-WO7b compile case"
    parameters = {
        "sp": _quantity("temperature", "K", sp, _TEMPERATURE, meaning),
        "out_min": _quantity("heat_rate", "W", out_min, _HEAT_RATE, meaning),
        "out_max": _quantity("heat_rate", "W", out_max, _HEAT_RATE, meaning),
        "action": "reverse",
        "law": law,
        "gain": _quantity("dimensionless", "1", 1.0, [0] * 7, meaning),
    }
    document["instances"].append(_instance("P-1", "std.pid", "controller", parameters))
    probe = {"derived": "T", "version": "1.0.0", "stream": "S6"}
    pv, out = {"instance": "P-1", "port": "pv"}, {"instance": "P-1", "port": "out"}
    document["connections"] += [
        _signal("C1", probe, pv, "temperature"),
        {**_signal("C2", {}, {"specification": "Q_E101"}, "heat_rate"), "from": out},
    ]
    return document


def _refused(document: dict[str, Any]) -> set[tuple[str, tuple[tuple[str, Any], ...]]]:
    with pytest.raises(V2RunRefusedError) as refused:
        _run(document)
    return {(c.code, tuple(sorted(c.params.items()))) for c in refused.value.refusals}


def test_wo7b_std_pid_is_registered_with_its_coordinate() -> None:
    """`std.pid` is in `std.json` with sheet §4.10's coverage (no feed; DECISION F6-WO7b-5), and
    `controller_regime` is a built-in discrete coordinate."""
    from openflowsheet.registry import Registry, discovery

    registry = Registry.build(builtin_tables=discovery.builtin_tables())
    unit = registry.resolve("unit_model", "std.pid")
    assert unit.status == "implemented"
    assert unit.payload["coverage"] == {"parameters": {}, "specifications": []}
    assert registry.resolve("discrete_coordinate", "controller_regime").status == "implemented"


def test_wo7b_out_min_above_out_max_is_refused() -> None:
    """D2: out_min <= out_max; Q-F6-WO7b-B's code names the instance and `out_min`."""
    found = _refused(_pid_loop(out_min=2.0e9, out_max=1.0e9))
    assert ("parameter_quantity_invalid", (("instance", "P-1"), ("parameter", "out_min"))) in found


def test_wo7b_a_proportional_only_law_is_refused_in_steady_mode() -> None:
    """Steady mode needs integral action: `law: p` is `mode_unsupported(steady,
    proportional_only)` (ruling Q-F6-WO7b-C)."""
    found = _refused(_pid_loop(law="p"))
    assert ("mode_unsupported", (("mode", "steady"), ("reason", "proportional_only"))) in found


def test_wo7b_a_pid_loop_compiles(monkeypatch: pytest.MonkeyPatch) -> None:
    """The loop compiles: the pid's row `P-1.pid` (tracking: sp - pv, in K) and its owned variable
    `C2~s`, the probe row `C1#probe` and variable `C1~s`; the duty specification reads `C2~s` in
    place of its parameter. It need not start or solve yet (F6-WO7b2): the run stops at its
    start."""
    from openflowsheet.application import v2_compiled_run

    class _CompiledError(Exception):
        pass

    def stop(problem: Any, *_: Any, **__: Any) -> None:
        raise _CompiledError(problem)

    monkeypatch.setattr(v2_compiled_run, "_start", stop)
    with pytest.raises(_CompiledError) as compiled:
        _run(_pid_loop())
    problem = compiled.value.args[0]
    rows, variables = problem.compiled.rows, problem.variable_ids
    assert {"P-1.pid", "C1#probe"} <= set(rows)
    assert {"C1~s", "C2~s", "E-101~Q[duty]"} <= set(variables)
    assert "Q_E101~p" not in problem.compiled.spec.parameter_ids


#: The verifier's check of the claimed regime (F6-WO7b4).
REGIME: Final = "phase_admissibility.P-1.controller_regime"


def _regimes(run: Any) -> list[str]:
    return [a.signature[-1][2] for a in run.result.attempts]


def test_wo7b2_a_reachable_setpoint_converges_tracking() -> None:
    """Acceptance 1: the loop opens `tracking` and converges there with S6's T at sp (the
    probe's `C1~s`) within the row's certificate tolerance. F6-WO7b4: the declared duty is 0 W
    (FINDING F6-WO7s-F1's case), the heater starts at T = sp, and the run is `VERIFIED`."""
    run = _run(_pid_loop())
    problem, result = run.problem, run.result
    at = {v: i for i, v in enumerate(problem.variable_ids)}
    pv, out = result.x[at["C1~s"]], result.x[at["C2~s"]]
    tolerance = problem.row_tolerance["P-1.pid"]
    print(f"\ntracking: T = {pv!r} K, sp = {T_6} K, |T - sp| = {abs(pv - T_6):.3e} <= {tolerance}")
    print(f"tracking: Q = {out!r} W; outcome {result.outcome}")
    assert result.outcome == "CONVERGED"
    assert _regimes(run) == ["tracking"]
    assert abs(pv - T_6) <= tolerance
    assert result.near_threshold["P-1"] == ()
    checks = _checks(run)
    print(f"tracking: residual.C1#xform = {checks['residual.C1#xform'].value!r}")
    assert run.certificate.verification_status == "VERIFIED"
    assert (checks["residual.P-1.pid"].result, checks[REGIME].result) == ("pass", "pass")
    assert checks["residual.C1#xform"].result == "pass"
    assert run.notices == ()


def test_wo7b4_the_loop_starts_at_its_setpoint() -> None:
    """FINDING F6-WO7s-F1, DECISION F6-WO7b-12: with the duty declared 0 W the start holds S6's T
    at sp, and the duty and the controller's `out` at the duty that T needs, so every row of the
    loop holds at x0."""
    from openflowsheet.application import v2_compiled_run

    problem = _run(_pid_loop()).problem
    x = v2_compiled_run._start(problem)
    start = dict(zip(problem.variable_ids, x, strict=True))
    assert start["C1~s"] == pytest.approx(T_6, abs=1e-9)
    assert start["C2~s"] == start["E-101~Q[duty]"] > 1.0e7


def test_wo7b2_an_unreachable_setpoint_saturates_high() -> None:
    """Acceptance 2: sp 530 K above what out_max = 14.1 MW reaches: tracking converges above
    out_max, the closure restarts in `saturated_high` (cause `controller_regime_changed(P-1)`),
    which closes with out = out_max and sigma e > 0. The verifier evaluates the claimed regime's
    row in place of `P-1.pid`: `VERIFIED`, with the notice `controller_saturated`."""
    out_max = 1.41e7
    run = _run(_pid_loop(out_max=out_max, sp=530.0))
    problem, result = run.problem, run.result
    at = {v: i for i, v in enumerate(problem.variable_ids)}
    pv, out = result.x[at["C1~s"]], result.x[at["C2~s"]]
    print(f"\nsaturated: {_regimes(run)}, causes {[a.cause for a in result.attempts]}")
    print(f"saturated: out = {out!r} W (out_max {out_max}), T = {pv!r} K < sp 530 K")
    assert result.outcome == "CONVERGED"
    assert _regimes(run) == ["tracking", "saturated_high"]
    assert result.attempts[0].cause == "controller_regime_changed(P-1)"
    assert out == out_max
    assert pv < 530.0
    assert "P-1.saturated_high" in problem.row_ids and "P-1.pid" not in problem.row_ids
    checks = _checks(run)
    assert run.certificate.verification_status == "VERIFIED"
    assert run.evidence.claimed[-1] == ("controller_regime", "P-1", "saturated_high")
    assert checks["residual.P-1.saturated_high"].value == 0.0
    assert checks[REGIME].result == "pass" and "residual.P-1.pid" not in checks
    assert [n.as_document() for n in run.notices] == [
        {"code": "controller_saturated", "params": {"instance": "P-1", "regime": "saturated_high"}}
    ]


def test_wo7b4_an_unreachable_low_setpoint_saturates_low() -> None:
    """sp 300 K below S5's 364 K: `saturated_low` at out_min = 0 W, `VERIFIED`."""
    run = _run(_pid_loop(sp=300.0))
    assert _regimes(run) == ["tracking", "saturated_low"]
    assert run.certificate.verification_status == "VERIFIED"
    assert run.state()["C2~s"] == 0.0
    assert _checks(run)["residual.P-1.saturated_low"].result == "pass"


def _recertified(run: Any, **changes: Any) -> tuple[str, dict[str, str]]:
    """The verdict on `run`'s evidence with `changes`, and its failed checks' reasons by id."""
    from dataclasses import replace

    from openflowsheet.verify.v2_certificate import certify

    certificate = certify(replace(run.evidence, **changes)).certificate
    failed = {c.id: c.reason or "" for c in certificate.checks if c.result == "fail"}
    return certificate.verification_status, failed


@pytest.fixture(scope="module")
def loops() -> dict[str, Any]:
    """The loop's run per regime it closes in."""
    return {
        "tracking": _run(_pid_loop()),
        "saturated_high": _run(_pid_loop(out_max=1.41e7, sp=530.0)),
        "saturated_low": _run(_pid_loop(sp=300.0)),
    }


@pytest.mark.parametrize(
    ("solved", "claimed", "row"),
    [
        ("tracking", "saturated_high", "residual.P-1.saturated_high"),
        ("tracking", "saturated_low", "residual.P-1.saturated_low"),
        ("saturated_high", "tracking", "residual.P-1.pid"),
        ("saturated_high", "saturated_low", "residual.P-1.saturated_low"),
        ("saturated_low", "tracking", "residual.P-1.pid"),
        ("saturated_low", "saturated_high", "residual.P-1.saturated_high"),
    ],
)
def test_wo7b4_an_altered_claim_fails(
    loops: dict[str, Any], solved: str, claimed: str, row: str
) -> None:
    """Each other regime claimed on a solved state fails at that regime's own equation; on a
    saturated state the regime check fails too (between the two saturated claims sigma e has the
    other sign; `tracking` is held to its equation, F6 review M2)."""
    run = loops[solved]
    assert _recertified(run) == ("VERIFIED", {})
    status, failed = _recertified(run, claimed=(("controller_regime", "P-1", claimed),))
    assert status == "FAILED"
    assert set(failed) == ({row} if solved == "tracking" else {row, REGIME})


@pytest.mark.parametrize(
    ("claimed", "reason"),
    [
        ((), "controller_regime_unknown(unclaimed)"),
        ((("controller_regime", "P-1", "manual"),), "controller_regime_unknown(manual)"),
        (
            (("controller_regime", "P-1", "tracking"), ("controller_regime", "P-1", "tracking")),
            "controller_regime_unknown(tracking|tracking)",
        ),
    ],
)
def test_wo7b4_a_missing_or_unknown_claim_fails(
    loops: dict[str, Any], claimed: tuple[tuple[str, str, str], ...], reason: str
) -> None:
    assert _recertified(loops["tracking"], claimed=claimed) == ("FAILED", {REGIME: reason})


def test_wo7b4_a_claim_on_no_controller_fails(loops: dict[str, Any]) -> None:
    claimed = (*loops["tracking"].evidence.claimed, ("controller_regime", "E-101", "tracking"))
    status, failed = _recertified(loops["tracking"], claimed=claimed)
    check = "phase_admissibility.E-101.controller_regime"
    assert (status, failed) == ("FAILED", {check: "undeclared_coordinate"})


@pytest.mark.parametrize("solved", ["saturated_high", "saturated_low"])
def test_wo7b4_a_saturated_claim_with_the_wrong_sign_fails(
    loops: dict[str, Any], solved: str
) -> None:
    """The same state and claim under the other `action` (sigma e of the other sign): every row
    holds and the regime check alone fails."""
    from dataclasses import replace

    run = loops[solved]
    units = tuple(
        replace(u, choices={**u.choices, "action": "direct"}) if u.instance == "P-1" else u
        for u in run.evidence.units
    )
    reason = f"controller_regime_open({solved})"
    assert _recertified(run, units=units) == ("FAILED", {REGIME: reason})


def test_wo7b4_the_verifier_does_not_trust_the_run_s_closure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`controller.closes` patched to accept everything and the solve opened in `saturated_high` at
    out_max = 15 MW: the run converges there with S6 above sp (the wrong sign for a reverse-acting
    loop) and says CONVERGED; the verifier's own condition fails it, by the control error."""
    from openflowsheet.phase import contract
    from openflowsheet.units_v2 import controller

    monkeypatch.setattr(contract, "_OPENS", "saturated_high")
    monkeypatch.setattr(controller, "closes", lambda regime, reading: True)
    run = _run(_pid_loop(out_max=1.5e7))
    checks = _checks(run)
    assert (run.result.outcome, _regimes(run)) == ("CONVERGED", ["saturated_high"])
    assert run.certificate.verification_status == "FAILED"
    assert [c for c in checks if checks[c].result == "fail"] == [REGIME]
    error = run.state()["C1~s"] - T_6
    print(f"\nwrong regime: T - sp = {error!r} K, check value {checks[REGIME].value!r}")
    assert error > 1.0
    assert checks[REGIME].value == error


def test_wo7b4_the_condition_at_its_edges() -> None:
    """Q5.R9's inequalities at the verifier's tolerances: at out = out_max and e = 0 `tracking` and
    `saturated_high` both hold, near threshold; one tolerance off holds, two fail, a NaN fails."""
    from types import SimpleNamespace

    from openflowsheet.verify.v2_controller import Controllers

    signals = [
        {"id": "C1", "from": {}, "to": {"instance": "P", "port": "pv"}},
        {"id": "C2", "from": {"instance": "P", "port": "out"}, "to": {}, "quantity_kind": "k"},
    ]
    values = {"sp": 5.0, "out_min": 0.0, "out_max": 1.0}
    unit = SimpleNamespace(
        instance="P",
        model_id="std.pid",
        choices={"action": "reverse"},
        parameter=lambda name, at: values[name],
    )
    tolerance = {"P.pid": 0.125, "P.saturated_high": 0.25, "P.saturated_low": 0.25}

    def judged(regime: str, pv: float, out: float) -> tuple[str, bool]:
        claimed = [("controller_regime", "P", regime)]
        at = {"C1~s": pv, "C2~s": out}
        (check,) = Controllers([unit], signals, claimed, at, tolerance).checks()
        return check.result, check.near_threshold

    assert judged("tracking", 5.0, 1.0) == judged("saturated_high", 5.0, 1.0) == ("pass", True)
    assert judged("tracking", 5.0, 1.25)[0] == judged("tracking", 5.0, -0.25)[0] == "pass"
    assert judged("tracking", 5.0, 1.5)[0] == judged("tracking", 5.0, -0.5)[0] == "fail"
    assert judged("saturated_high", 5.125, 1.0)[0] == "pass"
    assert judged("saturated_high", 5.25, 1.0)[0] == "fail"
    assert judged("saturated_low", 4.875, 0.0)[0] == "pass"
    assert judged("saturated_low", 4.75, 0.0)[0] == "fail"
    assert judged("saturated_high", 3.0, 1.0) == ("pass", False)
    assert judged("tracking", 5.0, math.nan)[0] == "fail"
    assert judged("saturated_low", math.nan, 0.0)[0] == "fail"


@pytest.mark.parametrize("regime", ["tracking", "saturated_high"])
def test_wo7b4_a_loop_s_run_replays_equal(regime: str, tmp_path: Path) -> None:
    """The run's bundle reproduced by the served path: `MATCH`, the rerun's certificate and state
    byte-equal, the regime's row and check in both."""
    from openflowsheet.application.revision_replay import reproduce_bundle
    from openflowsheet.application.revision_run import run_v2_compiled_session
    from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1
    from openflowsheet.verify.verdict import CheckPolicy

    tracking = regime == "tracking"
    document = _pid_loop() if tracking else _pid_loop(out_max=1.41e7, sp=530.0)
    recorded = run_v2_compiled_session(
        document,
        tmp_path / "run",
        run_id="wo7b4",
        store=stack(),
        policy=F6_COMPILED_V1,
        check_policy=CheckPolicy(),
        policy_requested=F6_COMPILED_V1.policy_id,
    )
    assert recorded.verification_status == "VERIFIED"
    result = reproduce_bundle(
        tmp_path / "run",
        rerun=True,
        rerun_directory=tmp_path / "rerun",
        run_id="wo7b4-rerun",
        store=stack(),
    )
    assert result.report.verdict == "MATCH", result.report
    names = ("solution-certificate.json", "solution-state.json", "run-evidence.json")
    first, second = (
        {n: (tmp_path / run / "artifacts" / n).read_bytes() for n in names}
        for run in ("run", "rerun")
    )
    assert first["solution-certificate.json"] == second["solution-certificate.json"]
    assert first["solution-state.json"] == second["solution-state.json"]
    checks = {c["id"] for c in json.loads(second["solution-certificate.json"])["checks"]}
    assert {REGIME, f"residual.P-1.{'pid' if tracking else regime}"} <= checks
    notices = [n["code"] for n in json.loads(second["run-evidence.json"])["notices"]]
    assert ("controller_saturated" in notices) == (not tracking)


def test_wo7b2_a_wrong_sign_saturated_start_opens_tracking(monkeypatch: pytest.MonkeyPatch) -> None:
    """Acceptance 3 (a): opened in `saturated_high` (the opening patched) at out_max = 15 MW,
    S6 leaves above sp (sigma e < 0): the closure opens `tracking`, which converges at sp. (At
    20 MW the tracking attempt stagnates at S6's T = 535.156 K, not investigated here, so the case
    stays below it.)"""
    from openflowsheet.phase import contract

    monkeypatch.setattr(contract, "_OPENS", "saturated_high")
    run = _run(_pid_loop(out_max=1.5e7))
    at = {v: i for i, v in enumerate(run.problem.variable_ids)}
    assert _regimes(run) == ["saturated_high", "tracking"]
    assert run.result.attempts[0].cause == "controller_regime_changed(P-1)"
    assert run.result.outcome == "CONVERGED"
    assert abs(run.result.x[at["C1~s"]] - T_6) <= run.problem.row_tolerance["P-1.pid"]


def test_wo7b2_an_exhausted_search_ends_cycling(monkeypatch: pytest.MonkeyPatch) -> None:
    """Acceptance 3 (b): a reading that no regime closes (tracking above out_max, each
    saturated regime of the wrong sign) visits tracking, saturated_high, saturated_low; the
    next regime is visited, so the solve ends with ADR 0005's cycle status."""
    from dataclasses import replace

    from openflowsheet.application import v2_compiled_run

    reading = v2_compiled_run.V2Problem.controller_reading

    def never_closes(problem: Any, instance: str, x: Any) -> Any:
        found = reading(problem, instance, x)
        opened = [r.row for r in problem._regime_rows.values()]
        if not opened:
            return replace(found, out=2.0 * found.out_max)
        return replace(found, error=-1.0 if opened == ["P-1.saturated_high"] else 1.0)

    monkeypatch.setattr(v2_compiled_run.V2Problem, "controller_reading", never_closes)
    run = _run(_pid_loop())
    assert _regimes(run) == ["tracking", "saturated_high", "saturated_low"]
    assert run.result.outcome == "ACTIVE_SET_CYCLING"
    assert run.result.attempts[-1].cause == "controller_regime_changed(P-1)"


def test_wo7b2_a_visited_regime_in_a_new_signature_is_cycling() -> None:
    """`controller.exhausted` in a signature not yet used (another coordinate moved since the
    regime was visited): `_restart_opening` ends the solve as `decide`'s cycle status would."""
    from types import SimpleNamespace

    from openflowsheet.orchestrator.phase_contract import Conversion, Decision
    from openflowsheet.phase import contract

    signature = (("controller_regime:P-1", "saturated_high"),)
    conversion = Conversion(
        signature=signature, opening=(), source="closure_projection", cause="c(P-1)"
    )
    decision = Decision("restart", "PHASE_UPDATE_REQUIRED", "", conversion=conversion)
    run = SimpleNamespace(exhausted=signature)
    opened, ended = contract._restart_opening(run, decision)  # type: ignore[arg-type]
    assert opened is None
    assert (ended.kind, ended.outcome, ended.cause) == ("terminal", "ACTIVE_SET_CYCLING", "c(P-1)")


def _dormant(document: dict[str, Any]) -> dict[str, Any]:
    """`document` with stream 5 at n = 0."""
    for specification in document["specifications"]:
        if specification["target"].get("variable", "").startswith("S5@mixed~n"):
            specification["value"] = 0.0
    return document


def test_wo7b_a_pv_on_a_dormant_stream_is_refused() -> None:
    """Sheet §4.9: the loop with S5 (so S6, whose T `pv` probes) dormant is refused at the
    opening, naming the probe's row and its point; the flowing loop is not."""
    with pytest.raises(V2RunRefusedError) as refused:
        _run(_dormant(_pid_loop()))
    assert [r.as_document() for r in refused.value.refusals] == [
        {"code": "inactive_phase_read", "params": {"row": "C1#probe", "phase": "C1#xp"}}
    ]
    assert _run(_pid_loop()).certificate.verification_status == "VERIFIED"


def test_wo7b_a_pv_s_dormant_read_follows_the_signals() -> None:
    """The refusal's reading of a loop's `pv`: a derived probe's point, also through a
    `{signal: c}` target; none for a probe of a variable (an amount is defined at n = 0)."""
    from dataclasses import replace

    from openflowsheet.application.v2_controllers import Loops

    topology = _run(_pid_loop()).problem.topology
    pv, out = topology.signals
    assert pv.probe is not None

    def reads(*signals: Any) -> list[tuple[str, dict[str, Any]]]:
        loops = Loops(topology.units, signals, {}, lambda kind: 1.0)
        return [(r.code, dict(r.params)) for r in loops.dormant_reads(lambda point: True)]

    def probing(target: str) -> Any:
        return replace(pv, probe=replace(pv.probe, target=target, derived=None))

    first = replace(pv, id="C0")
    assert reads(pv, out) == [("inactive_phase_read", {"row": "C1#probe", "phase": "C1#xp"})]
    assert reads(first, probing("C0~s"), out) == [
        ("inactive_phase_read", {"row": "C0#probe", "phase": "C0#xp"})
    ]
    assert reads(probing("S6@mixed~n[EDC]"), out) == []


def test_a_dormant_probe_without_a_controller_is_refused() -> None:
    """F6 review S4 (it closes FINDING F6-WO7s-F2, which ended `LINEAR_SOLVE_FAILED`): S6 dormant
    and probed into V-100's `T_8`, no controller in the revision."""
    document = _dormant(_two_trains())
    probe = {"derived": "T", "version": "1.0.0", "stream": "S6"}
    document["connections"].append(_signal("C1", probe, {"specification": "T_8"}, "temperature"))
    with pytest.raises(V2RunRefusedError) as refused:
        _run(document)
    assert [r.as_document() for r in refused.value.refusals] == [
        {"code": "inactive_phase_read", "params": {"row": "C1#probe", "phase": "C1#xp"}}
    ]


def test_wo7e_the_verifier_reads_no_dormant_probe() -> None:
    """T does not exist at n = 0, so the verifier's own reading of the probe is no pass."""
    from openflowsheet.verify.stream_point import StreamPointInput
    from openflowsheet.verify.v2_signal import signal_checks

    signal = _signal("C1", _T_6, {"specification": "S"}, "temperature")
    streams = {"S6": StreamPointInput("S6", (0.0, 0.0), 0.0, 1e5, "mixed")}
    (row,) = signal_checks([signal], _solved(streams=streams))
    assert (row.result, row.reason) == ("unsupported", "signal_probe_dormant(C1)")


# -- F6-WO7e: the verifier's own reading of a probe (`verify/v2_signal.py`) ---------------------


def _probing(*signals: tuple[str, dict[str, Any], dict[str, Any], str]) -> dict[str, Any]:
    document = _two_trains()
    document["connections"] += [_signal(*signal) for signal in signals]
    return document


_N_7: Final = {"variable": "S7@mixed~n[EDC]"}
_T_6: Final = {"derived": "T", "version": "1.0.0", "stream": "S6"}
#: One case per target form (`{energy}`: `tests/f6/test_energy_connections.py`, PR-1).
_FORMS: Final[dict[str, tuple[tuple[str, dict[str, Any], dict[str, Any], str], ...]]] = {
    "variable": (("C1", _N_7, {"specification": "n_5_EDC"}, "molar_flow"),),
    "derived": (("C1", _T_6, {"specification": "T_8"}, "temperature"),),
    "signal": (
        ("C0", _N_7, {"specification": "n_7_HCl"}, "molar_flow"),
        ("C1", {"signal": "C0"}, {"specification": "n_5_EDC"}, "molar_flow"),
    ),
}


def _planted(monkeypatch: pytest.MonkeyPatch, form: str) -> None:
    """The compiler (so the verifier's fresh compile too) lowers `C1` wrongly: another amount's
    variable, S7's T for S6's, or a factor 1/2 on the signal it reads."""
    from dataclasses import replace

    from openflowsheet.units_v2 import compile as compiler

    lowered, row = compiler._lowered_probes, compiler._probe_row

    def other_stream(signals: Any, lowering: Any) -> Any:
        read = [replace(s, probe=replace(s.probe, derived=("T", "S7"))) for s in signals]
        return lowered(read, lowering)

    def other_variable(signal: Any) -> Any:
        return row(replace(signal, probe=replace(signal.probe, target="S7@mixed~n[VC]")))

    def halved(signal: Any) -> Any:
        found = row(signal)
        if signal.id != "C1":
            return found

        def probe(x: Any, o: Any, p: Any, a: Any) -> Any:
            return x[signal.variable] - 0.5 * x[signal.probed.target]

        return replace(found, equation=replace(found.equation, build=probe))

    if form == "derived":
        monkeypatch.setattr(compiler, "_lowered_probes", other_stream)
    else:
        monkeypatch.setattr(
            compiler, "_probe_row", {"variable": other_variable, "signal": halved}[form]
        )


@pytest.mark.parametrize("form", list(_FORMS))
def test_wo7e_a_planted_probe_fault_is_not_verified(
    form: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The run converges on the wrong signal and every other row passes: only `signal.C1` fails.
    Without the fault the case is VERIFIED with one passing row per probe."""
    run = _run(_probing(*_FORMS[form]))
    assert run.certificate.verification_status == "VERIFIED"
    rows = {k: c.result for k, c in _checks(run).items() if k.startswith("signal.")}
    assert rows == {f"signal.{signal[0]}": "pass" for signal in _FORMS[form]}
    _planted(monkeypatch, form)
    wrong = _run(_probing(*_FORMS[form]))
    row = _checks(wrong)["signal.C1"]
    print(f"\n{form}: {wrong.result.outcome} {row.value!r} (tau {row.tolerance!r}), {row.reason}")
    assert wrong.result.outcome == "CONVERGED"
    assert wrong.certificate.verification_status == "FAILED"
    failed = {c.id for c in wrong.certificate.checks if c.result not in ("pass", "not_applicable")}
    assert failed == {"signal.C1"}


def _solved(**changes: Any) -> Any:
    from openflowsheet.verify.v2_signal import Solved

    at = {"C1~s": 5.0, "Q1~Q": 5.0, "W1~W": -5.0, "C0~s": 5.0}
    energies = [{"id": "Q1", "definition": "heat-v1"}, {"id": "W1", "definition": "work-v1"}]
    given = {
        "at": at,
        "streams": {},
        "energies": energies,
        "tolerance": {"C1#probe": 1e-6, "C1#xform": 1e-6},
        "residual": {},
        "entry": lambda row, column: None,
        "material": lambda: None,
    }
    return Solved(**{**given, **changes})


@pytest.mark.parametrize(
    ("target", "changes", "expected"),
    [
        ({"energy": "Q1"}, {}, ("pass", "probe 5.0 W")),
        ({"energy": "W1"}, {}, ("fail", "probe -5.0 W")),
        ({"signal": "C0"}, {}, ("pass", "probe 5.0 W")),
        ({"energy": "Q9"}, {}, ("unsupported", "signal_target_absent(C1)")),
        ({"variable": "Q1~W"}, {}, ("unsupported", "signal_target_absent(C1)")),
        ({"derived": "T", "stream": "S1"}, {}, ("unsupported", "signal_target_absent(C1)")),
        ({"derived": "v", "stream": "S1"}, {}, ("unsupported", "signal_form_unsupported(C1)")),
        ({"signal": "C0"}, {"tolerance": {}}, ("unsupported", "signal_tolerance_missing(C1)")),
        ({"signal": "C0"}, {"at": {"C0~s": 5.0}}, ("unsupported", "signal_target_absent(C1)")),
    ],
)
def test_wo7e_the_reading_of_a_target(
    target: dict[str, Any], changes: dict[str, Any], expected: tuple[str, str]
) -> None:
    from openflowsheet.verify.v2_signal import signal_checks

    from_port = {"id": "C2", "from": {"instance": "P-1", "port": "out"}}
    signal = _signal("C1", target, {"specification": "S"}, "heat_rate")
    (row,) = signal_checks([signal, from_port], _solved(**changes))
    assert (row.id, row.subject, row.result, row.reason) == ("signal.C1", "C1~s", *expected)


def test_wo7e_only_a_remainder_within_the_row_s_tolerance_is_taken_out() -> None:
    column = "C1~x[T]"
    for r, j, expected in (
        (5e-7, 2.0, 2.5e-7),
        (2e-6, 2.0, 0.0),
        (5e-7, 0.0, 0.0),
        (5e-7, 0.1, 0.0),
    ):
        solved = _solved(residual={"C1#xform": r}, entry=lambda row, col, j=j: j)
        assert solved.remainder("C1#xform", column, 1e-6) == expected
    assert _solved(residual={"C1#xform": 5e-7}).remainder("C1#xform", column, 1e-6) == 0.0


def test_the_public_route_solves_the_loop_bitwise_as_the_compiled_entry(tmp_path: Path) -> None:
    """REL070N-F1: `_pid_loop()` through `LocalApplication` is VERIFIED with the compiled entry's
    x, bit for bit."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "f6"))
    from public_support import solve  # type: ignore[import-not-found]

    from openflowsheet.application.local import LocalApplication

    direct = _run(_pid_loop())
    with LocalApplication.create(tmp_path / "p", project_id="f6-pub-bits") as app:
        public = solve(app, _pid_loop())
        state = public.artifact("solution-state.json")["variables"]
    assert public.verdict == ("CONVERGED", "VERIFIED", "v2_compiled")
    x = zip(direct.problem.variable_ids, direct.result.x, strict=True)
    assert {k: float(v).hex() for k, v in state.items()} == {k: float(v).hex() for k, v in x}


def test_from_port_is_one_name() -> None:
    from openflowsheet.revision_v2 import validate
    from openflowsheet.std import pid
    from openflowsheet.units_v2 import binding

    assert sys.modules[validate.__module__].FROM_PORT == pid.FROM_PORT
    assert binding._FROM_PORT == pid.FROM_PORT
