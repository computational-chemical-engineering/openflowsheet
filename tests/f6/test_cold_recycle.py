"""The cold route on a `std.flash` with a recycle, by duty (X28F-COLD, `docs/X28F_DECISIONS.md`).

X28-F3 is repaired: a point that refuses in the contract's closure ends the solve
`EVALUATION_ERROR`, and so is a drum whose start is outside the T box (X28F-F5); the certificate of
each names its state (X28F-F4). X28-F1 is repaired: a third start, from empty tears. X28-F2 is
repaired: a first solve that is refused at its re-seed gets the last start, in which the routing of
the set that the drum holds stands (`test_held_set_routing`).

The products are those of the feed's own flash (the recycle is liquid at the drum's T and P), so a
duty above the dew point sends the whole feed, 10 mol/s, overhead.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import probe_cold_recycle as probe
import pytest
from probe_cold_recycle import FEED, cold, doc, document

from openflowsheet.application import v2_compiled_run
from openflowsheet.application.revision_replay import reproduce_bundle
from openflowsheet.application.revision_run import run_v2_compiled_session
from openflowsheet.application.v2_compiled_run import (
    V2Compilation,
    V2RunRefusedError,
    run_v2_compiled,
)
from openflowsheet.application.v2_repropagation import REPROPAGATED, start_source
from openflowsheet.compile.spec import DomainError
from openflowsheet.material.model import MaterialModel
from openflowsheet.numerics.solve_record import Counters
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1
from openflowsheet.phase.contract import ContractResult
from openflowsheet.registry.tokens import Coded
from openflowsheet.verify.verdict import CheckPolicy


def _verified(found: dict[str, Any]) -> tuple[Any, Any]:
    return found.get("outcome"), found.get("certificate")


@pytest.mark.parametrize("duty", [8.0e5, 9.0e5])
def test_f3_a_routing_refused_at_closure_is_a_typed_result(duty: float) -> None:
    """The attempt converges above the method's T box, where the routing's flash refuses."""
    run = run_v2_compiled(document(duty), doc.stack({}), F6_COMPILED_V1)
    result = run.result
    assert result.outcome == "EVALUATION_ERROR"
    assert result.message.startswith("closure: drum#drum: the spec is outside the T box")
    last = result.attempts[-1]
    assert (last.core_outcome, last.decision) == ("CONVERGED", "terminal")
    assert last.message == result.message
    assert result.nearest is not None and result.nearest.kind == "converged_attempt"
    assert run.certificate.verification_status == "FAILED"


def test_f3_any_point_refused_at_closure_is_a_typed_result(monkeypatch: Any) -> None:
    """The closure's stability test is asked before the routing: the same end."""

    def refused(self: Any, point: str, inputs: Any) -> Any:
        raise DomainError(f"{point}: refused")

    monkeypatch.setattr(MaterialModel, "stability", refused)
    found = cold(0.0)
    assert found.get("outcome") == "EVALUATION_ERROR", found
    assert found["message"].startswith("closure: ") and found["message"].endswith(": refused")


def _names_its_state(run: Any, prefix: str) -> None:
    """X28F-F4: the certificate of a state that the verifier's residual refuses names that state."""
    certificate, state = (run.artifacts[f"solution-{k}.json"] for k in ("certificate", "state"))
    (refused,) = (c for c in certificate["checks"] if c["id"] == "residual.all")
    assert (refused["result"], certificate["verification_status"]) == ("unsupported", "FAILED")
    assert certificate["target_state_sha256"] == state["state_sha256"]
    assert certificate["certificate_id"] == f"cert-v2-{prefix}"
    assert state["state_sha256"].startswith(prefix)


@pytest.mark.parametrize(
    ("duty", "message", "prefix"),
    [
        (9.0e5, "closure: drum#drum: the spec is outside the T box", "9a1b6d785b00"),
        (3.0e6, "start: drum: drum#drum: the spec is outside the T box", "63cfba1cf44a"),
    ],
)
def test_f3_the_session_writes_a_failed_run_that_replays(
    duty: float, message: str, prefix: str, tmp_path: Path
) -> None:
    """The public route's job ends with a bundle (before: refused `unsupported`) that is its own."""
    store, written, runs = doc.stack({}), tmp_path / "run", []
    written.mkdir()
    run_v2_compiled_session(
        document(duty),
        written,
        run_id="closure",
        store=store,
        policy=F6_COMPILED_V1,
        check_policy=CheckPolicy(),
        policy_requested=F6_COMPILED_V1.policy_id,
        on_run=runs.append,
    )
    (run,) = runs
    assert run.result.outcome == "EVALUATION_ERROR" and run.result.message.startswith(message)
    _names_its_state(run, prefix)
    report = reproduce_bundle(
        written,
        rerun=True,
        rerun_directory=tmp_path / "rerun",
        run_id="closure-again",
        store=store,
    ).report
    assert report.integrity.tampered == ()
    assert (report.mode, report.verdict) == ("exact_replay", "MATCH"), report


