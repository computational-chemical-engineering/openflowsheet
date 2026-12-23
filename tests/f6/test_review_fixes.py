"""The F6 review's must-fixes (`docs/reviews/F6-review.md`): faults planted in the compiler, so in
the run and in the verifier's fresh compile alike, which ended `VERIFIED` before (LINE07 F6-FIX).

M1: a `{derived}` specification lowered on another stream, and an X-form remainder r/J above
`REMAINDER_BOUND`. M2: a tracking controller's row at another setpoint. M3: a parameter sink read
as half its signal.
"""

from __future__ import annotations

import copy
import re
import sys
from collections.abc import Callable, Mapping
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "w3"))

import test_energy_connections as flat  # noqa: E402
from sheet_method import RUN_POLICY  # noqa: E402
from test_component_separator import separator_revision  # noqa: E402
from test_route_derived import flash_t_revision, sheet_route  # noqa: E402, F401
from test_std_flash import FEED_1  # noqa: E402
from test_template_energy import _q5_a11_b, _within  # noqa: E402
from test_template_energy import _run as _run_template  # noqa: E402
from test_templates import Library  # noqa: E402
from test_w3_heaters import heater_revision  # noqa: E402
from test_w3_signals import _pid_loop, _run, _signal, _two_trains  # noqa: E402

from openflowsheet.application.v2_compiled_run import run_v2_compiled  # noqa: E402
from openflowsheet.std.pid import Pid  # noqa: E402
from openflowsheet.units_v2 import compile as compiler  # noqa: E402
from openflowsheet.units_v2 import signals  # noqa: E402
from openflowsheet.verify.v2_certificate import certify  # noqa: E402

VERIFIED = "VERIFIED"


def _failing(run: Any) -> dict[str, tuple[Any, str]]:
    return {
        c.id: (c.value, c.reason)
        for c in run.certificate.checks
        if c.result not in ("pass", "not_applicable")
    }


def _shown(label: str, run: Any) -> None:
    failing = dict(list(_failing(run).items())[:5])
    print(f"\n{label}: {run.result.outcome} {run.certificate.verification_status} {failing}")


# -- M1 --


def _streams_swapped(monkeypatch: pytest.MonkeyPatch, swap: Mapping[str, tuple[str, str]]) -> None:
    """Each specification of `swap` (id -> (named stream, other)) lowered on the other stream."""
    lowered = compiler._derived

    def other(row: Any, *rest: Any) -> Any:
        if row.id in swap and row.derived[1] == swap[row.id][0]:
            row = replace(row, derived=(row.derived[0], swap[row.id][1]))
        return lowered(row, *rest)

    monkeypatch.setattr(compiler, "_derived", other)


def _second(document: dict[str, Any], suffix: str) -> dict[str, Any]:
    """`document`'s instances, connections and specifications under ids with `suffix` added."""
    parts = ("instances", "connections", "specifications")
    ids = {entry["id"] for part in parts for entry in document[part]}

    def renamed(value: Any, key: str = "") -> Any:
        if isinstance(value, dict):
            return {k: renamed(v, k) for k, v in value.items()}
        if isinstance(value, list):
            return [renamed(v) for v in value]
        if isinstance(value, str) and key in ("id", "instance", "stream", "variable"):
            head, tail = re.match(r"([^@~]*)(.*)", value).groups()  # type: ignore[union-attr]
            return f"{head}{suffix}{tail}" if head in ids else value
        return value

    return {part: renamed(copy.deepcopy(document[part])) for part in parts}


def _two_drums() -> dict[str, Any]:
    """Two drums side by side, T of each vapour outlet specified: 350 K and 345 K."""
    document = flash_t_revision(FEED_1, 350.0)
    for part, entries in _second(flash_t_revision(FEED_1, 345.0), "2").items():
        document[part] = [*document[part], *entries]
    return document


