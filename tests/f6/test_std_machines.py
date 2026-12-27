"""F6-W5b3: F6S.A7 (PMP-1), F6S.A9 (CMP-1, TRB-1) and F6S.A11 on `std.pump`, `std.compressor`
and `std.turbine` with the sheet method (sheet §4.8), plus the verifier's one-sided checks.

The production machines declare `mole[<component>]` at every C, named by D1's carried index
(F5-WO2a; finding F6-W5b1-F3); the `Sheet*` classes are the production classes. The inlet `I` is a
pinned boundary connection at (n, ĥ(T_I, P_I), P_I), the outlet `O` a `std.sink`'s. Every case is
hand-assembled (`sheet_method`): the route refuses C > 1 for a unit with one `mole` row (DECISION
F6-W5b1c-5). The start is the route's (`v2_compiled_run._start`): the outlet at the inlet's (n, ĥ)
and p_spec, x[isen_s] from the machine's `initialize`.

- (R) every machine row at the closed form within 1e-12 of its largest term;
- (S) `VERIFIED`, ĥ_O within τ_E/ṁ, W within τ_E, T_O and T_s within τ_E/(ṁ ĉ_p) (ĉ_p = 1000);
- PMP-1 for both work models, W equal within 1e-12 relative;
- TRB-1's mutation: η on the compressor's side gives W ≈ -11 132.7 W.

Expectations: `docs/derivations/scripts/f6_std_seed_reference.json` (50 digits, `Decimal`). Run
with `-s` for the measured numbers.
"""

from __future__ import annotations

import json
import struct
from collections.abc import Callable
from decimal import Decimal
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest
from sheet_method import (
    COMPONENTS,
    SUBSTREAM,
    M,
    Sheet,
    certified,
    closed_state,
    evidence,
    fresh,
    ids,
    pin,
    pins,
    solve_from,
    start,
    tau_e,
)

from openflowsheet.material.model import MaterialModel, OutputRequest, PhasePolicy, StateInputs
from openflowsheet.std import owned_id
from openflowsheet.std.machines import Compressor, Machine, Pump, Turbine
from openflowsheet.std.sink import Sink

ROOT: Final = Path(__file__).resolve().parents[2]
REF: Final[dict[str, Any]] = json.loads(
    (ROOT / "docs/derivations/scripts/f6_std_seed_reference.json").read_text(encoding="utf-8")
)
#: ĉ_p of every sheet case (Σ n c_p / ṁ, c_p = 100 J/(mol K), M = 0.1 kg/mol), J/(kg K).
CP_MASS: Final = 1000.0
UNIT: Final = "machine"
WORK: Final = owned_id(UNIT, "W", "work")
ISEN_S: Final = owned_id(UNIT, "x", "isen_s")


def _ref(*path: str) -> Decimal:
    node: Any = REF
    for key in path:
        node = node[key]
    return Decimal(node)


def _bits(value: float) -> bytes:
    return struct.pack("<d", 0.0 if value == 0.0 else value)


class SheetPump(Pump):
    """`std.pump` at C = 3: `mole[<component>]` (since F5-WO2a the production rows, named by the
    binding's carried index)."""


class SheetCompressor(Compressor):
    """`std.compressor` at C = 3: `mole[<component>]` (since F5-WO2a the production rows, named by
    the binding's carried index)."""


class SheetTurbine(Turbine):
    """`std.turbine` at C = 3: `mole[<component>]` (since F5-WO2a the production rows, named by the
    binding's carried index)."""


class WrongSide(SheetTurbine):
    """The mutation: the turbine with η on the compressor's side, η W - (Ḣ^isen - ṁ_I ĥ_I)."""

    expander = False


#: A case: (n, T_I, P_I, P_O, η).
Case = tuple[tuple[float, ...], float, float, float, float]
PMP_1: Final[Case] = ((1.2, 0.9, 0.3), 300.0, 1.0e5, 1.8e5, 0.75)
CMP_1: Final[Case] = ((1.0, 1.0, 1.0), 380.0, 6.0e4, 1.5e5, 0.8)
TRB_1: Final[Case] = ((1.0, 1.0, 1.0), 430.0, 1.5e5, 6.0e4, 0.85)
ZERO: Final = (0.0, 0.0, 0.0)


def _h_in(case: Case) -> float:
    n, t, p, _, _ = case
    return float(closed_state(n, t, p).h)


