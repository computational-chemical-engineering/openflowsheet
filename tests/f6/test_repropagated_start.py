"""The re-propagated start (D08-SCALE §5.1 and gates A1, A2; `application/v2_repropagation.py`).

E-F6-15's column (`scripts/f6_scaling.py`) at six stages with 6 mol/s of EDC in the liquid feed:
the hinted start needs three Newton iterations, the re-propagated one two. An iteration limit of 2
therefore fails the first solve and not the second (A1); a limit of 1 fails both, and the third,
from empty tears (A2)."""

from __future__ import annotations

import json
import sys
from collections.abc import Callable, Iterator
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts")]

import f6_scaling as scaling  # noqa: E402

from openflowsheet.application import v2_compiled_run as route  # noqa: E402
from openflowsheet.application.revision_replay import reproduce_bundle  # noqa: E402
from openflowsheet.application.revision_run import run_v2_compiled_session  # noqa: E402
from openflowsheet.application.v2_repropagation import (  # noqa: E402
    REPROPAGATED,
    RETRY,
    merged,
    repropagated,
    start_source,
)
from openflowsheet.compile.spec import DomainError  # noqa: E402
from openflowsheet.numerics.solve_record import Counters  # noqa: E402
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1  # noqa: E402
from openflowsheet.phase.contract import (  # noqa: E402
    AttemptRecord,
    ContractResult,
    NearestResult,
)
from openflowsheet.records.stack import StoreStack  # noqa: E402
from openflowsheet.verify.verdict import CheckPolicy  # noqa: E402

STAGES: Final = 6
EDC: Final = 6.0


def _policy(iterations: int) -> Any:
    return replace(F6_COMPILED_V1, max_iterations_per_attempt=iterations)


def _case(patch: pytest.MonkeyPatch) -> tuple[dict[str, Any], StoreStack]:
    """The column and the store that holds its stage template."""
    patch.setitem(scaling.FEEDS, "EDC", ("w3", 2.0, EDC))
    document, library = scaling.column(STAGES)
    return document, scaling.stack(library)


@dataclass
class _Solves:
    """Every contract solve of a run: its problem, start and result."""

    problems: list[Any]
    results: list[ContractResult]


def _recorded(patch: pytest.MonkeyPatch) -> _Solves:
    found, solve = _Solves([], []), vars(route)["solve"]

    def recorded(problem: Any, *args: Any, **kwargs: Any) -> ContractResult:
        result: ContractResult = solve(problem, *args, **kwargs)
        found.problems.append(problem)
        found.results.append(result)
        return result

    patch.setattr(route, "solve", recorded)
    return found


@dataclass
class _Session:
    directory: Path
    store: StoreStack
    run: Any
    solves: _Solves


@pytest.fixture(scope="module")
def rescued(tmp_path_factory: pytest.TempPathFactory) -> Iterator[_Session]:
    """A1's run through the public session, its bundle written."""
    directory = tmp_path_factory.mktemp("repropagated") / "bundle"
    runs: list[Any] = []
    with pytest.MonkeyPatch.context() as patch:
        document, store = _case(patch)
        solves = _recorded(patch)
        run_v2_compiled_session(
            document,
            directory,
            run_id="repropagated",
            store=store,
            policy=_policy(2),
            check_policy=CheckPolicy(),
            policy_requested=F6_COMPILED_V1.policy_id,
            on_run=runs.append,
        )
        yield _Session(directory, store, runs[0], solves)


def test_a1_the_second_start_converges_and_says_so(rescued: _Session) -> None:
    run, (first, second) = rescued.run, rescued.solves.results
    assert (first.outcome, second.outcome) == ("BUDGET_EXHAUSTED", "CONVERGED")
    assert run.result.outcome == "CONVERGED"
    assert run.certificate.verification_status == "VERIFIED"
    assert run.start_source == REPROPAGATED
    attempts = run.result.attempts
    assert [a.core_outcome for a in attempts] == ["BUDGET_EXHAUSTED", "CONVERGED"]
    assert [a.attempt for a in attempts] == [0, 1]
    assert [a.opening_source for a in attempts] == ["initializer", REPROPAGATED]
    assert [a.iterations for a in attempts] == [2, 2]
    assert run.result.x.tobytes() == second.x.tobytes()
    assert run.result.nearest.attempt == 1


