"""W3-Q7 probe (`docs/derivations/W3-cycle-start.md` §6; W3-WO6 step 1): the VCM case from its
registered start.

    PYTHONPATH=src:.:scripts python scripts/w3/q7_probe.py [<out.json>]

Reads `benchmarks/w3/revision.json` (`scripts/w3/vcm_case.py`) and runs it under F6-compiled-v1
on the committed legacy records, twice: a precheck (`v2_compiled_run._start` only, then each
equilibrium point opened at its x0 inputs, on that run's own model) and the run itself
(`run_v2_compiled`, untouched but for timers around `_compile`, `solve` and `certify`). Gates P1
to P4 as §6's table, the decision rule as §6 states it; also Q-S2-2 (the βP points and their
C_active), the iterations, attempts and walls, and the run's `reaction_heat_datum` notices.
Writes every number to `<out.json>` (default `~/.cache/line07/w3-q7-probe.json`) and prints the
details, then one line `SUMMARY q7_probe P1 .. P2 .. P3 .. P4 .. | <decision>`.
"""

from __future__ import annotations

import json
import math
import sys
import time
import traceback
from pathlib import Path
from typing import Any, Final

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import coverage_matrix as cm  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.application import v2_compiled_run as route  # noqa: E402
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1  # noqa: E402

W3: Final = ROOT / "benchmarks" / "w3"
REFERENCE: Final = json.loads((W3 / "reference.json").read_text(encoding="utf-8"))
STREAMS: Final = {int(s["stream"]): s for s in REFERENCE["streams"]}
IDS: Final = ("C2H4", "Cl2", "EDC", "VC", "HCl")
#: §6's P1 bounds, P2's wall, P3's (VCM.A2) amount and value, P4's prediction.
FRACTION_ABS: Final = 1e-12
TOTAL_REL: Final = 1e-12
WALL_S: Final = 300.0
A2_ABS: Final = 2.016e-7
N_RECYCLE: Final = 134.39773925925926
P4_ITERATIONS: Final = 6


class _StopError(Exception):
    """Raised after `_start` (the precheck reads x0 without a solve)."""


def _amounts(values: dict[str, float], stream: int) -> list[float]:
    return [values[f"S{stream}@mixed~n[{c}]"] for c in IDS]


def _signature(model: Any, pid: str) -> list[str] | None:
    found = model.signature(pid)
    return None if found is None else list(found)


def precheck(document: dict[str, Any]) -> dict[str, Any]:
    """P1: x0's stream cells against the reference, and each discovered point opened at x0."""
    original, seen = route._start, []

    def stopped(problem: Any) -> Any:
        seen.append((problem, original(problem)))
        raise _StopError

    route._start = stopped
    try:
        route.run_v2_compiled(document, cm._store(), F6_COMPILED_V1)
    except _StopError:
        pass
    finally:
        route._start = original
    ((problem, x0),) = seen
    values = dict(zip(problem.variable_ids, (float(v) for v in x0), strict=True))
    openings = {}
    for pid, bound in sorted(problem.compiled.points.items()):
        inputs = tuple(values[v] for v in (*bound.amounts, *bound.spec_inputs))
        try:
            if bound.discovered:
                problem.model.open(pid, inputs)
            openings[pid] = _signature(problem.model, pid)
        except Exception as error:  # noqa: BLE001 - a refusal at x0 is the precheck's finding
            openings[pid] = f"{type(error).__name__}: {error}"
    return {"x0": values, "openings": openings}


def p1(pre: dict[str, Any], converged: dict[str, Any]) -> tuple[bool, dict[str, Any]]:
    x0 = pre["x0"]
    zeros = {(s, c) for s in STREAMS for c, v in zip(IDS, _amounts(x0, s), strict=True) if v == 0.0}
    ref_zeros = {(s, c) for s, row in STREAMS.items() for c in IDS if row["n_mol_s"][c] == "0"}
    fraction_worst, ratios = 0.0, {}
    for s, row in sorted(STREAMS.items()):
        n = _amounts(x0, s)
        ref = [float(row["n_mol_s"][c]) for c in IDS]
        total, ref_total = math.fsum(n), math.fsum(ref)
        ratios[s] = total / ref_total
        if total > 0.0:
            worst = max(abs(a / total - r / ref_total) for a, r in zip(n, ref, strict=True))
            fraction_worst = max(fraction_worst, worst)
    total_worst = max(abs(ratios[s] / (1.5 if s == 16 else 1.2) - 1.0) for s in range(4, 17))
    signatures = {pid: (opened, converged.get(pid)) for pid, opened in pre["openings"].items()}
    differ = sorted(pid for pid, (a, b) in signatures.items() if a != b)
    passed = (
        zeros == ref_zeros
        and fraction_worst <= FRACTION_ABS
        and total_worst <= TOTAL_REL
        and not differ
    )
    return passed, {
        "zero_cells": len(zeros),
        "reference_zero_cells": len(ref_zeros),
        "zero_sets_equal": zeros == ref_zeros,
        "zeros_only_x0": sorted(zeros - ref_zeros),
        "zeros_only_reference": sorted(ref_zeros - zeros),
        "fraction_worst_abs": fraction_worst,
        "total_ratio_by_stream": ratios,
        "total_worst_rel_4_to_16": total_worst,
        "signatures_x0_vs_converged": signatures,
        "signatures_differ": differ,
    }


