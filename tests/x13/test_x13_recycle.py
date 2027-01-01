"""The third start of a `std.cstr` in a recycle, from empty tears (X13-spec 3.2; X13-rulings 12):
X13.A50 (KC6 with a part of its outlet returned), A51 (RC1, a recycle of another composition) and
A52 (the splitter's parts in that start, and Newton's matrix there; X13-rulings 14)."""

from __future__ import annotations

from typing import Any

import numpy as np
import pytest
from test_x13_second_start import (
    CASES,
    FLOW,
    KELVIN,
    kc6,
    temperature,
    told,
    verified,
    with_a_recycle,
)
from unit_support import (
    SHIFT,
    UNIT,
    failed_solves,
    failing,
    instance,
    quantity,
    run,
    specification,
)

from openflowsheet.application import v2_compiled_run, v2_reactor_start, v2_repropagation
from openflowsheet.application.v2_repropagation import REPROPAGATED
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1
from openflowsheet.records.importers.legacy import available_records
from openflowsheet.records.stack import LegacyStore, StoreStack
from openflowsheet.records.store import RecordStore

LOOPS = CASES["recycles"]


def fed_at(t_in: float) -> dict[str, Any]:
    """KC6 with its feed at `t_in`."""
    revision = kc6(4.2)
    feed = next(i for i in revision["instances"] if i["id"] == "f1")["parameters"]
    feed["t_spec"] = quantity("temperature", "K", t_in)
    return revision


def later_solves(found: Any) -> int:
    """How many solves of the run started after the first."""
    return sum(a.opening_source == REPROPAGATED for a in found.result.attempts)


def at_the_state_of(found: Any, case: dict[str, Any]) -> None:
    extent = found.state()[f"{UNIT}~xi[r1]"]
    assert extent == pytest.approx(float(case["extents"][0]), rel=0, abs=FLOW)
    assert temperature(found) == pytest.approx(float(case["temperature_K"]), rel=0, abs=KELVIN)


RETURNED = pytest.mark.parametrize(("t_in", "part"), [(560, 0.2), (560, 0.5), (600, 0.5)])


@RETURNED
def test_a50_the_tank_in_its_recycle_is_found_ignited(t_in: int, part: float) -> None:
    """As served. Which of the later starts converged is not asserted: the second one starts from a
    cold tank, and rounding decides what its solve does."""
    found = verified(with_a_recycle(fed_at(t_in), part, t_in))
    at_the_state_of(found, LOOPS[f"KC6_fed_at_{t_in}_K"])
    assert told(found) == []


def the_ends_of_the_marches(monkeypatch: Any) -> list[float]:
    """The extent at which each march of a run's tank ends, filled in as the run goes."""
    march, ends = v2_reactor_start.settled, []

    def recorded(*given: Any) -> Any:
        end = march(*given)
        ends.append(float(end.extents[0]))
        return end

    monkeypatch.setattr(v2_reactor_start, "settled", recorded)
    return ends


COLD = LOOPS["KC6_fed_at_560_K"]["march_with_2.2_times_the_feed"]


def test_a50_the_recycle_fills_from_empty(monkeypatch: Any) -> None:
    """The third start by itself: the tank marches to the steady state it has on its feed alone,
    and the solve from there converges. A flowsheet with a tank has no `empty_start_used`."""
    failed_solves(monkeypatch, 2)
    ends, case = the_ends_of_the_marches(monkeypatch), LOOPS["KC6_fed_at_560_K"]
    found = verified(with_a_recycle(fed_at(560), 0.2, 560.0))
    at_the_state_of(found, case)
    assert (found.start_source, later_solves(found), told(found)) == (REPROPAGATED, 2, [])
    assert found.problem.refilling
    assert "empty_start_used" not in {n.code for n in found.notices}
    assert ends == pytest.approx([COLD, float(case["extents"][0])], rel=0, abs=1e-6)


def test_a50_control_the_tears_as_discarded(monkeypatch: Any) -> None:
    """With the discarded state in place of an empty tear the third march ends cold, as the second
    does. What a solve makes of a cold start is rounding's, and not asserted."""
    failed_solves(monkeypatch, 3)
    monkeypatch.setattr(v2_repropagation, "emptied", dict)
    ends = the_ends_of_the_marches(monkeypatch)
    found = run(with_a_recycle(fed_at(560), 0.2, 560.0))
    assert ends == pytest.approx([COLD, COLD], rel=0, abs=1e-6)
    assert told(found) == [(UNIT, "flowsheet")]


