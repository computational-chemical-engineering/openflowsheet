"""X07b gate G1: the direct cyipopt problem against PyNumero's, in one environment, one process.

Runs every start of NLP-1 and NLP-INF, of the OPT benchmark requests and of the E01 assessment
objectives through both problem classes of `studies/nlp/greybox.py` (`IpoptProblem`,
`PyNumeroProblem`) and compares, per start: Ipopt's status, the classification, the iterations,
the decisions (scaled) and the objective of the re-solved simulation. Before that, at the initial
point and at a perturbed one, it compares what each hands Ipopt: bounds, scaling, objective,
gradient, rows and Jacobian, matched by name.

Every direct solve runs before the first PyNumero problem is built. Building one calls the AMPL
library's `fpinit`, which sets the x87 unit of the whole process to 53-bit precision; OpenBLAS's
`dnrm2` uses that unit, so a direct solve after it is not the one the adapter makes alone. The
control word each pass ran under is recorded.

Pass (design section 6, G1): equal report status and equal classification of every start; where
that is `KKT_POINT_VERIFIED`, decisions within 1e-9 scaled and the objective within 1e-9 relative.

Usage, in the audited environment as `scripts/m03_nlp_check.sh` sets it up:
    python scripts/x07b_g1_compare.py OUT.json [CASE ...]
"""

from __future__ import annotations

import ctypes
import json
import sys
import tempfile
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "tests"), str(ROOT / "benchmarks" / "opt")]

import performance  # noqa: E402
import test_e01_b_nlp as e01  # noqa: E402
import test_e01_integration as e01_p2  # noqa: E402
import test_opt_benchmarks_nlp as opt  # noqa: E402
import test_opt_cost_lca_nlp as opt_cost  # noqa: E402
from m03_support import flowsheet, nlp_formulation  # noqa: E402

from openflowsheet.studies.nlp import closure, greybox  # noqa: E402
from openflowsheet.studies.nlp.formulation import FullSpaceNlp  # noqa: E402

VERIFIED = "KKT_POINT_VERIFIED"
TOLERANCE = 1e-9


@dataclass
class Solved:
    """One case through one problem class: the report, each start's run and its problem."""

    report: dict[str, Any] = field(default_factory=dict)
    x87: str = ""
    runs: list[Any] = field(default_factory=list)
    nlps: list[FullSpaceNlp] = field(default_factory=list)
    scales: list[float] = field(default_factory=list)


def _study(formulation: Any) -> Callable[[Path], dict[str, Any]]:
    return lambda _: closure.optimize(formulation(), flowsheet({})).as_document()


def _revision(module: Any, case: str) -> Callable[[Path], dict[str, Any]]:
    return lambda directory: module._run(case, directory).report.as_document()


def _performance(case: str) -> Callable[[Path], dict[str, Any]]:
    """OPT's performance requests (`benchmarks/opt/performance.py`) on the S11 flowsheets."""

    def run(directory: Path) -> dict[str, Any]:
        document = json.loads((performance.S11 / performance.CASES[case]).read_bytes())
        request = json.loads((performance.REQUESTS / f"{case}.json").read_bytes())
        return opt.optimize_revision(
            document,
            request,
            directory=directory / f"perf-{case}",
            solve_policy=opt.POLICY,
            check_policy=opt.CheckPolicy(),
            routes=opt.REVISION_ROUTES,
        ).report.as_document()

    return run


def _ratio_past_its_pole() -> Any:
    """E01's derived ratio: a declared constraint on an assessment output and a pole's row. Only
    start 2 is inside the pole."""
    formulation = e01.ncac_formulation(e01.ncac_program())
    return replace(formulation, starts=(formulation.starts[2],))


CASES: dict[str, Callable[[Path], dict[str, Any]]] = {
    "NLP-1": _study(nlp_formulation),
    "NLP-INF": _study(lambda: nlp_formulation("NLP-INF")),
    **{
        case: _revision(opt, case)
        for case in ("OPT-A1", "OPT-A2", "OPT-A2b", "OPT-A3", "OPT-C0", "OPT-N1")
    },
    **{case: _revision(opt_cost, case) for case in ("OPT-C", "OPT-L")},
    **{f"perf {case}": _performance(case) for case in ("TH-R1", "M1", "C-MW")},
    "E01-B tac": _study(lambda: e01.bound(e01.program(), "tac")),
    "E01-B ncac": _study(_ratio_past_its_pole),
    "E01-P2 tac": _study(lambda: e01.bound(e01_p2.p2(), "tac")),
}