def machine_sheet(
    make: Callable[[float, float], Machine], case: Case, n: tuple[float, ...]
) -> Sheet:
    """`make(p_spec, η)` between the pinned inlet `I` at `case`'s (T_I, P_I) and a sink; the
    inlet amounts `n` (`case`'s, or `ZERO` for a dormant inlet)."""
    _, _, p_in, p_out, eta = case
    sheet = Sheet()
    sheet.add(
        make(p_out, eta), UNIT, {"inlet": ["I"], "outlet": ["O"]}, {"p_spec": p_out, "eta": eta}
    )
    sheet.add(Sink(), "sink", {"inlet": ["O"]})
    inlet = ids(sheet.connections["I"])
    sheet.specifications.extend(pins(sheet.connections["I"], n))
    sheet.specifications.append(pin(inlet["h"], "specific_enthalpy", _h_in(case)))
    sheet.specifications.append(pin(inlet["P"], "pressure", p_in))
    return sheet


def run_machine(
    make: Callable[[float, float], Machine], case: Case, n: tuple[float, ...] | None = None
) -> tuple[Sheet, Any, Any]:
    """The sheet solved from the route's start (module docstring)."""
    amounts = case[0] if n is None else n
    sheet = machine_sheet(make, case, amounts)
    problem = sheet.problem()
    _, _, p_in, p_out, _ = case
    i, o = (ids(problem.topology.layouts[c]) for c in ("I", "O"))
    h = _h_in(case)
    values = {
        **dict(zip(i["n"], amounts, strict=True)), i["h"]: h, i["P"]: p_in,
        **dict(zip(o["n"], amounts, strict=True)), o["h"]: h, o["P"]: p_out,
    }  # fmt: skip
    (unit, _), _ = sheet.units
    decl = problem.compiled.declarations[0]
    values.update(unit.model.initialize(decl, {"inlet": [(*amounts, h, p_in)]}, problem.model))
    return sheet, problem, solve_from(problem, start(problem, values))


def _isen_t(sheet: Sheet, problem: Any, result: Any) -> float:
    """T of the solved `isen` point (PS at (n_I, x[isen_s], P_O)) on a fresh sheet model."""
    spec, inputs = evidence(sheet, problem, result).points[f"{UNIT}#isen"]
    values = tuple(problem.at(v, result.x) for v in inputs)
    model: MaterialModel = fresh()[0]
    count = len(COMPONENTS)
    model.state_point(
        "ts",
        StateInputs((tuple(f"ts.n{k}" for k in range(count)),), ("ts.a", "ts.b")),
        spec,
        SUBSTREAM,
        PhasePolicy("method", "equilibrium"),
        OutputRequest(mixture=("T",)),
    )
    model.open("ts", values)
    return float(model.evaluate("ts", values).values[0])


def _solved(make: Callable[[float, float], Machine], case: Case) -> dict[str, Any]:
    sheet, problem, result = run_machine(make, case)
    assert result.outcome == "CONVERGED", result.message
    found = certified(sheet, problem, result)
    (point,) = (p for p in found.stream_points if p.connection == "O")
    at = {v: problem.at(v, result.x) for v in problem.variable_ids}
    return {
        "status": found.certificate.verification_status,
        "failing": sorted(c.id for c in found.certificate.checks if c.result == "fail"),
        "h": at[ids(problem.topology.layouts["O"])["h"]],
        "W": at[WORK],
        "T": point.temperature,
        "signature": point.signature,
        "T_s": _isen_t(sheet, problem, result) if ISEN_S in at else None,
        "certified": found,
    }


def _bounds(case: Case) -> tuple[Decimal, Decimal, Decimal]:
    """(S): the bounds on ĥ (τ_E/ṁ), W (τ_E) and T (τ_E/(ṁ ĉ_p))."""
    n = case[0]
    tau = Decimal(tau_e(n, n))
    mass = Decimal(M * sum(n))
    return tau / mass, tau, tau / (mass * Decimal(CP_MASS))


def _report(name: str, found: dict[str, Any], expect: dict[str, Decimal]) -> dict[str, Decimal]:
    d = {k: abs(Decimal(found[k]) - v) for k, v in expect.items()}
    print(
        f"\n{name}: {found['status']}; ĥ_O {found['h']!r}; W {found['W']!r}; T_O "
        f"{found['T']!r} {found['signature']}; T_s {found['T_s']!r}; |d| "
        + ", ".join(f"{k} {v:.2e}" for k, v in d.items())
    )
    return d


# -- (R): the rows at the closed form ------------------------------------------------------------