def test_f5_a_drum_that_starts_outside_the_t_box_is_a_typed_result() -> None:
    """3 MW: the start's flash refuses (before: `DomainError` out of the entry). The end is that of
    any unit's own start (DECISION W3-RV3-1): no attempt, no later start, the state so far."""
    run = run_v2_compiled(document(3.0e6), doc.stack({}), F6_COMPILED_V1)
    result = run.result
    assert (result.outcome, result.attempts, result.closure) == ("EVALUATION_ERROR", (), ())
    assert result.message.startswith("start: drum: ")
    assert run.certificate.verification_status == "FAILED"
    assert run.certificate.false_success_detected is False
    state = run.state()
    assert state["m@mixed~n[VC]"] == FEED["VC"] + 5.0  # the mixer's start, the unit before
    assert state["l@mixed~n[VC]"] == state["v@mixed~n[VC]"] == 0.0  # not reached


#: The notice of a converged result of the third start (ADR 0065 Amendment 15).
EMPTY = "empty_start_used"

#: kW and the vapour product, mol/s: part of the feed at 320 kW, all of it from the dew point on.
PRODUCTS = {320: 9.475064366807675} | dict.fromkeys((340, 360, 375, 400, 450, 500, 520, 700), 10.0)


#: kW of the duties that converge at an earlier start.
EARLIER = (320, 520, 700)


@pytest.mark.parametrize(("duty", "vapour"), PRODUCTS.items())
def test_f1_a_recycled_liquid_that_vanishes(duty: int, vapour: float) -> None:
    """The third start, from empty tears: the recycle is 0 at the answer (before: six of the nine
    duties `BOUND_BLOCKED`), and the result says so."""
    found = cold(duty * 1e3)
    assert _verified(found) == ("CONVERGED", "VERIFIED"), found
    assert found["notices"] == ([] if duty in EARLIER else [EMPTY])
    assert found["vapour"] == pytest.approx(vapour, rel=0, abs=1e-8)


def test_f1_the_products_do_not_depend_on_the_hint() -> None:
    """A start with little recycle reaches the same answer without a later start."""
    near = cold(3.75e5, recycle=0.01)
    assert _verified(near) == ("CONVERGED", "VERIFIED")
    assert near["notices"] == []
    assert near["vapour"] == pytest.approx(PRODUCTS[375], rel=0, abs=1e-8)


def _gas_document(duty: float) -> dict[str, Any]:
    """The mirror case: a gas feed at 450 K, cooled, with half of the vapour back."""
    found = document(duty)
    for link in found["connections"]:
        if link["from"]["instance"] == "drum":
            link["from"]["port"] = {"vapor": "liquid", "liquid": "vapor"}[link["from"]["port"]]
    return found


@pytest.mark.parametrize("duty", [-3.5e5, -4.0e5])
def test_f1_a_recycled_vapour_that_vanishes(duty: float, monkeypatch: Any) -> None:
    """-350 kW leaves a trace of vapour, -400 kW none."""
    monkeypatch.setattr(probe, "T_FEED", 450.0)
    run = run_v2_compiled(_gas_document(duty), doc.stack({}), F6_COMPILED_V1)
    assert (run.result.outcome, run.certificate.verification_status) == ("CONVERGED", "VERIFIED")
    assert [n.code for n in run.notices] == [EMPTY]
    state = run.state()
    liquid, purge, back = (sum(state[f"{c}@mixed~n[{i}]"] for i in FEED) for c in ("v", "b", "r"))
    assert liquid + purge == pytest.approx(sum(FEED.values()), rel=0, abs=1e-8)
    assert back == pytest.approx(purge, rel=1e-12, abs=0.0)  # the split is a half
    assert back == 0.0 if duty == -4.0e5 else 0.0 < back < 0.01


