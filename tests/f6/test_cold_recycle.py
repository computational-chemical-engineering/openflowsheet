"""The cold route on a `std.flash` with a recycle, by duty (X28F-COLD, `docs/X28F_DECISIONS.md`).

X28-F3 is repaired: a point that refuses in the contract's closure ends the solve
`EVALUATION_ERROR`, and so is a drum whose start is outside the T box (X28F-F5); the certificate of
each names its state (X28F-F4). X28-F1 is repaired: a third start, from empty tears. X28-F2 is open,
with the design lane: its strict xfail holds today's outcome exactly (`KnownFailureError`); any
other wrong outcome fails, and so does the repair, until its mark is removed.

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
from openflowsheet.application.v2_compiled_run import V2Compilation, run_v2_compiled
from openflowsheet.compile.spec import DomainError
from openflowsheet.material.model import MaterialModel
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1
from openflowsheet.verify.verdict import CheckPolicy


class KnownFailureError(Exception):
    """Today's outcome of an open fault."""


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

    def only_the_last(first: Any, composed: Any, start: Any, solved: Any, _: Any, last: Any) -> Any:
        return given((*first[:2], {}), composed, start, solved, None, last)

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


@pytest.mark.xfail(
    strict=True,
    raises=KnownFailureError,
    reason="X28-F2: the re-seed's flash leaves the held set just above the bubble point",
)
def test_f2_just_above_the_bubble_point() -> None:
    """5e-4 W above the bubble point (35554.6635 W): a trace of vapour, 4.3e-8 mol/s."""
    found = cold(35554.664)
    if found.get("message") == "reactivation_seed_unavailable({'connection': 'v'})":
        raise KnownFailureError(found["message"])
    assert found.get("outcome") == "CONVERGED", found
    assert found["certificate"] != "FAILED" and 1e-8 < found["vapour"] < 1e-7