def _closed_values(
    problem: Any, case: Case, h_out: Decimal, w: Decimal, s_in: Decimal | None
) -> dict[str, float]:
    n, _, p_in, p_out, _ = case
    i, o = (ids(problem.topology.layouts[c]) for c in ("I", "O"))
    values = {
        **dict(zip(i["n"], n, strict=True)), i["h"]: _h_in(case), i["P"]: p_in,
        **dict(zip(o["n"], n, strict=True)), o["h"]: float(h_out), o["P"]: p_out,
        WORK: float(w),
    }  # fmt: skip
    if s_in is not None:
        values[ISEN_S] = float(s_in)
    return values


def _rows_at(
    make: Callable[[float, float], Machine], case: Case, values: Callable[[Any], dict[str, float]]
) -> dict[str, float]:
    """|r| / (the row's largest |term|) of every machine row at `values(problem)`."""
    problem = machine_sheet(make, case, case[0]).problem()
    at = values(problem)
    x = np.array([at.get(v, 0.0) for v in problem.variable_ids])
    for pid in problem.compiled.points:
        if pid.startswith(f"{UNIT}#"):
            problem.model.open(pid, problem.point_inputs(pid, x))
    n, _, p_in, p_out, eta = case
    mass = M * sum(n)
    h_in, h_out, w = _h_in(case), at[ids(problem.topology.layouts["O"])["h"]], at[WORK]
    flows = (abs(w), mass * abs(h_in), mass * abs(h_out))
    terms = {
        "mole": max(n),
        "mch_p": p_out,
        "mch_energy": max(flows),
        "mch_work": max(flows),
        "tie_isen_s": abs(at.get(ISEN_S, 1.0)),
    }
    return {
        row: abs(r) / terms[row.split(".")[1].split("[")[0]]
        for row, r in zip(problem.row_ids, problem.residual(x), strict=True)
        if row.startswith(f"{UNIT}.")
    }


def _check_rows(name: str, found: dict[str, float], count: int) -> None:
    print(f"\n{name} rows |r|/max|term|: " + ", ".join(f"{k} {v:.1e}" for k, v in found.items()))
    assert len(found) == count
    assert max(found.values()) <= 1e-12


def _pmp1_h_out() -> Decimal:
    n = PMP_1[0]
    return Decimal(_h_in(PMP_1)) + _ref("cases", "PMP-1", "W") / (Decimal(M) * Decimal(sum(n)))


@pytest.mark.parametrize("work_model", ["isentropic", "incompressible"])
def test_f6s_a7_pmp1_rows_at_the_closed_form(work_model: str) -> None:
    """(R) PMP-1: ĥ_O = ĥ_I + W/ṁ, W = 25.6 W; x[isen_s] = Ṡ_I from the sheet's closed form."""
    s_in = (
        Decimal(closed_state(PMP_1[0], PMP_1[1], PMP_1[2]).s) * Decimal(M) * Decimal(sum(PMP_1[0]))
    )
    found = _rows_at(
        lambda p, e: SheetPump(p, e, work_model),
        PMP_1,
        lambda problem: _closed_values(
            problem,
            PMP_1,
            _pmp1_h_out(),
            _ref("cases", "PMP-1", "W"),
            s_in if work_model == "isentropic" else None,
        ),  # fmt: skip
    )
    _check_rows(f"PMP-1 {work_model}", found, 3 + 3 + (work_model == "isentropic"))


@pytest.mark.parametrize(
    ("name", "make", "case"), [("CMP-1", SheetCompressor, CMP_1), ("TRB-1", SheetTurbine, TRB_1)]
)
def test_f6s_a9_rows_at_the_closed_form(name: str, make: Any, case: Case) -> None:
    """(R) CMP-1, TRB-1 at the reference's ĥ_O, W and Ṡ_I."""
    found = _rows_at(
        make,
        case,
        lambda problem: _closed_values(
            problem,
            case,
            _ref("cases", name, "h_out"),
            _ref("cases", name, "W"),
            _ref("cases", name, "S_in"),
        ),  # fmt: skip
    )
    _check_rows(name, found, 3 + 4)


# -- (S): solved ---------------------------------------------------------------------------------


@pytest.fixture(scope="module")
def pmp1() -> dict[str, dict[str, Any]]:
    return {
        m: _solved(lambda p, e, m=m: SheetPump(p, e, m), PMP_1)
        for m in ("isentropic", "incompressible")
    }