@pytest.mark.parametrize(("duty", "later"), [(3.2e5, 1), (3.75e5, 2), (7.0e5, 0)])
def test_f1_the_empty_tears_come_last(duty: float, later: int, monkeypatch: Any) -> None:
    """Control: a run that converges at its first or its second start makes no empty pass."""
    made, again = [], V2Compilation.again

    def composed(self: V2Compilation, settling: dict[str, str], **more: Any) -> Any:
        found = again(self, settling, **more)
        made.append(found[1])
        return found

    monkeypatch.setattr(V2Compilation, "again", composed)
    run = run_v2_compiled(document(duty), doc.stack({}), F6_COMPILED_V1)
    assert run.result.converged
    assert [problem.refilling for problem in made] == [False, True][:later]


def test_f1_the_last_start_alone_finds_the_vanished_liquid(monkeypatch: Any) -> None:
    """The held blockers by themselves (ADR 0065 Amendment 15), without the starts before them."""
    given = v2_compiled_run.repropagated

    def only_the_last(first: Any, composed: Any, start: Any, solved: Any, _: Any) -> Any:
        return given((*first[:2], {}), composed, start, solved)

    monkeypatch.setattr(v2_compiled_run, "repropagated", only_the_last)
    found = cold(3.75e5)
    assert _verified(found) == ("CONVERGED", "VERIFIED"), found
    assert found["notices"] == ["last_start_used"]
    assert found["vapour"] == pytest.approx(PRODUCTS[375], rel=0, abs=1e-8)


def test_f1_control_held_from_the_first_start_a_converged_run_moves(monkeypatch: Any) -> None:
    """Why the rule stands behind a gate: 320 kW converges at the second start, and with blockers
    held from the first start on it would end there."""

    def attempts() -> list[int]:
        found = run_v2_compiled(document(3.2e5), doc.stack({}), F6_COMPILED_V1).result
        assert found.converged
        return [a.iterations for a in found.attempts]

    today = attempts()
    always = property(lambda _: True, lambda *_: None)
    monkeypatch.setattr(v2_compiled_run.V2Problem, "last_start", always, raising=False)
    assert attempts() != today


@pytest.mark.parametrize("duty", [340, 360, 375, 400])
def test_f1_a_sure_flash_routes_the_last_start(duty: int, monkeypatch: Any) -> None:
    """The last start at once: it holds two phases on the way, where the flash is sure of one. The
    flash's routing stays (ADR 0065 Amendment 15), and the end is the single phase."""
    sets, given = [], v2_compiled_run._held_set_stands  # noqa: SLF001
    starts = v2_compiled_run.repropagated

    def judged(opened: Any, holds: Any, flash: Any) -> bool:
        stands = given(opened, holds, flash)
        sets.append((len(flash.phases) < len(holds), stands))
        return stands

    monkeypatch.setattr(v2_compiled_run, "_held_set_stands", judged)
    monkeypatch.setattr(
        v2_compiled_run,
        "repropagated",
        lambda first, composed, start, solved, _: starts((*first[:2], {}), composed, start, solved),
    )
    run = run_v2_compiled(document(duty * 1e3), doc.stack({}), F6_COMPILED_V1)
    assert (run.result.outcome, run.certificate.verification_status) == ("CONVERGED", "VERIFIED")
    assert run.problem.last_start and run.problem.within == {}
    assert (True, False) in sets and (True, True) not in sets


#: The limitation of a point whose number of phases is decided within the tolerance.
STABILITY = "phase_admissibility.drum#drum.stability"


def _near(run: Any) -> list[tuple[str, float]]:
    return [
        (item.detail["check"], item.detail["value"])
        for item in run.certificate.limitations
        if item.kind == "near_threshold"
    ]


def _vapour(run: Any) -> float:
    return sum(run.state()[f"v@mixed~n[{c}]"] for c in FEED)


@pytest.fixture(scope="module")
def above() -> dict[float, Any]:
    """The two duties next to the bubble point (35554.6635 W) that converge at the first start."""
    return {
        duty: run_v2_compiled(document(duty), doc.stack({}), F6_COMPILED_V1)
        for duty in (35554.6645, 35554.665)
    }


@pytest.mark.parametrize(("duty", "tm"), [(35554.6637, -6.747e-9), (35554.664, -9.585e-9)])
def test_f2_just_above_the_bubble_point(duty: float, tm: float, above: dict[float, Any]) -> None:
    """A trace of vapour, which the drum's flash leaves out within its tolerance: the amount is on
    the line through the duties above, and the certificate says that the set is near its limit."""
    run = run_v2_compiled(document(duty), doc.stack({}), F6_COMPILED_V1)
    assert (run.result.outcome, run.certificate.verification_status) == ("CONVERGED", "UNVERIFIED")
    assert [n.code for n in run.notices] == ["last_start_used"]
    assert start_source(run.result) == REPROPAGATED == run.result.attempts[0].opening_source
    (low, at_low), (high, at_high) = ((d, _vapour(found)) for d, found in above.items())
    line = at_low + (at_high - at_low) / (high - low) * (duty - low)
    assert _vapour(run) == pytest.approx(line, rel=0, abs=1e-11)
    ((check, value),) = _near(run)
    assert check == STABILITY
    assert value == pytest.approx(tm, rel=0, abs=1e-12)


