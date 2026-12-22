"""LINE07 F6-WO7s (ADR 0065 D10, signal part): probes, parameter and specification sinks and the
`{signal: c}` specification target on the compiled route (`units_v2.signals`).

The cases are W3-WO3b's heaters in T mode (`test_w3_heaters.heater_revision`: E-101, streams
5 -> 6, 515.15 K; V-100, streams 7 -> 8, 443.15 K) run through `run_v2_compiled` under
F6-compiled-v1, with signal connections added. Run with `-s` for the numbers.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Final

import pytest
from test_component_separator import _run, _spec, separator_revision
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
    the compiled route (DECISION F6-WO7-1's scope); the energy constructs stay (F6-WO7c)."""
    files = [*SRC.glob("units_v2/**/*.py"), *SRC.glob("application/v2_*.py")]
    files += SRC.glob("verify/v2_*.py")
    construct = re.compile(r'(?:_unavailable\(\s*|"construct":\s*)f?"(\w+):')
    found = {m.group(1) for f in files for m in construct.finditer(f.read_text(encoding="utf-8"))}
    assert "energy" in found
    assert not found & {"signal", "probe", "parameter", "specification_sink"}


def test_the_signal_variable_is_the_vid_rendering() -> None:
    """`units_v2.signals.signal_variable_id` spells `material.vid`'s rendering (uid alphabet)."""
    for connection in ("C1", "a.b:c-d_e", "9"):
        assert signal_variable_id(connection) == VariableId((connection,), "s").render()


# -- F6-WO7b: `std.pid` on the compiled route (registration, refusals, compile) ----------------

#: (L, M, t, Theta, N, I, J) dimension vectors of the pid's parameters.
_TEMPERATURE: Final = [0, 0, 0, 1, 0, 0, 0]
_HEAT_RATE: Final = [2, 1, -3, 0, 0, 0, 0]


def _pid_loop(out_min: float = 0.0, out_max: float = 1.0e9, law: str = "pi") -> dict[str, Any]:
    """E-101 with `T_out` replaced by a duty specification `Q_E101` sunk from `P-1`'s `out`, and
    `P-1`'s `pv` a probe of S6's derived T (setpoint E-101's registered T_6, reverse acting)."""
    document = heater_revision("E-101")
    document["specifications"] = [s for s in document["specifications"] if s["id"] != "T_out"]
    duty = {"variable": "E-101~Q[duty]"}
    document["specifications"].append(_spec("Q_E101", duty, "heat_rate", "W", 0.0))
    meaning = "F6-WO7b compile case"
    parameters = {
        "sp": _quantity("temperature", "K", T_6, _TEMPERATURE, meaning),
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