@pytest.mark.parametrize("work_model", ["isentropic", "incompressible"])
def test_f6s_a7_pmp1_solves(pmp1: dict[str, dict[str, Any]], work_model: str) -> None:
    """(S) PMP-1: VERIFIED; W = 25.6 W, T_O = 300.026 666 666 666 67 K, ĥ_O; isentropic T_s."""
    found = pmp1[work_model]
    h_bound, w_bound, t_bound = _bounds(PMP_1)
    expect = {
        "h": _pmp1_h_out(),
        "W": _ref("cases", "PMP-1", "W"),
        "T": _ref("cases", "PMP-1", "T_out"),
    }
    if work_model == "isentropic":
        expect["T_s"] = Decimal(PMP_1[1])  # the liquid's ŝ is P-independent: T_s = T_I
    d = _report(f"PMP-1 {work_model}", found, expect)
    assert found["status"] == "VERIFIED", found["failing"]
    assert found["signature"] == ("LIQUID",)
    assert d["h"] <= h_bound and d["W"] <= w_bound and d["T"] <= t_bound
    assert d.get("T_s", Decimal(0)) <= t_bound


def test_f6s_a7_pmp1_work_models_agree(pmp1: dict[str, dict[str, Any]]) -> None:
    """Both work models' W (and ĥ_O) equal within 1e-12 relative (registered: on SYN-001 the
    liquid's ŝ is P-independent, so V̇ΔP is the isentropic rise)."""
    a, b = pmp1["isentropic"], pmp1["incompressible"]
    rel_w = abs(a["W"] - b["W"]) / abs(b["W"])
    rel_h = abs(a["h"] - b["h"]) / abs(b["h"])
    print(
        f"\nPMP-1 isentropic vs incompressible: W {a['W']!r} / {b['W']!r} (rel {rel_w:.2e}); "
        f"ĥ_O rel {rel_h:.2e}"
    )
    assert rel_w <= 1e-12 and rel_h <= 1e-12


@pytest.mark.parametrize(
    ("name", "make", "case"), [("CMP-1", SheetCompressor, CMP_1), ("TRB-1", SheetTurbine, TRB_1)]
)
def test_f6s_a9_solves(name: str, make: Any, case: Case) -> None:
    """(S) CMP-1 and TRB-1: VERIFIED; ĥ_O, W, T_O, T_s against the reference; vapour."""
    found = _solved(make, case)
    h_bound, w_bound, t_bound = _bounds(case)
    keys = {"h": "h_out", "W": "W", "T": "T_out", "T_s": "T_s"}
    d = _report(name, found, {k: _ref("cases", name, v) for k, v in keys.items()})
    assert found["status"] == "VERIFIED", found["failing"]
    assert found["signature"] == ("VAPOR",)
    assert d["h"] <= h_bound and d["W"] <= w_bound
    assert d["T"] <= t_bound and d["T_s"] <= t_bound


def test_f6s_a9_trb1_wrong_side_mutation() -> None:
    """η on the compressor's side at TRB-1: W = (Ḣ^isen - ṁ ĥ_I)/η ≈ -11 132.7 W, off the
    reference by ~3 089 W, far outside τ_E: the test of the production turbine would fail."""
    found = _solved(WrongSide, TRB_1)
    _, w_bound, _ = _bounds(TRB_1)
    miss = abs(Decimal(found["W"]) - _ref("cases", "TRB-1", "W"))
    print(f"\nTRB-1 wrong side: W {found['W']!r} (|d| {miss:.1f} W, bound {w_bound:.2e})")
    assert abs(found["W"] - (-11132.7)) <= 0.1
    assert miss > w_bound


# -- F6S.A11: a dormant inlet --------------------------------------------------------------------

DORMANT: Final = [
    ("pump isentropic", lambda p, e: SheetPump(p, e, "isentropic"), PMP_1),
    ("pump incompressible", lambda p, e: SheetPump(p, e, "incompressible"), PMP_1),
    ("compressor", SheetCompressor, CMP_1),
    ("turbine", SheetTurbine, TRB_1),
]