def _x87_control_word() -> str:
    """The x87 control word (glibc's `fenv_t` starts with it): 0x37f is the 64-bit default."""
    environment = (ctypes.c_ushort * 32)()
    ctypes.CDLL("libm.so.6").fegetenv(environment)
    return hex(environment[0])


def _solve(case: str, problem: Any, directory: Path) -> Solved:
    found = Solved()
    solve_start, build = greybox.solve_start, greybox.PROBLEM

    def solving(host: Any, formulation: Any, *args: Any, **kwargs: Any) -> Any:
        run = solve_start(host, formulation, *args, **kwargs)
        found.runs.append(run)
        found.scales = [decision.scale for decision in formulation.decisions]
        return run

    def building(nlp: FullSpaceNlp) -> Any:
        found.nlps.append(nlp)
        return problem(nlp)

    greybox.solve_start, greybox.PROBLEM = solving, building  # type: ignore[assignment]
    try:
        # The revision cases memoise by directory, so each problem class has its own.
        found.report = CASES[case](directory / problem.__name__)
        found.x87 = _x87_control_word()
    finally:
        greybox.solve_start, greybox.PROBLEM = solve_start, build
    return found


# -- what each hands Ipopt ------------------------------------------------------------------------


def _handed(nlp: FullSpaceNlp) -> dict[str, float]:
    """The worst absolute difference between the two problems' data, matched by name."""
    direct, pyomo = greybox.IpoptProblem(nlp), greybox.PyNumeroProblem(nlp)
    reference = greybox.CyIpoptNLP(pyomo.pynumero, halt_on_evaluation_error=False)
    names = pyomo.pynumero.primals_names()
    outputs, inputs = pyomo.model.greybox.outputs, pyomo.model.greybox.inputs
    columns = [names.index(inputs[name].name) for name in nlp.primal_ids]
    columns += [names.index(outputs[name].name) for name in nlp.output_ids]
    formulation, model = nlp.formulation, pyomo.model
    rows = [f"greybox.{name}" for name in nlp.equality_ids]
    rows += [f"greybox.output_constraints[{name}]" for name in nlp.output_ids]
    rows += [model.inequalities[item.constraint_id].name for item in formulation.constraints]
    for block in nlp.output_blocks:
        rows += [model.component(block.constraint)[name].name for name in block.admissibility]
    listed = pyomo.pynumero.constraint_names()
    assert sorted(rows) == sorted(listed), sorted(set(rows) ^ set(listed))[:6]
    order = [listed.index(name) for name in rows]

    def worst(ours: Any, theirs: Any, scale: Any = 1.0) -> float:
        return float(np.max(np.abs(np.asarray(ours) - np.asarray(theirs)) / scale, initial=0.0))

    def dense(problem: Any, vector: Any) -> Any:
        matrix = np.zeros((len(rows), len(names)))
        np.add.at(matrix, problem.jacobianstructure(), problem.jacobian(vector))
        return matrix

    _, x_scale, g_scale = reference.scaling_factors()
    bounds = [np.clip(b, -2e19, 2e19) for b in (reference.x_lb(), reference.x_ub())]
    row_bounds = [np.clip(b, -2e19, 2e19) for b in (reference.g_lb(), reference.g_ub())]
    # A Pyomo row carries its constant in its bounds; the direct row carries it in its value.
    shift = np.array([0.0] * (len(nlp.equality_ids) + len(nlp.output_ids))
                     + [item.expression.constant for item in formulation.constraints])  # fmt: skip
    shift = np.concatenate([shift, np.zeros(len(rows) - shift.size)])
    result = {
        "start": worst(direct.start, reference.x_init()[columns]),
        "bounds": max(map(worst, direct.variable_bounds(), [b[columns] for b in bounds])),
        "row_bounds": max(map(worst, direct.row_bounds(), [b[order] + shift for b in row_bounds])),
        "scaling": max(map(worst, direct.scaling(), (x_scale[columns], g_scale[order]))),
    }
    for label, factor in (("start", 1.0), ("moved", 1.0 + 1e-4)):
        vector = direct.start * factor
        theirs = np.empty_like(vector)
        theirs[columns] = vector
        objective = reference.objective(theirs)
        magnitude = max(1.0, abs(objective))
        result[f"objective ({label})"] = worst(direct.objective(vector), objective, magnitude)
        gradient = reference.gradient(theirs)[columns]
        result[f"gradient ({label})"] = worst(direct.gradient(vector), gradient)
        values = reference.constraints(theirs)[order] + shift
        ours = direct.constraints(vector)
        result[f"rows ({label})"] = worst(ours, values, np.maximum(1.0, np.abs(ours)))
        jacobian = dense(reference, theirs)[np.ix_(order, columns)]
        result[f"jacobian ({label})"] = worst(dense(direct, vector), jacobian)
    return result