def test_a50_the_tear_may_be_the_whole_outlet_of_the_tank(monkeypatch: Any) -> None:
    """The second start converges here. In a third one the empty outlet says nothing of the
    extents: the tank marches from 0 on its feed, and the tear takes the end of that march."""
    revision = with_a_recycle(fed_at(560), 0.2, 560.0)
    recycle, whole = (
        next(c for c in revision["connections"] if c["id"] == name) for name in ("S4", "S")
    )
    hint = recycle.pop("initialization_hint")
    whole["initialization_hint"] = {k.replace("S4", "S", 1): v for k, v in hint.items()}
    with monkeypatch.context() as patched:
        failed_solves(patched, 1)
        found, case = verified(revision), LOOPS["KC6_fed_at_560_K"]
    at_the_state_of(found, case)
    assert later_solves(found) == 1

    march, begun = v2_reactor_start.settled, []

    def recorded(rates: Any, extents: Any, total: float) -> Any:
        begun.append(list(extents))
        return march(rates, extents, total)

    monkeypatch.setattr(v2_reactor_start, "settled", recorded)
    settling: dict[str, str] = {}
    store = StoreStack(RecordStore.in_memory(), LegacyStore(available_records))
    compilation = v2_compiled_run.compile_v2(revision, store, F6_COMPILED_V1)
    _, problem = compilation.again(settling)
    empty = v2_repropagation.emptied({"S": (1.0, 1.0, 1.0, 1.0, 0.0, 1e5)})
    x = dict(zip(problem.variable_ids, v2_compiled_run._refilled(problem, empty), strict=True))
    assert (settling, begun) == ({UNIT: "steady"}, [[0.0]])
    extent = float(case["extents"][0])
    assert x[f"{UNIT}~xi[r1]"] == pytest.approx(extent, rel=0, abs=FLOW)
    assert x["S@fluid~n[CO]"] == pytest.approx(1.0 - extent, rel=0, abs=FLOW)


def test_a50_a_run_that_converges_at_the_second_start_has_no_third(monkeypatch: Any) -> None:
    again, made = v2_compiled_run.V2Compilation.again, []

    def counted(self: Any, settling: dict[str, str]) -> Any:
        made.append(1)
        assert len(made) == 1, "a third composition"
        return again(self, settling)

    failed_solves(monkeypatch, 1)
    monkeypatch.setattr(v2_compiled_run.V2Compilation, "again", counted)
    found = verified(with_a_recycle(fed_at(640), 0.2, 640.0))
    at_the_state_of(found, CASES["KC6"])
    assert (later_solves(found), made) == (1, [1])


class MatrixSeenError(Exception):
    """Ends a run whose matrix was the question."""


def third_solve(monkeypatch: Any, revision: dict[str, Any], ends: bool) -> tuple[Any, Any, Any]:
    """The start by variable and Newton's matrix there of the third solve of a run whose first two
    solves count as failed, and the run; without `ends` it stops at the matrix."""
    failed_solves(monkeypatch, 2)
    solve, starts, matrices = v2_compiled_run._solved_from, [], []

    def solved(problem: Any, start: Any) -> Any:
        starts.append(dict(zip(problem.variable_ids, start.tolist(), strict=True)))
        if len(starts) == 3:
            jacobian = problem.jacobian

            def recorded(x: Any) -> Any:
                matrices.append(jacobian(x))
                if not ends:
                    raise MatrixSeenError
                return matrices[-1]

            problem.jacobian = recorded
        return solve(problem, start)

    monkeypatch.setattr(v2_compiled_run, "_solved_from", solved)
    found = None
    if ends:
        found = run(revision)
    else:
        with pytest.raises(MatrixSeenError):
            run(revision)
    return starts[2], matrices[0].toarray(), found


def least_singular_value(matrix: Any) -> float:
    """Of `matrix` with the largest entry of each row, then of each column, scaled to 1."""
    scaled = matrix / np.abs(matrix).max(axis=1, keepdims=True)
    scaled = scaled / np.abs(scaled).max(axis=0, keepdims=True)
    return float(np.linalg.svd(scaled, compute_uv=False)[-1])


@RETURNED
def test_a52_the_third_start_parts_the_outlet(t_in: int, part: float, monkeypatch: Any) -> None:
    """The start differs from the solution in flows only, and all rows are linear in these: the
    first step is exact. A second one is allowed for its rounding."""
    revision = with_a_recycle(fed_at(t_in), part, t_in)
    start, matrix, found = third_solve(monkeypatch, revision, ends=True)
    for branch, share in (("S4", part), ("S5", 1.0 - part)):
        for species in SHIFT:
            whole = start[f"S@fluid~n[{species}]"]
            assert start[f"{branch}@fluid~n[{species}]"] == pytest.approx(share * whole, rel=1e-15)
        for name in ("h", "P"):
            assert start[f"{branch}~{name}"] == start[f"S~{name}"]
    assert least_singular_value(matrix) > 1e-9
    assert (found.result.outcome, failing(found), later_solves(found)) == ("CONVERGED", [], 2)
    at_the_state_of(found, LOOPS[f"KC6_fed_at_{t_in}_K"])
    assert found.result.attempts[-1].iterations <= 2