def _counting(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Every evaluation of a machine point (solver's and verifier's) past the dormant path of
    `MaterialModel.evaluate` (sheet C4: a dormant point is not evaluated)."""
    calls: list[str] = []
    for name in ("_evaluate", "_evaluate_open"):
        original = getattr(MaterialModel, name)

        def counted(self: Any, point: Any, *args: Any, _original: Any = original) -> Any:
            if point.point_id.removeprefix("verify:").startswith(f"{UNIT}#"):
                calls.append(point.point_id)
            return _original(self, point, *args)

        monkeypatch.setattr(MaterialModel, name, counted)
    return calls


@pytest.mark.parametrize(("name", "make", "case"), DORMANT, ids=[d[0] for d in DORMANT])
def test_f6s_a11_dormant_inlet(
    monkeypatch: pytest.MonkeyPatch, name: str, make: Any, case: Case
) -> None:
    """(B) W bitwise +0.0, ĥ_O bitwise ĥ_I, no machine point evaluated (solve and certificate);
    the grade VERIFIED on the label row (ruling LINE07-F6-cert, CERT-1)."""
    calls = _counting(monkeypatch)
    sheet, problem, result = run_machine(make, case, ZERO)
    assert result.outcome == "CONVERGED", result.message
    found = certified(sheet, problem, result)
    h = problem.at(ids(problem.topology.layouts["O"])["h"], result.x)
    w = problem.at(WORK, result.x)
    status = found.certificate.verification_status
    print(
        f"\n{name} dormant: W {w!r}, ĥ_O {h!r} (ĥ_I {_h_in(case)!r}); labelled "
        f"{sorted(problem.labelled)}; evaluations {len(calls)}; {status}"
    )
    assert _bits(w) == _bits(0.0)
    assert _bits(h) == _bits(_h_in(case))
    assert calls == []
    assert status == "VERIFIED", [c.id for c in found.certificate.checks if c.result != "pass"]


def test_f6s_a11_the_counter_counts_a_flowing_inlet(monkeypatch: pytest.MonkeyPatch) -> None:
    """Control: at TRB-1 flowing the same counter sees the machine's points evaluated."""
    calls = _counting(monkeypatch)
    sheet, problem, result = run_machine(SheetTurbine, TRB_1)
    certified(sheet, problem, result)
    print(f"\nTRB-1 flowing: evaluations {len(calls)}, points {sorted(set(calls))}")
    # ADR 0081 D4: check (5) judges the claim; no `verify:` point is opened (WO-VS1-2)
    assert {"machine#in", "machine#isen"} <= set(calls)
    assert not any(c.startswith("verify:") for c in calls)


# -- the verifier's one-sided checks (check (7), sheet §4.8) ------------------------------------

ONE_SIDED: Final = [
    # a pump fed the compressor's vapour inlet
    ("pump vapour inlet", lambda p, e: SheetPump(p, e, "isentropic"), CMP_1,
     "phase_admissibility.machine.inlet", "inadmissible_phase(inlet, VAPOR)"),
    # a compressor fed the pump's liquid inlet
    ("compressor liquid inlet", SheetCompressor, PMP_1,
     "phase_admissibility.machine.inlet", "inadmissible_phase(inlet, LIQUID)"),
    # a pump from 1.8e5 to 1e5 Pa (P_spec < P_I)
    ("pump P_spec < P_I", lambda p, e: SheetPump(p, e, "incompressible"),
     ((1.2, 0.9, 0.3), 300.0, 1.8e5, 1.0e5, 0.75), "bounds_and_domain.machine.p_out", ""),
]  # fmt: skip


@pytest.mark.parametrize(
    ("name", "make", "case", "check_id", "reason"), ONE_SIDED, ids=[c[0] for c in ONE_SIDED]
)
def test_one_sided_checks_fail(
    name: str, make: Any, case: Case, check_id: str, reason: str
) -> None:
    """The solved case's certificate FAILED on the named check (and its reason)."""
    found = _solved(make, case)
    (check,) = [c for c in found["certified"].certificate.checks if c.id == check_id]
    print(
        f"\n{name}: {found['status']}; {check_id} {check.result} {check.value} {check.reason!r}; "
        f"failing {found['failing']}; W {found['W']!r} {found['signature']}"
    )
    assert check.result == "fail"
    assert check.reason == reason
    assert found["status"] == "FAILED"


@pytest.mark.parametrize(("name", "make", "case"), DORMANT[1:], ids=[d[0] for d in DORMANT[1:]])
def test_one_sided_checks_pass(name: str, make: Any, case: Case) -> None:
    """At the registered cases every check (7) of the machine passes."""
    found = _solved(make, case)
    seven = {
        c.id: c.result
        for c in found["certified"].certificate.checks
        if c.id.startswith(("bounds_and_domain.machine.", "phase_admissibility.machine.inlet"))
    }
    print(f"\n{name} check (7): {seven}")
    assert len(seven) == 4 and set(seven.values()) == {"pass"}