# -- the comparison -------------------------------------------------------------------------------


def _objective(run: Any) -> float | None:
    return None if run.verification is None else run.verification.objective


def _start(index: int, direct: Solved, pynumero: Solved) -> dict[str, Any]:
    ours, theirs = direct.runs[index], pynumero.runs[index]
    classes = [solved.report["starts"][index]["classification"] for solved in (direct, pynumero)]
    decisions = [np.array(run.final_decisions) / direct.scales for run in (ours, theirs)]
    primals = [
        solved.runs[index].final_primal * solved.nlps[index].primal_scaling()
        for solved in (direct, pynumero)
    ]
    f, g = _objective(ours), _objective(theirs)
    row = {
        "start": index,
        "ipopt_status": [ours.ipopt_status, theirs.ipopt_status],
        "classification": classes,
        "iterations": [ours.iterations, theirs.iterations],
        "evaluations": [ours.evaluations, theirs.evaluations],
        "wall_time_s": [ours.wall_time_s, theirs.wall_time_s],
        "decisions_scaled": float(np.max(np.abs(decisions[0] - decisions[1]))),
        "primal_scaled": float(np.max(np.abs(primals[0] - primals[1]))),
        "objective_relative": None if f is None or g is None else abs(f - g) / max(1.0, abs(g)),
        "final_primal": [float(value).hex() for value in ours.final_primal],
    }
    row["pass"] = classes[0] == classes[1] and (
        classes[0] != VERIFIED
        or (row["decisions_scaled"] <= TOLERANCE and row["objective_relative"] <= TOLERANCE)
    )
    return row


def _case(direct: Solved, pynumero: Solved) -> dict[str, Any]:
    assert direct.runs and len(direct.runs) == len(pynumero.runs), direct.report.get("reasons")
    status = [solved.report["status"] for solved in (direct, pynumero)]
    active = [(solved.report["candidate"] or {}).get("active_set") for solved in (direct, pynumero)]
    names = [
        None if items is None else sorted(str(item.get("name")) for item in items)
        for items in active
    ]
    starts = [_start(index, direct, pynumero) for index in range(len(direct.runs))]
    handed = [_handed(nlp) for nlp in direct.nlps]
    nlp = direct.nlps[0]
    return {
        "status": status,
        "x87_control_word": [direct.x87, pynumero.x87],
        "active_set": names,
        "size": {
            "primal": len(nlp.primal_ids),
            "outputs": len(nlp.output_ids),
            "admissibility": sum(len(block.admissibility) for block in nlp.output_blocks),
            "declared": len(nlp.formulation.constraints),
        },
        "handed_worst": {key: max(item[key] for item in handed) for key in handed[0]},
        "starts": starts,
        "pass": status[0] == status[1]
        and names[0] == names[1]
        and all(row["pass"] for row in starts),
    }


def main(out: Path, chosen: list[str]) -> int:
    with tempfile.TemporaryDirectory() as directory:
        passes = [
            {case: _solve(case, problem, Path(directory)) for case in chosen or CASES}
            for problem in (greybox.IpoptProblem, greybox.PyNumeroProblem)
        ]
        cases = {case: _case(passes[0][case], passes[1][case]) for case in chosen or CASES}
    out.write_text(json.dumps(cases, indent=1) + "\n", encoding="utf-8")
    for case, row in cases.items():
        starts = row["starts"]
        iterations = " ".join("{}/{}".format(*item["iterations"]) for item in starts)
        objective = [r["objective_relative"] for r in starts if r["objective_relative"] is not None]
        print(
            f"{case:11s} {row['status'][0]:20s} {'pass' if row['pass'] else 'FAIL'} "
            f"y={row['size']['outputs']:<3d} adm={row['size']['admissibility']:<3d} "
            f"it {iterations}  ipopt {[r['ipopt_status'] for r in starts]} "
            f"d {max(r['decisions_scaled'] for r in starts):.1e} "
            f"z {max(r['primal_scaled'] for r in starts):.1e} "
            f"f {max(objective, default=float('nan')):.1e} "
            f"handed {max(row['handed_worst'].values()):.1e}"
        )
    failed = [case for case, row in cases.items() if not row["pass"]]
    for index, name in enumerate(("direct", "PyNumero")):
        words = sorted({row["x87_control_word"][index] for row in cases.values()})
        print(f"x87 control word, {name}: {words}")
    print(f"{'FAIL' if failed else 'PASS'} G1: {len(cases)} cases, failed: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]), sys.argv[2:]))