def _checks(certificate: dict[str, Any], needle: str) -> list[dict[str, Any]]:
    return [
        {k: c.get(k) for k in ("id", "result", "value", "tolerance")}
        for c in certificate["checks"]
        if needle in c["id"]
    ]


def _timed(module: Any, name: str, walls: dict[str, float], kept: dict[str, Any]) -> Any:
    original = getattr(module, name)

    def timed(*args: Any, **kw: Any) -> Any:
        started = time.perf_counter()
        try:
            kept[name] = (args, original(*args, **kw))
            return kept[name][1]
        finally:
            walls[name] = walls.get(name, 0.0) + time.perf_counter() - started

    setattr(module, name, timed)
    return lambda: setattr(module, name, original)


def _crash(error: BaseException) -> dict[str, Any]:
    """An untyped failure: its type and text, the innermost frames, and the point and inputs
    of the certificate's `capture` (or the material model's `evaluate`) where it was raised."""
    frames = traceback.extract_tb(error.__traceback__)
    where: dict[str, Any] = {}
    tb = error.__traceback__
    while tb is not None:
        local = tb.tb_frame.f_locals
        if tb.tb_frame.f_code.co_name in ("capture", "evaluate") and "point" in local:
            values = local.get("values", local.get("inputs", ()))
            where = {
                "function": tb.tb_frame.f_code.co_name,
                "point": str(local["point"]),
                "inputs": [float(v) for v in values],
            }
        tb = tb.tb_next
    return {
        "type": type(error).__name__,
        "message": str(error),
        "where": where,
        "frames": [f"{f.filename.split('/src/')[-1]}:{f.lineno} {f.name}" for f in frames[-8:]],
    }


def run(document: dict[str, Any]) -> dict[str, Any]:
    """The run under timers; on an untyped failure, what the stages that ended returned."""
    walls: dict[str, float] = {}
    kept: dict[str, Any] = {}
    restore = [_timed(route, n, walls, kept) for n in ("_compile", "solve", "certify")]
    started = time.perf_counter()
    found, crash = None, None
    try:
        found = route.run_v2_compiled(document, cm._store(), F6_COMPILED_V1)
    except route.V2RunRefusedError:
        raise
    except Exception as error:  # noqa: BLE001 - an untyped failure is the probe's finding
        crash = _crash(error)
    finally:
        walls["run_v2_compiled"] = time.perf_counter() - started
        for undo in restore:
            undo()
    return {"found": found, "walls": walls, "kept": kept, "crash": crash}


def measure_solve(problem: Any, result: Any) -> dict[str, Any]:
    """The contract's end: outcome, attempts, iterations, the recycle amounts, each point."""
    state = {v: float(result.x[i]) for i, v in enumerate(problem.variable_ids)}
    model, compiled = problem.model, problem.compiled
    recycle = {s: state[f"S{s}@mixed~n[EDC]"] for s in (7, 15, 16)}
    points = {}
    for pid, bound in sorted(compiled.points.items()):
        inputs = [state[v] for v in (*bound.amounts, *bound.spec_inputs)]
        count = len(bound.amounts)
        points[pid] = {
            "form": model._points[pid].form,
            "c_active": sum(1 for a in inputs[:count] if a > 0.0),
            "spec_inputs": dict(zip(bound.spec_inputs, inputs[count:], strict=True)),
            "signature": _signature(model, pid),
        }
    return {
        "outcome": result.outcome,
        "message": result.message,
        "attempts": len(result.attempts),
        "iterations": [a.iterations for a in result.attempts],
        "recycle_n_EDC": recycle,
        "recycle_worst_abs": max(abs(v - N_RECYCLE) for v in recycle.values()),
        "points": points,
    }