def test_a1_a_converged_second_start_composes_no_third(rescued: _Session) -> None:
    """The flowsheet has tears: it would get a third start after a failed second."""
    assert rescued.solves.problems[0].discarded
    assert len(rescued.solves.problems) == 2
    assert not rescued.run.problem.refilling
    assert "empty_start_used" not in {n.code for n in rescued.run.notices}


def test_a1_every_later_read_is_the_second_problems(rescued: _Session) -> None:
    run, (failed, used) = rescued.run, rescued.solves.problems
    assert run.problem is used
    assert run.problem is not failed
    assert run.evidence.solver_model is used.model
    assert used.model is not failed.model
    assert run.evidence.row_tolerance == used.declared_tolerance


def test_the_tears_start_at_what_the_first_pass_discarded(rescued: _Session) -> None:
    failed, used = rescued.solves.problems
    tears = {f"v{k}" for k in range(2, STAGES + 1)}
    assert set(failed.discarded) == set(used.topology.seeds) == tears
    start = dict(zip(used.variable_ids, route._start(used, failed.discarded), strict=True))  # noqa: SLF001
    for tear in sorted(tears):
        layout = used.topology.layouts[tear]
        held = tuple(float(start[layout.variable_id(slot)]) for slot in layout.slots)
        assert held == failed.discarded[tear]


def test_a_run_that_used_the_second_start_replays(rescued: _Session, tmp_path: Path) -> None:
    reproduced = reproduce_bundle(
        rescued.directory,
        rerun=True,
        rerun_directory=tmp_path / "rerun",
        run_id="repropagated-again",
        store=rescued.store,
    )
    report = reproduced.report
    assert (report.mode, report.verdict) == ("exact_replay", "MATCH"), report


def _certified(run: Any) -> str:
    return json.dumps([run.artifacts, [n.code for n in run.notices]], sort_keys=True, default=str)


def test_a2_three_failures_report_the_first_unchanged(monkeypatch: pytest.MonkeyPatch) -> None:
    document, store = _case(monkeypatch)

    def run() -> Any:
        return route.run_v2_compiled(document, store, _policy(1))

    with monkeypatch.context() as patch:
        patch.setattr(route, "repropagated", lambda *_: None)
        today = run()
    solves = _recorded(monkeypatch)
    ours = run()
    assert [r.outcome for r in solves.results[:2]] == ["BUDGET_EXHAUSTED"] * 2
    # How the third one ends within its one iteration depends on the processor's rounding.
    assert [r.converged for r in solves.results] == [False] * 3
    assert ours.result is solves.results[0]
    assert ours.problem is solves.problems[0]
    assert ours.start_source == "initializer"
    assert ours.result.x.tobytes() == today.result.x.tobytes()
    assert ours.result.render() == today.result.render()
    assert (ours.result.outcome, ours.result.message) == (
        today.result.outcome,
        today.result.message,
    )
    assert ours.result.counters == today.result.counters
    assert _certified(ours) == _certified(today)
    assert solves.problems[2].refilling
    assert "empty_start_used" not in {n.code for n in ours.notices}


# -- the trigger, without a solve --

X: Final = np.array([1.0, 2.0])


def _record(attempt: int, outcome: Any, source: str = "initializer") -> AttemptRecord:
    return AttemptRecord(attempt, (), source, None, "0" * 64, outcome, 3, "terminal", "", "", {})


def _result(outcome: Any, *sources: str, counters: Counters, flags: Any) -> ContractResult:
    records = tuple(_record(k, outcome, s) for k, s in enumerate(sources))
    nearest = NearestResult(len(records) - 1, "accepted_step", X, (), 0.0)
    return ContractResult(
        outcome, X, (), records, (), str(outcome), counters, flags, nearest=nearest
    )


