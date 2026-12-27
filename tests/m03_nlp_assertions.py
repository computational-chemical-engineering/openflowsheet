"""What a report of NLP-INF, of NLP-1 and of Q-F2 must show on any machine: the assertions B1 to
B10, B12 and B13 of `docs/derivations/X07b-ruling-1.md`, sections 6 and 10, beside the comparison
with the record.

A start of an infeasible problem ends where its path took it, and that moves with the last digit
of the processor. So its last iterate is judged at its own decisions, by the closed forms of the
ruling's section 1. They hold because the vapour of the closed loop is that of one flash of the
fresh feed (M03 spec section 4.3), and `benchmarks/syn001/oracle.py` computes it without the
package. B10 is a floor of `m03_fixture_compare`; B11 is made where the reports are.
"""

from __future__ import annotations

import math
from typing import Any, Final

from m03_fixture_compare import (
    FLASH_T,
    NLP_1,
    NLP_INF,
    NLP_INF_START,
    RECOVERY,
    SPLIT,
    TAU_ABS,
    VERIFIED,
    Machine,
    candidates_start,
    check_of,
    fixture_differences,
    measurement_differences,
    of_this_machine,
)
from m03_support import number, reference

from benchmarks.syn001.oracle import DomainError, recycle_oracle
from openflowsheet.run.compare import V2_RELATIVE_TOLERANCE
from openflowsheet.studies.nlp.formulation import IPOPT_OPTIONS
from openflowsheet.studies.nlp.tolerances import TAU_FEAS

#: NLP-INF asks for more of A than the feed has (spec section 8.1), so no decision is feasible.
RECOVERY_INF: Final = 1.05
FRESH: Final = (1.0, 1.0, 1.0)
C_P, T_HEATER = 100.0, 350.0
MAX_ITERATIONS: Final = int(IPOPT_OPTIONS["max_iter"])
#: B2: the two ways a start of NLP-INF may end, and the name of Ipopt's status in B3's words.
ENDINGS: Final = {
    ("INFEASIBLE_REPORTED", 2): "Infeasible_Problem_Detected",
    ("SOLVER_FAILED", -1): "Maximum_Iterations_Exceeded",
}
TAU_ACTIVE, TAU_V2, MIN_MARGIN = 1e-6, 1e-6, 1e-3
#: B13: the one quantity of Q-F2 whose ratio is roundoff.
ROUNDOFF: Final = "ipopt_primal_infeasibility"


def closed_forms(split: float, flash_t: float, recovery: float) -> tuple[float, float, float]:
    """The scaled constraint, the objective and the size of its slope in the split fraction, with
    the heater liquid: `Q_h = c_p [F (T_h - T_feed) + t (T_h - T_f)]`, `t = r L/(1 - r)`. The sum
    of the two duties does not depend on the split fraction."""
    loop = recycle_oracle(FRESH, split, flash_t)
    constraint = (loop.flash.vapor[0] - recovery * FRESH[0]) / 3.0
    objective = (loop.Q_heater + loop.Q_flash) / 1e5 + 100.0 * (loop.Q_heater / 1e5) ** 2
    duty_slope = C_P * sum(loop.flash.liquid) * (T_HEATER - flash_t) / (1.0 - split) ** 2
    return constraint, objective, abs(200.0 * loop.Q_heater * duty_slope / 1e10)


def _bounds(decisions: Any) -> tuple[list[str], list[str]]:
    """The bounds a point lies on within spec section 8.5's `tau_active`, and those it breaks."""
    active, broken = [], []
    for entry in reference()["nlp"]["NLP-1"]["decisions"]:
        value, scale = decisions[entry["id"]], number(entry["scale"])
        for side, sign in (("lower", 1.0), ("upper", -1.0)):
            slack = sign * (value - number(entry[side])) / scale
            if slack <= TAU_ACTIVE:
                active.append(f"{entry['id']}:{side}")
            if not slack >= -TAU_FEAS:
                broken.append(f"{entry['id']}:{side}")
    return active, broken