def measure_certificate(certificate: dict[str, Any], points: dict[str, Any]) -> dict[str, Any]:
    checks = certificate["checks"]
    return {
        "verification_status": certificate["verification_status"],
        "failing_checks": sorted(c["id"] for c in checks if c["result"] == "fail"),
        "unsupported_checks": sorted(
            c["id"] for c in checks if c["result"] not in ("pass", "fail")
        ),
        "E-108_checks": _checks(certificate, "E-108"),
        "Q-S2-2": {
            pid: {"c_active": p["c_active"], "checks": _checks(certificate, pid.split("#")[0])}
            for pid, p in points.items()
            if p["form"] == "PBETA"
        },
    }


def main(argv: list[str]) -> int:
    out = Path(argv[0]) if argv else Path.home() / ".cache" / "line07" / "w3-q7-probe.json"
    document = json.loads((W3 / "revision.json").read_text(encoding="utf-8"))
    report: dict[str, Any] = {}
    try:
        pre = precheck(document)
        ran = run(document)
    except route.V2RunRefusedError as refused:
        report["refused"] = [r.as_document() for r in refused.refusals]
        out.write_text(json.dumps(report, indent=1, default=str) + "\n", encoding="utf-8")
        print("refusals:", report["refused"])
        print("SUMMARY q7_probe REFUSED | a typed refusal is not a Q7 result (§6)")
        return 1
    walls, found, crash = ran["walls"], ran["found"], ran["crash"]
    measured: dict[str, Any] = {"walls_s": walls, "crash": crash}
    if found is not None:
        problem, result = found.problem, found.result
        measured["notices"] = [n.as_document() for n in found.notices]
    elif "solve" in ran["kept"]:
        (problem, *_), result = ran["kept"]["solve"]
    else:
        problem = result = None
    if result is not None:
        measured.update(measure_solve(problem, result))
    if found is not None:
        measured.update(measure_certificate(found.certificate.as_document(), measured["points"]))
    converged = {pid: p["signature"] for pid, p in measured.get("points", {}).items()}
    passed1, gate1 = p1(pre, converged)
    converged_ok = measured.get("outcome") == "CONVERGED"
    passed2 = found is not None and converged_ok and walls["run_v2_compiled"] <= WALL_S
    passed3 = (
        found is not None
        and converged_ok
        and measured["recycle_worst_abs"] <= A2_ABS
        and bool(measured["E-108_checks"])
        and all(c["result"] == "pass" for c in measured["E-108_checks"])
    )
    iterations = measured.get("iterations") or [0]
    passed4 = measured.get("attempts") == 1 and max(iterations) <= P4_ITERATIONS
    report.update(P1=gate1, run=measured, x0=pre["x0"])
    out.write_text(json.dumps(report, indent=1, default=str) + "\n", encoding="utf-8")
    for key in ("zero_cells", "reference_zero_cells", "zero_sets_equal", "zeros_only_x0",
                "zeros_only_reference", "fraction_worst_abs", "total_worst_rel_4_to_16",
                "signatures_differ"):  # fmt: skip
        print(f"P1 {key}: {gate1[key]}")
    print("P1 total ratios:", {s: repr(r) for s, r in gate1["total_ratio_by_stream"].items()})
    for key, value in measured.items():
        if key != "points":
            print(f"run {key}: {value}")
    for pid, p in measured.get("points", {}).items():
        print(f"point {pid}: {p['form']} C_active {p['c_active']} {p['signature']} "
              f"x0 {gate1['signatures_x0_vs_converged'][pid][0]}")  # fmt: skip
    if crash is not None:
        decision = f"untyped {crash['type']} in the run: neither a Q7 result nor a typed refusal"
    elif passed1 and passed2 and passed3:
        decision = "Q7 closed: EO suffices, D-S2 stands, WO6 continues"
    elif not passed1:
        decision = "P1 FAIL: a start-rule defect (W4-F3)"
    else:
        decision = "Q7 fails (P2 or P3 FAIL with P1 PASS): the run is recorded failed"
    verdict = {True: "PASS", False: "FAIL"}
    print(
        f"SUMMARY q7_probe P1 {verdict[passed1]} P2 {verdict[passed2]} P3 {verdict[passed3]} "
        f"P4 {'met' if passed4 else 'missed'} | {measured.get('outcome')} "
        f"{measured.get('verification_status')}, attempts {measured.get('attempts')}, "
        f"iterations {measured.get('iterations')}, wall {walls['run_v2_compiled']:.1f} s | "
        f"{decision}"
    )
    return 0 if crash is None and passed1 and passed2 and passed3 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