def test_f2_the_duties_above_keep_their_first_start(above: dict[float, Any]) -> None:
    for run in above.values():
        assert run.result.converged and not run.problem.last_start
        assert [a.iterations for a in run.result.attempts] == [2, 0, 0]
        assert run.notices == () and _near(run) == [] and run.problem.within == {}


def test_the_last_start_judges_every_variable_that_has_a_tolerance(
    above: dict[float, Any],
) -> None:
    """K03 §5.3 (g) on the v2 route: pressures, the temperature and the heat rate too, not the
    flows only; no stream's enthalpy, which has no tolerance. Outside the last start, nothing."""
    assert above[35554.665].problem.hold_blocked is None
    problem = run_v2_compiled(document(35554.664), doc.stack({}), F6_COMPILED_V1).problem
    assert problem.last_start
    streams = ("f", "m", "v", "l", "r", "b")
    expected = {f"{s}@mixed~n[{c}]": 3.1e-8 for s in streams for c in FEED}
    expected |= {f"{s}~P": 0.01 for s in streams}
    expected |= {"gas~x[feed_t]": 1e-6, "drum~Q[duty]": 1.01e-3}
    assert problem.hold_blocked == pytest.approx(expected, rel=1e-12)


def _solves(monkeypatch: Any, last: Any = None) -> list[tuple[bool, Any]]:
    """Every solve of a run with what it raised; `last`, when given, in place of the last one."""
    made, given = [], v2_compiled_run._solved_from  # noqa: SLF001

    def solved(problem: Any, start: Any) -> Any:
        try:
            if problem.last_start and last is not None:
                found = last(problem, start)
            else:
                found = given(problem, start)
        except V2RunRefusedError as refused:
            made.append((problem.last_start, refused))
            raise
        made.append((problem.last_start, found))
        return found

    monkeypatch.setattr(v2_compiled_run, "_solved_from", solved)
    return made


def test_f2_a_last_start_that_is_refused_too_raises_the_first_refusal(monkeypatch: Any) -> None:
    """Without the rule on D9 the last start is refused as the first was."""
    monkeypatch.setattr(v2_compiled_run, "_held_set_stands", lambda *_: False)
    made = _solves(monkeypatch)
    with pytest.raises(V2RunRefusedError) as raised:
        run_v2_compiled(document(35554.664), doc.stack({}), F6_COMPILED_V1)
    assert [last for last, _ in made] == [False, True]
    assert raised.value is made[0][1] is not made[1][1]
    assert str(raised.value) == "reactivation_seed_unavailable({'connection': 'v'})"


def test_f2_a_last_start_that_fails_raises_the_first_refusal(monkeypatch: Any) -> None:
    def blocked(_: Any, start: Any) -> ContractResult:
        return ContractResult("BOUND_BLOCKED", start, (), (), (), "blocked", Counters())

    made = _solves(monkeypatch, blocked)
    with pytest.raises(V2RunRefusedError) as raised:
        run_v2_compiled(document(35554.664), doc.stack({}), F6_COMPILED_V1)
    assert [last for last, _ in made] == [False, True]
    assert raised.value is made[0][1]
    assert str(raised.value) == "reactivation_seed_unavailable({'connection': 'v'})"


@pytest.mark.parametrize(
    "codes", [("root_absent",), ("reactivation_seed_unavailable", "root_absent")]
)
def test_f2_another_refusal_gets_no_last_start(codes: tuple[str, ...], monkeypatch: Any) -> None:
    refusal, made = V2RunRefusedError([Coded(code) for code in codes]), []

    def refused(problem: Any, _: Any) -> Any:
        made.append(problem.last_start)
        raise refusal

    monkeypatch.setattr(v2_compiled_run, "_solved_from", refused)
    with pytest.raises(V2RunRefusedError) as raised:
        run_v2_compiled(document(7.0e5), doc.stack({}), F6_COMPILED_V1)
    assert raised.value is refusal and made == [False]