def start_problems(start: Any, label: str) -> list[str]:
    """B2 and B4 to B7 on one start of NLP-INF."""
    ending, iterations = (start["classification"], start["ipopt_status"]), start["iterations"]
    limit = ending == ("SOLVER_FAILED", -1)
    if ending not in ENDINGS or not (
        iterations == MAX_ITERATIONS if limit else 0 < iterations < MAX_ITERATIONS
    ):
        return [f"B2 {label}: {ending} after {iterations} iterations is no ending of NLP-INF"]
    decisions, v3, v5, v6 = (
        start["final_decisions"],
        *(check_of(start, name) for name in ("V3", "V5", "V6")),
    )
    found = []
    active, broken = _bounds(decisions)
    if sorted(v3["active_set"]) != sorted(active) or v3["violated"] != [RECOVERY]:
        found.append(f"B4 {label}: active {v3['active_set']}, at {active}; {v3['violated']}")
    if broken:
        return [*found, f"section 3, {label}: outside the box at {broken}"]
    try:
        constraint, objective, slope = closed_forms(
            decisions[SPLIT], decisions[FLASH_T], RECOVERY_INF
        )
    except DomainError as error:
        return [*found, f"B5 {label}: no closed form there: {error}"]
    for name, value, expected, relative, absolute in (
        ("B5 recovery_A", v6["constraint_values"][RECOVERY], constraint, 0.0, TAU_FEAS),
        ("B5 objective", v6["objective"], objective, V2_RELATIVE_TOLERANCE, 0.0),
        ("B6 V5's residual", v5["stationarity_residual_inf"], slope, V2_RELATIVE_TOLERANCE, 0.0),
    ):
        if not math.isclose(value, expected, rel_tol=relative, abs_tol=absolute):
            found.append(f"{name}, {label}: {value!r} against the closed form {expected!r}")
    return found + _far_from_feasible(start, label)


def _far_from_feasible(start: Any, label: str) -> list[str]:
    """B7, and that Ipopt's two other measures are numbers."""
    final, v2 = start["ipopt_final"], check_of(start, "V2")
    margins = [split["margin"] for split in check_of(start, "V4")["splits"]]
    found = []
    if not final["primal_infeasibility"] > float(IPOPT_OPTIONS["constr_viol_tol"]):
        found.append(f"B7 {label}: violation {final['primal_infeasibility']!r}")
    if not v2["scaled_difference_inf"] > TAU_V2:
        found.append(f"B7 {label}: V2's difference {v2['scaled_difference_inf']!r}")
    if not (margins and all(margin > MIN_MARGIN for margin in margins)):
        found.append(f"B7 {label}: V4's margins {margins}")
    measures = [final[name] for name in sorted(final)]
    if not all(isinstance(value, float) and math.isfinite(value) for value in measures):
        found.append(f"section 3, {label}: Ipopt's final measures {measures}")
    return found


def infeasible_problems(report: Any) -> list[str]:
    """B1 to B7 on NLP-INF's report."""
    found = []
    claims = (
        report["status"],
        report["candidate"],
        report["distinct_local_solutions"],
        report["claims"]["local_stationarity"],
    )
    if claims != ("INFEASIBLE_REPORTED", None, 0, False) or claims[3] is not False:
        found.append(f"B1: status, candidate, solutions, stationarity: {claims}")
    for index, start in enumerate(report["starts"]):
        label = f"start {index}"
        found += start_problems(start, label)
        failing = [check["check"] for check in start["checks"] if check["outcome"] == "fail"]
        status = start["ipopt_status"]
        name = ENDINGS.get((start["classification"], status))
        expected = {
            "code": start["classification"],
            "subject": label,
            "detail": f"Ipopt {name} ({status}); failing V checks: {', '.join(failing)}",
        }
        reason = report["reasons"][index] if index < len(report["reasons"]) else None
        if reason != expected or failing != ["V2", "V3", "V5"]:
            found.append(f"B3 {label}: {reason} against {expected}")
    if not len(report["reasons"]) == len(report["starts"]) == 3:
        found.append("B3: not one reason for each of three starts")
    return found