FIRST: Final = _result(
    "STAGNATION",
    "initializer",
    "phase_rejected_trial",
    counters=Counters(1, 2, 3, 4, 5, 6),
    flags={"refused": 1, "amount": 2},
)
SECOND: Final = _result(
    "CONVERGED",
    "initializer",
    "closure_projection",
    counters=Counters(10, 20, 30, 40, 50, 60),
    flags={"refused": 4},
)


def test_merged_renumbers_and_sums() -> None:
    found = merged(FIRST, SECOND)
    assert (found.outcome, found.message) == ("CONVERGED", "CONVERGED")
    assert [a.attempt for a in found.attempts] == [0, 1, 2, 3]
    assert [a.opening_source for a in found.attempts] == [
        "initializer",
        "phase_rejected_trial",
        REPROPAGATED,
        "closure_projection",
    ]
    assert found.attempts[:2] == FIRST.attempts
    assert found.counters == Counters(11, 22, 33, 44, 55, 66)
    assert found.flags == {"refused": 5, "amount": 2}
    assert found.nearest is not None and found.nearest.attempt == 3
    assert start_source(found) == REPROPAGATED
    assert start_source(FIRST) == start_source(SECOND) == "initializer"


TEAR: Final = {"v": (1.0, 2.0, 3.0)}


def _again(
    outcome: str = "STAGNATION",
    discarded: dict[str, tuple[float, ...]] = TEAR,
    start: Callable[..., Any] = lambda *_: X + 1.0,
    second: Callable[..., Any] = lambda *_: SECOND,
) -> tuple[Any, int]:
    """`repropagated` on stand-ins, and how many fresh compositions it made."""
    made: list[int] = []

    def composed() -> tuple[None, None]:
        made.append(1)
        return None, None

    first: Any = (X, replace(FIRST, outcome=outcome), discarded)  # type: ignore[arg-type]
    return repropagated(first, composed, start, second), len(made)


@pytest.mark.parametrize("outcome", sorted(RETRY))
def test_each_named_failure_gets_one_second_start(outcome: str) -> None:
    found, made = _again(outcome)
    assert found is not None and found[2].converged
    assert made == 1


@pytest.mark.parametrize(
    "outcome",
    [
        "CONVERGED",
        "ACTIVE_SET_CYCLING",
        "ATTEMPTS_EXHAUSTED",
        "EVALUATION_ERROR",
        "CHECKPOINT_INCOMPATIBLE",
        "SPECIFICATION_CONFLICT",
    ],
)
def test_no_other_outcome_gets_one(outcome: str) -> None:
    assert _again(outcome) == (None, 0)


def test_a_run_without_a_tear_gets_none() -> None:
    assert _again(discarded={}) == (None, 0)


def _raising(error: Exception) -> Callable[..., Any]:
    def raises(*_: Any) -> Any:
        raise error

    return raises


@pytest.mark.parametrize("error", [DomainError("x"), OverflowError("x")])
def test_a_second_start_that_fails_reports_the_first(error: Exception) -> None:
    assert _again(start=_raising(error))[0] is None
    assert _again(second=_raising(error))[0] is None
    assert _again(second=lambda *_: FIRST)[0] is None


def test_a_pass_that_moves_nothing_is_not_solved() -> None:
    unreached = _raising(AssertionError("solved"))
    assert _again(start=lambda *_: X.copy(), second=unreached)[0] is None


# --- the third start, from empty tears (X13-rulings 12) ---


def _thrice(
    second: Callable[..., Any], third: Callable[..., Any], tears: Any = TEAR
) -> tuple[Any, list[Any]]:
    """`repropagated` with the third start given: the solve of the second start is `second`, of the
    third `third`; and the tears that each pass was given."""
    given: list[Any] = []

    def passed(by: float) -> Callable[..., Any]:
        return lambda _, states: given.append(states) or X + by

    def solved(_: Any, x: Any) -> Any:
        return (second if x[0] == 2.0 else third)()

    found = repropagated((X, FIRST, tears), lambda: (None, None), passed(1.0), solved, passed(2.0))
    return found, given


