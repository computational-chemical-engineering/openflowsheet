"""E-F6-19 (ADR 0065): the effective heat capacity and the energy-check margins of the VERIFIED
`h_mass` runs of E-F6-4 (each admitted coverage case) and E-F6-6 (both step-2 legs of its cases).

    python scripts/f6_heat_capacity.py [--write]   # benchmarks/f6/heat-capacity.json

Per run, at each flowing connection whose equilibrium holds one phase: c_p,eff = 1/(dT/dh) in
J/(kg K), dT/dh at fixed (n, P) being the exact derivative of a PH point at the run's (n, h, P) on
the run's own model (its detached sibling, as `f6_equivalence._std_streams`). A two-phase
connection is counted and not used. The margin of a run is the least tolerance/|value| over its
`energy_balance` rows (`null` when every value is exactly 0.0, or no row holds a value). A run
that is not `VERIFIED` is listed by its status and enters no number. A measurement: no verdict
attaches (ADR 0065, risks item 5, reads it).
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from collections.abc import Iterator, Mapping, Sequence
from pathlib import Path
from typing import Any, Final

ROOT: Final = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import coverage_matrix as cm  # noqa: E402
import f6_equivalence as fe  # noqa: E402

TABLE: Final = ROOT / "benchmarks" / "f6" / "heat-capacity.json"
FORMAT: Final = "openflowsheet-f6-heat-capacity-v1"


def margin(checks: Sequence[Mapping[str, Any]]) -> tuple[float, str] | None:
    """The run's least energy-check margin and its check id."""
    found = [
        (c["tolerance"] / abs(c["value"]), str(c["id"]))
        for c in checks
        if c["category"] == "energy_balance" and c["value"] and c["tolerance"]
    ]
    return min(found) if found else None


def one_phase_points(run: Any) -> tuple[dict[str, float], int]:
    """c_p,eff by connection at the flowing one-phase ones, and the count of the others."""
    from openflowsheet.application.v2_compiled_run import _carried
    from openflowsheet.material.model import OutputRequest, PhasePolicy, StateInputs

    at = run.state()
    model = run.problem.model.detached()
    found: dict[str, float] = {}
    several = 0
    for name, layout in run.problem.topology.layouts.items():
        amounts = tuple(layout.variable_id(layout.slots[i]) for i in _carried(layout))
        n = tuple(at[v] for v in amounts)
        if all(v == 0.0 for v in n):
            continue
        pid = f"f6cp:{name}"
        model.state_point(
            pid,
            StateInputs((amounts,), (f"{pid}:h", f"{pid}:P")),
            fe._SPEC_HP,
            layout.substreams[0].substream,
            PhasePolicy("method", "equilibrium"),
            OutputRequest(mixture=("T",)),
        )
        inputs = (*n, at[f"{name}~h"], at[f"{name}~P"])
        model.open(pid, inputs)
        point = model.evaluate(pid, inputs)
        if len(model.signature(pid) or ()) != 1:
            several += 1
            continue
        found[name] = 1.0 / point.jacobian[0][len(n)]
    return found, several


def coverage_runs(admitted: Sequence[tuple[Any, Any]]) -> Iterator[tuple[str, dict[str, Any]]]:
    """E-F6-4's runs: each admitted (unit, method)'s case revision."""
    bases = cm.load_bases()
    for unit, method in admitted:
        entry = bases[method.id]
        yield f"E-F6-4 {unit.id} {method.id}", cm.case_revision(unit, method, entry)


def step2_runs() -> Iterator[tuple[str, dict[str, Any]]]:
    """E-F6-6's runs: both legs of each case of its denominator (`f6gap_reference.json`)."""
    frozen = json.loads(fe.FROZEN.read_text(encoding="utf-8"))["trial"]["cases"]
    ids = [c["revision_id"] for c in frozen if c["step2_in_denominator"]]
    models = fe.load_map()
    for case in fe.compared_cases(fe.load_corpus(), ids):
        legacy = fe.legacy_document(case)
        for leg, convention in (("native", None), ("elemental", fe.SHIFTED)):
            document, _ = fe.std_document(case, legacy, models, convention=convention)
            yield f"E-F6-6 {case['revision_id']} {leg}", document


def measure(document: Mapping[str, Any]) -> dict[str, Any]:
    """One run's row."""
    run = fe.run_std(document)
    certificate = run.certificate.as_document()
    row: dict[str, Any] = {"status": certificate["verification_status"]}
    if row["status"] != "VERIFIED":
        return {**row, "outcome": run.result.outcome}
    points, several = one_phase_points(run)
    least = margin(certificate["checks"])
    return {
        **row,
        "cp_eff": {name: float(f"{value:.6g}") for name, value in points.items()},
        "not_one_phase": several,
        "energy_margin": None if least is None else float(f"{least[0]:.3g}"),
        "energy_check": None if least is None else least[1],
    }


def summarise(rows: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    verified = {name: r for name, r in sorted(rows.items()) if r["status"] == "VERIFIED"}
    values = {f"{n} {c}": v for n, r in verified.items() for c, v in sorted(r["cp_eff"].items())}
    margins = {n: r["energy_margin"] for n, r in verified.items() if r["energy_margin"] is not None}
    least, greatest = min(values, key=values.__getitem__), max(values, key=values.__getitem__)
    tightest = min(margins, key=margins.__getitem__)
    return {
        "runs": len(verified),
        "not_verified": sorted(set(rows) - set(verified)),
        "points": len(values),
        "points_not_one_phase": sum(r["not_one_phase"] for r in verified.values()),
        "cp_eff_J_per_kg_K": {
            "min": values[least],
            "min_at": least,
            "median": float(f"{statistics.median(values.values()):.6g}"),
            "max": values[greatest],
            "max_at": greatest,
        },
        "energy_margin": {
            "min": margins[tightest],
            "min_at": tightest,
            "exact_runs": len(verified) - len(margins),
        },
    }


def admitted_pairs() -> list[tuple[Any, Any]]:
    return [(unit, method) for _, unit, method in cm.admitted_cases(cm._builtin_registry())]


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--write", action="store_true", help=f"write {TABLE.name}")
    args = parser.parse_args(argv)
    runs = [*coverage_runs(admitted_pairs()), *step2_runs()]
    rows = {name: measure(document) for name, document in runs}
    if len(rows) != len(runs):
        raise ValueError("two runs share a name")
    summary = summarise(rows)
    if args.write:
        table = {"format": FORMAT, "summary": summary, "runs": rows}
        TABLE.write_text(json.dumps(table, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"SUMMARY {json.dumps(summary)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