def candidate_problems(report: Any) -> list[str]:
    """B8 and B9 on NLP-1's report: the candidate against the starts of the same report."""
    index = candidates_start(report)
    if index is None:
        return ["B8: the candidate is no verified start"]
    found = []
    objectives = [
        check_of(start, "V6")["objective"] if start["classification"] == VERIFIED else math.inf
        for start in report["starts"]
    ]
    if index != objectives.index(min(objectives)):
        found.append(f"B8: start {index} is not the first of least objective, {objectives}")
    kkt = report["candidate"]["kkt"]
    residual = kkt["stationarity_residual_inf"]
    of_the_start = check_of(report["starts"][index], "V5")["stationarity_residual_inf"]
    if residual != of_the_start:
        found.append(f"B9: the residual {residual!r} is not start {index}'s {of_the_start!r}")
    multiplier, row = (
        kkt[name][RECOVERY] for name in ("multipliers", "constraint_gradients_scaled")
    )
    reduced = [
        slope - multiplier * entry
        for slope, entry in zip(kkt["objective_gradient_scaled"], row, strict=True)
    ]
    if not abs(max(map(abs, reduced)) - residual) <= TAU_ABS:
        found.append(f"B9: the gradients give {reduced}, the residual is {residual!r}")
    return found


def fixture_problems(name: str, emitted: Any, committed: Any, machine: Machine) -> list[str]:
    """Everything the ruling asks of one fixture emitted on `machine`: its own assertions, and the
    comparison with the record that is made there."""
    found = []
    if name == NLP_INF:
        found = infeasible_problems(emitted)
    elif name == NLP_INF_START:
        found = start_problems(emitted, "start 0")
    elif name == NLP_1:
        found = candidate_problems(emitted)
    return found + fixture_differences(*of_this_machine(emitted, committed, machine, name))


def _quotient(item: Any) -> float | None:
    """B12: the ratio that a measured value and its tolerance give."""
    value, tolerance = item["value"], item["tolerance"]
    if item["sense"] == "lower":
        return float(value / tolerance)
    return None if value == 0.0 else float(tolerance / value)


def _least_margin(q_f2: Any, *without: str) -> tuple[float, str, int]:
    """The first of the least ratio in the order ratio, quantity, start, each ratio made here."""
    return min(
        (ratio, quantity, index)
        for index, start in enumerate(q_f2["starts"])
        for quantity, item in start["measured"].items()
        if quantity not in without and (ratio := _quotient(item)) is not None
    )


def margin_problems(q_f2: Any, recorded: Any) -> list[str]:
    """B12 and B13 on Q-F2's report: its least margin within the report itself, and the least of
    the quantities that roundoff does not decide against the record's."""
    found = [
        f"B12 start {index} {quantity}: ratio {item['ratio']!r} against {_quotient(item)!r}"
        for index, start in enumerate(q_f2["starts"])
        for quantity, item in start["measured"].items()
        if item["ratio"] != _quotient(item)
    ]
    least = _least_margin(q_f2)
    closest = tuple(q_f2["closest"][name] for name in ("ratio", "quantity", "start"))
    if closest != least:
        found.append(f"B12: closest is {closest}, the values give {least}")
    if not least[0] >= recorded["margin_factor"]:
        found.append(f"B12: {least} is inside the margin factor {recorded['margin_factor']!r}")
    if q_f2["within_margin_factor"] != []:
        found.append(f"B12: within_margin_factor is {q_f2['within_margin_factor']}")
    other, expected = _least_margin(q_f2, ROUNDOFF), _least_margin(recorded, ROUNDOFF)
    if other[1:] != expected[1:]:
        found.append(f"B13: the least of the other margins is {other}, the record's {expected}")
    return found


def measurement_problems(emitted: Any, committed: Any, machine: Machine) -> list[str]:
    """Everything the ruling asks of `benchmarks/m03/nlp-measurements.json` made on `machine`: B12
    and B13 on the report as it came, and the comparison with the record that is made there."""
    found = margin_problems(emitted["q_f2"], committed["q_f2"])
    return found + measurement_differences(*of_this_machine(emitted, committed, machine))