@RETURNED
def test_a52_control_the_whole_outlet_in_both(t_in: int, part: float, monkeypatch: Any) -> None:
    """Copied as in the other starts, the recycle takes the tank's whole outlet: the matrix is
    singular. The number of iterations is no control, rounding decides it."""
    monkeypatch.setattr(v2_compiled_run, "SPLITTER", "none")
    revision = with_a_recycle(fed_at(t_in), part, t_in)
    _, matrix, _ = third_solve(monkeypatch, revision, ends=False)
    assert least_singular_value(matrix) < 1e-14


def with_a_mixed_inlet(revision: dict[str, Any], part: float, t_in: float) -> dict[str, Any]:
    """`revision` with a recycle of `part` whose tear is not the recycle but the stream F0 from a
    mixer to the tank, with the feed at `t_in` as its hint."""
    with_a_recycle(revision, part, t_in)
    by_name = {c["id"]: c for c in revision["connections"]}
    recycle, feed = by_name["S4"], by_name["F1"]
    hint = recycle.pop("initialization_hint")
    amounts = {s["id"].removeprefix("n_1_"): s["value"] for s in revision["specifications"][:4]}
    hint = {k.replace("S4", "F0", 1): v for k, v in hint.items()}
    hint |= {f"F0@fluid~n[{c}]": quantity("molar_flow", "mol/s", n) for c, n in amounts.items()}
    revision["instances"].append(instance("mx", "std.mixer", "mixer", {}))
    recycle["to"] = feed["to"] = {"instance": "mx", "port": "inlet"}
    revision["connections"].append(
        {
            **feed,
            "id": "F0",
            "from": {"instance": "mx", "port": "outlet"},
            "to": {"instance": UNIT, "port": "inlet"},
            "initialization_hint": hint,
        }
    )
    return revision


def test_a50_a_tear_on_the_mixed_inlet_is_not_covered(monkeypatch: Any) -> None:
    """Empty, it leaves the tank without a feed: there is one march, the second start's, and it
    ends cold. Rounding decides whether the solve from there converges; the run ends at the one
    steady state of the loop, or failed with the notice, and nothing else."""
    ends = the_ends_of_the_marches(monkeypatch)
    found = run(with_a_mixed_inlet(fed_at(560), 0.2, 560.0))
    cold = LOOPS["KC6_fed_at_560_K"]["march_with_2.0_times_the_feed"]
    assert ends in ([], [pytest.approx(cold, rel=0, abs=1e-6)])
    status = found.certificate.verification_status
    if found.result.converged:
        assert (status, failing(found), told(found)) == ("VERIFIED", [], [])
        at_the_state_of(found, LOOPS["KC6_fed_at_560_K"])
    else:
        assert (status, told(found)) == ("FAILED", [(UNIT, "flowsheet")])
        assert v2_compiled_run.converged_states(found) == {}


def rc1() -> dict[str, Any]:
    """KC6's tank and a separator that returns the parts `split` of its outlet at `back` K."""
    case = LOOPS["RC1"]
    revision = fed_at(case["T_in"])
    feed = {s["id"].removeprefix("n_1_"): s["value"] for s in revision["specifications"][:4]}
    pressure = next(i for i in revision["instances"] if i["id"] == UNIT)["parameters"]["p_spec"]
    split = {c: quantity("dimensionless", "1", case["split"][c]) for c in SHIFT}
    given = {"split_top": split, "p_top": pressure, "p_bottom": pressure}
    revision["instances"].append(instance("sep", "std.component_separator", "separator", given))
    stream = next(c for c in revision["connections"] if c["id"] == "S")
    stream["to"] = {"instance": "sep", "port": "inlet"}
    hint = {
        f"S4@fluid~n[{c}]": quantity("molar_flow", "mol/s", case["split"][c] * n)
        for c, n in feed.items()
    }
    hint |= {"S4~T": quantity("temperature", "K", case["back"]), "S4~P": pressure}
    top, bottom = ({"instance": "sep", "port": port} for port in ("top", "bottom"))
    back, product = ({"instance": name, "port": "inlet"} for name in (UNIT, "product"))
    revision["connections"] += [
        {**stream, "id": "S4", "from": top, "to": back, "initialization_hint": hint},
        {**stream, "id": "S5", "from": bottom, "to": product},
    ]
    for name in ("S4", "S5"):
        target = {"derived": "T", "version": "1.0.0", "stream": name}
        revision["specifications"].append(
            specification(f"t_{name}", target, "temperature", "K", case["back"])
        )
    return revision


def test_a51_a_recycle_of_another_composition() -> None:
    found = verified(rc1())
    at_the_state_of(found, LOOPS["RC1"])
    alone = LOOPS["RC1"]["alone"]
    assert abs(found.state()[f"{UNIT}~xi[r1]"] - alone) == pytest.approx(0.0177, abs=1e-4)