def _swapped_case(
    document: dict[str, Any],
    solve: Callable[[Any], Any],
    swap: Mapping[str, tuple[str, str]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert solve(document).certificate.verification_status == VERIFIED
    _streams_swapped(monkeypatch, swap)
    wrong = solve(document)
    _shown(f"swapped {swap}", wrong)
    assert wrong.result.outcome == "CONVERGED"
    assert wrong.certificate.verification_status == "FAILED"
    found = _failing(wrong)
    assert {i for i in found if i.startswith("specification.")} == {
        f"specification.{sid}" for sid in swap
    }
    for sid in swap:
        assert found[f"specification.{sid}"][1] == f"specification_derived_inconsistent({sid})"


def test_m1_a_temperature_specification_on_another_stream(monkeypatch: pytest.MonkeyPatch) -> None:
    """T(S6) is 515.15 K and T(S8) 443.15 K; swapped, both rows fail by 72 K."""
    swap = {"T_out": ("S6", "S8"), "T_8": ("S8", "S6")}
    _swapped_case(_two_trains(), _run, swap, monkeypatch)


def test_m1_a_vapor_fraction_specification_on_another_stream(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The separator's top is saturated vapour (1), its bottom saturated liquid (0)."""
    swap = {"S_top": ("S11", "S12"), "S_bottom": ("S12", "S11")}
    _swapped_case(separator_revision("T-100"), _run, swap, monkeypatch)


def test_m1_a_routed_drum_outlet_specification_on_another_stream(
    monkeypatch: pytest.MonkeyPatch,
    sheet_route: dict[str, Any],  # noqa: F811
) -> None:
    def solve(document: Any) -> Any:
        return run_v2_compiled(document, None, RUN_POLICY)  # type: ignore[arg-type]

    swap = {"fls_t": ("V", "V2"), "fls_t2": ("V2", "V")}
    _swapped_case(_two_drums(), solve, swap, monkeypatch)


def _trace_loop(k: float) -> dict[str, Any]:
    """`_pid_loop` at 530 K with every feed amount and out_max (14.1 MW) times `k`."""
    document = _pid_loop(out_max=14.1e6 * k, sp=530.0)
    for specification in document["specifications"]:
        if specification["kind"] == "molar_flow":
            specification["value"] *= k
    return document


def _row_scaled(monkeypatch: pytest.MonkeyPatch, sid: str, factor: float) -> None:
    """The X-form row of `sid` times `factor`."""
    lowered = compiler._derived

    def scaled(row: Any, *rest: Any) -> Any:
        found = lowered(row, *rest)
        if row.id != sid:
            return found
        equation = found.row.equation

        def build(x: Any, o: Any, p: Any, a: Any) -> Any:
            return factor * equation.build(x, o, p, a)

        return replace(found, row=replace(found.row, equation=replace(equation, build=build)))

    monkeypatch.setattr(compiler, "_derived", scaled)


@pytest.mark.parametrize(
    ("k", "factor", "verified"), [(1e-4, 1.0, True), (1e-4, 1e-3, False), (1e-7, 1.0, False)]
)
def test_m1_a_remainder_above_its_bound_is_not_taken_out(
    k: float, factor: float, verified: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The review's table: C1~s is 2e-4 K off T(S6) in both refused cases."""
    if factor != 1.0:
        _row_scaled(monkeypatch, "C1", factor)
    run = _run(_trace_loop(k))
    (stream,) = [p for p in run.certified.stream_points if p.connection == "S6"]
    off = run.state()["C1~s"] - stream.temperature
    _shown(f"k {k!r}, row x {factor!r}, C1~s - T(S6) {off!r} K", run)
    assert (run.certificate.verification_status == VERIFIED) is verified
    assert set(_failing(run)) == (set() if verified else {"signal.C1"})


# -- M2 --


def _setpoint_moved(monkeypatch: pytest.MonkeyPatch, by: float) -> None:
    """Every `std.pid` row as sp + `by` - pv."""
    contribute = Pid.contribute

    def moved(self: Any, decl: Any, wiring: Any, material: Any, mode: Any) -> Any:
        found = contribute(self, decl, wiring, material, mode)
        (pv,), sp, row = wiring.variables["pv"], decl.parameters[0], found.rows[0]

        def build(x: Any, o: Any, p: Any, a: Any) -> Any:
            return p[sp] + by - x[pv]

        return replace(found, rows=(replace(row, equation=replace(row.equation, build=build)),))

    monkeypatch.setattr(Pid, "contribute", moved)


def _loop_check(run: Any, instance: str) -> tuple[str, Any, Any, str]:
    checks = {c.id: c for c in run.certificate.checks}
    check = checks[f"phase_admissibility.{instance}.controller_regime"]
    return check.result, check.value, check.tolerance, check.reason


def test_m2_a_tracking_loop_at_another_setpoint(monkeypatch: pytest.MonkeyPatch) -> None:
    """S6 ends at 520.15 K for a setpoint of 515.15 K."""
    assert _run(_pid_loop()).certificate.verification_status == VERIFIED
    _setpoint_moved(monkeypatch, 5.0)
    run = _run(_pid_loop())
    result, value, tolerance, reason = _loop_check(run, "P-1")
    _shown(f"sp + 5 K, {value!r} K (tau {tolerance!r})", run)
    assert (run.result.outcome, run.certificate.verification_status) == ("CONVERGED", "FAILED")
    assert (result, reason) == ("fail", "controller_regime_open(tracking)")
    assert abs(value - 5.0) <= 1e-9
    assert set(_failing(run)) == {"phase_admissibility.P-1.controller_regime"}


def test_m2_a_tracking_loop_in_a_template_on_a_heat_connection(
    monkeypatch: pytest.MonkeyPatch,
    sheet_route: dict[str, Any],  # noqa: F811
) -> None:
    """`U/tic` holds T(U/O1) at 320 K by the flow of the heat connection `U/Q1`."""
    document = flat._document((340.0, 300.0), [flat._q1(0.0)])
    loop = _q5_a11_b()
    (tic,) = [i for i in loop["instances"] if i["id"] == "tic"]
    tic["parameters"]["action"] = "direct"
    tic["parameters"]["out_max"]["value"] = 1.0e4
    signals = [c for c in loop["connections"] if c["kind"] == "signal"]
    signals[1]["to"] = {"specification": "Q_1"}
    document["instances"].append(tic)
    document["connections"] += signals

    def solve() -> Any:
        library = Library()
        return _run_template(_within(document, library, "U"), library)

    assert solve().certificate.verification_status == VERIFIED
    _setpoint_moved(monkeypatch, 5.0)
    run = solve()
    result, value, _, reason = _loop_check(run, "U/tic")
    _shown(f"U/, sp + 5 K, {value!r} K", run)
    assert (run.result.outcome, run.certificate.verification_status) == ("CONVERGED", "FAILED")
    assert (result, reason) == ("fail", "controller_regime_open(tracking)")
    assert abs(value - 5.0) <= 1e-9


# -- M3 --


def _pressure_sink() -> dict[str, Any]:
    """E-101 with P(S6) probed into its own `pressure_drop`, so P_6 = P_5 - P_6."""
    document = heater_revision("E-101")
    sink = {"instance": "E-101", "parameter": "pressure_drop"}
    document["connections"].append(_signal("C3", {"variable": "S6~P"}, sink, "pressure"))
    return document


def _sinks_halved(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every sunk parameter read as half its signal."""
    read = signals._SunkParameters.__getitem__

    def halved(self: Any, key: str) -> Any:
        return (0.5 if key in self._sinks else 1.0) * read(self, key)

    monkeypatch.setattr(signals._SunkParameters, "__getitem__", halved)


def _sink_case(solve: Callable[[], Any], prefix: str, monkeypatch: pytest.MonkeyPatch) -> None:
    right = solve()
    assert right.certificate.verification_status == VERIFIED
    rows = {c.id: c for c in right.certificate.checks if c.id.startswith("sink.")}
    assert {k: (c.result, c.value) for k, c in rows.items()} == {f"sink.{prefix}C3": ("pass", 0.0)}
    _sinks_halved(monkeypatch)
    wrong = solve()
    _shown(f"{prefix}C3 halved, C3~s {wrong.state()[f'{prefix}C3~s']!r} Pa", wrong)
    assert wrong.result.outcome == "CONVERGED"
    assert wrong.certificate.verification_status == "FAILED"
    assert set(_failing(wrong)) == {f"sink.{prefix}C3"}


def test_m3_a_parameter_sink_read_as_half_its_signal(monkeypatch: pytest.MonkeyPatch) -> None:
    """The applied drop is 878150 Pa for a signal of 1756300 Pa."""
    _sink_case(lambda: _run(_pressure_sink()), "", monkeypatch)


def test_m3_a_parameter_sink_in_a_template(
    monkeypatch: pytest.MonkeyPatch,
    sheet_route: dict[str, Any],  # noqa: F811
) -> None:
    """Q5.A11 (b)'s heater alone, P(O1) probed into its `pressure_drop`, in a template."""
    document = _q5_a11_b()
    document["instances"] = [i for i in document["instances"] if i["id"] != "tic"]
    document["connections"] = [c for c in document["connections"] if c["kind"] != "signal"]
    sink = {"instance": "E-101", "parameter": "pressure_drop"}
    document["connections"].append(_signal("C3", {"variable": "O1~P"}, sink, "pressure"))

    def solve() -> Any:
        library = Library()
        return _run_template(_within(document, library, "U"), library)

    _sink_case(solve, "U/", monkeypatch)


def test_m3_a_run_without_a_parameter_sink_compiles_no_second_time() -> None:
    run = _run(_pid_loop())
    assert not [c.id for c in run.certificate.checks if c.id.startswith("sink.")]
    without = replace(run.evidence, pinned_compile=None)
    assert certify(without).certificate.as_document() == run.certificate.as_document()
    sunk = _run(_pressure_sink())
    (row,) = [
        c
        for c in certify(replace(sunk.evidence, pinned_compile=None)).certificate.checks
        if c.id == "sink.C3"
    ]
    assert (row.result, row.reason) == ("unsupported", "sink_unread(C3)")