FAILED: Final = replace(SECOND, outcome="STAGNATION")
NEVER_OPENED: Final = replace(FAILED, attempts=(), nearest=None)


def test_a_third_start_has_empty_tears_and_the_attempts_of_all_three() -> None:
    found, given = _thrice(lambda: FAILED, lambda: SECOND)
    assert given == [TEAR, {"v": (0.0, 2.0, 3.0)}]
    result = found[2]
    assert [a.attempt for a in result.attempts] == [0, 1, 2, 3, 4, 5]
    assert [a.opening_source for a in result.attempts].count(REPROPAGATED) == 2
    assert result.counters == Counters(21, 42, 63, 84, 105, 126)
    assert result.nearest.attempt == 5
    assert start_source(result) == REPROPAGATED


def test_a_third_start_follows_a_second_that_was_refused_or_never_opened() -> None:
    found, _ = _thrice(_raising(DomainError("x")), lambda: SECOND)
    assert len(found[2].attempts) == 4
    found, _ = _thrice(lambda: NEVER_OPENED, lambda: SECOND)
    assert [a.attempt for a in found[2].attempts] == [0, 1, 2, 3]


def test_no_third_start_after_a_converged_second_or_without_a_tear() -> None:
    unreached = _raising(AssertionError("a third solve"))
    found, given = _thrice(lambda: SECOND, unreached)
    assert found[2].converged and len(given) == 1
    assert _thrice(lambda: FAILED, unreached, {}) == (None, [{}])


@pytest.mark.parametrize("third", [_raising(DomainError("x")), lambda: FAILED])
def test_a_third_start_that_fails_reports_the_first(third: Callable[..., Any]) -> None:
    found, given = _thrice(lambda: FAILED, third)
    assert found is None and len(given) == 2


# --- the last start, from the first start's state (ADR 0065 Amendment 15) ---


BLOCKED: Final = replace(FIRST, outcome="BOUND_BLOCKED")


def _with_a_last(
    first: ContractResult = BLOCKED,
    tears: Any = TEAR,
    ends: tuple[ContractResult, ...] = (FAILED, FAILED, SECOND),
) -> tuple[Any, list[tuple[str, Any]]]:
    """`repropagated` with every start given; the problem and the state of each solve."""
    given: list[tuple[str, Any]] = []

    def solved(problem: str, x: Any) -> ContractResult:
        given.append((problem, x))
        return ends[len(given) - 1]

    found = repropagated(
        (X, first, tears),
        lambda *, last=False: ("made last", "last") if last else ("made", "fresh"),
        lambda *_: X + 1.0,
        solved,
        (lambda *_: X + 2.0) if tears else None,
    )
    return found, given


def test_a_last_start_has_the_first_ones_state_and_the_attempts_of_all() -> None:
    found, given = _with_a_last()
    assert [(problem, x.tolist()) for problem, x in given] == [
        ("fresh", [2.0, 3.0]),
        ("fresh", [3.0, 4.0]),
        ("last", [1.0, 2.0]),
    ]
    assert given[-1][1] is not X
    assert found[:2] == ("made last", "last")
    assert [a.attempt for a in found[2].attempts] == list(range(8))
    assert [a.opening_source for a in found[2].attempts].count(REPROPAGATED) == 3


def test_a_last_start_without_a_tear_follows_the_first() -> None:
    found, given = _with_a_last(tears={}, ends=(SECOND,))
    assert [problem for problem, _ in given] == ["last"]
    assert found[2].converged


@pytest.mark.parametrize("outcome", sorted(RETRY - {"BOUND_BLOCKED"}))
def test_only_a_blocked_first_solve_gets_a_last_start(outcome: Any) -> None:
    found, given = _with_a_last(replace(FIRST, outcome=outcome))
    assert found is None
    assert len(given) == 2


def test_a_last_start_comes_after_the_others_and_may_fail() -> None:
    assert len(_with_a_last(ends=(SECOND,))[1]) == 1
    assert len(_with_a_last(ends=(FAILED, SECOND))[1]) == 2
    assert _with_a_last(ends=(FAILED, FAILED, FAILED))[0] is None
