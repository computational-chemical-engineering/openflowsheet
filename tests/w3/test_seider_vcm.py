"""W3-WO6c and W3-WO6d (`docs/derivations/W3-seider-vcm-registration.md` §14 row 6, parts 1 and
2): the Seider VCM case on the public route, its (a) assertions, A13, A17, and the grader
(`scripts/w3/vcm_grade.py`).

The committed case (`benchmarks/w3/changeset.json`, revision `revision.json`, built by
`scripts/w3/vcm_case.py`) is committed to an empty project and solved under the registered
`default` policy through the CLI's `api` operations, as `tests/x08/test_decanter.py` runs X08; the
route's run is read through a spy that returns it unchanged, and the bundle is written. One solve
for the case and one for the negative control. Each test below is one assertion of §7 on that
run's state and certificate, graded by the grader's own check (§6's tolerances), so the ledger
(W3-WO7) and these tests read the same numbers. Run with `-s` for each assertion's worst value
against its tolerance and A13's 160 rows.

- VCM.A1 to A12, A14, A15, A16 (the (a) half), A13 (Table 2.7, the (b) half) and A17 (the
  negative control: `vcm_case`'s change set with F-100's X = 0.5, a second solve): here.
- VCM.A18 (the wheel replay): the script run `scripts/slice_e2e.py --case w3-seider-vcm` (W3-WO7;
  S-1 the wheel's run graded, S-5 both bundles replayed in both directions, bitwise), whose §9 row
  goes to `evidence/W3/<commit>/ledger.jsonl`. A wheel build is out of pytest's scope: here the
  real run's grade raises with A18 not run (`A18_NOT_BUILT`, `IncompleteGradeError`), and with A18
  given by a test double (`A18_DOUBLE`, for A18 only) it completes to §8's outcome.

Q-S2-2's premise (W3-RV2 S1: no dew edge with C_active > 1 in the case) is pinned on the case's
run through `scripts/w3/q7_probe.py`'s `measure_solve`.

The unit-level tests that cite VCM ids (`test_conversion_reactor.py`, `test_w3_heaters.py`,
`test_w3s1_beta_point.py`, `test_w3_pr_states.py`, `test_w3_records.py`) check pieces at the
case's states; they are not the case run and stay. The grader's outcomes are tested on hand-made
checks at the end.
"""

from __future__ import annotations

import contextlib
import dataclasses
import io
import json
import sys
import time
from collections.abc import Mapping
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Final

import pytest
import test_w3_records as records

from openflowsheet.application import v2_compiled_run
from openflowsheet.application.cli import main
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1
from openflowsheet.run.manifest import policy_sha256

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "w3"))

import q7_probe as q7  # type: ignore[import-not-found]  # noqa: E402
import vcm_case as vc  # type: ignore[import-not-found]  # noqa: E402
import vcm_grade as vg  # type: ignore[import-not-found]  # noqa: E402

W3: Final = ROOT / "benchmarks" / "w3"
REF: Final = vg.load_reference()


def _cli(*argv: str) -> tuple[int, Any]:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = main(list(argv))
    text = out.getvalue()
    return code, (json.loads(text) if text.strip().startswith("{") else text)


def _call(project: Path, operation: str, request: Path | Mapping[str, Any]) -> tuple[int, Any]:
    if not isinstance(request, Path):
        file = project.parent / f"{operation}.json"
        file.write_text(json.dumps(request), encoding="utf-8")
        request = file
    return _cli("api", operation, "--project", str(project), "--json-file", str(request))


def _api(project: Path, operation: str, request: Path | Mapping[str, Any]) -> dict[str, Any]:
    code, document = _call(project, operation, request)
    assert code == 0, (operation, document)
    assert isinstance(document, dict)
    return document


def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _solve(
    tmp_path_factory: pytest.TempPathFactory, name: str, change_set: Path | Mapping[str, Any]
) -> SimpleNamespace:
    """`change_set` through `api commit_change` and `api solve` (`default`) in an empty project:
    the solve's exit code and document, its wall, and the route's runs (spied, returned
    unchanged, each with its policy and its wall)."""
    project = tmp_path_factory.mktemp(name) / "project"
    code, _ = _cli("project", "init", str(project), "--project-id", name)
    assert code == 0
    committed = _api(project, "commit_change", change_set)
    runs: list[tuple[Any, Any, float]] = []
    original = v2_compiled_run.run_v2_compiled

    def spy(*arguments: Any, **keywords: Any) -> Any:
        started = time.perf_counter()
        run = original(*arguments, **keywords)
        runs.append((run, arguments[2], time.perf_counter() - started))
        return run

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(v2_compiled_run, "run_v2_compiled", spy)
        started = time.perf_counter()
        request = {"revision_id": committed["revision_id"], "policy_id": "default"}
        code, solved = _call(project, "solve", request)
        wall = time.perf_counter() - started
    return SimpleNamespace(
        project=project, committed=committed, code=code, solved=solved, wall=wall, runs=runs
    )


def _observe(solve: SimpleNamespace, revision: Mapping[str, Any]) -> Any:
    """The grader's view of a solve's one run (its bundle's run evidence, the policy check)."""
    artifacts = solve.project / "jobs" / solve.solved["job_id"] / "bundle" / "artifacts"
    ((run, policy, solve_wall),) = solve.runs
    evidence = _read(artifacts / "run-evidence.json")
    capped = policy_sha256(policy) == policy_sha256(F6_COMPILED_V1)
    return vg.observe(run, evidence, solve_wall, capped, revision)


@pytest.fixture(scope="module")
def public_case(tmp_path_factory: pytest.TempPathFactory) -> SimpleNamespace:
    """The committed change set solved on the public route; the route's run, its policy, the
    bundle's documents, and the grader's view of the run ((a) checks and A13's cells)."""
    solve = _solve(tmp_path_factory, "w3-seider-vcm", W3 / "changeset.json")
    assert solve.code == 0, solve.solved
    ((run, policy, solve_wall),) = solve.runs
    observed = _observe(solve, _read(W3 / "revision.json"))
    print(f"\nW3-WO6c: api solve {solve.wall:.1f} s, run_v2_compiled {solve_wall:.1f} s")
    return SimpleNamespace(
        committed=solve.committed,
        solved=solve.solved,
        wall=solve.wall,
        run=run,
        policy=policy,
        observed=observed,
        checks={c.id: c for c in vg.grade_a(observed, REF)},
        cells=vg.book_cells(observed, REF),
    )


def negative_control_change_set() -> dict[str, Any]:
    """VCM.A17's change set: `vcm_case`'s, plus one `set` of F-100's conversion to 0.5 (§6: the
    recycle becomes 201.6 instead of 134.4 mol/s), under its own revision id."""
    revision = vc.case_revision()
    (index,) = (i for i, u in enumerate(revision["instances"]) if u["id"] == "F-100")
    change_set = vc.case_change_set()
    change_set["edits"].append(
        {
            "operation": "set",
            "path": ["instances", index, "parameters", "conversion", "value"],
            "value": 0.5,
        }
    )
    change_set["new_revision_id"] = f"{vc.REVISION_ID}-a17"
    change_set["idempotency_key"] = f"{vc.REVISION_ID}-a17-changeset-1"
    return change_set


@pytest.fixture(scope="module")
def negative_control(tmp_path_factory: pytest.TempPathFactory) -> SimpleNamespace:
    """VCM.A17: the negative-control change set solved on the same public route (a second solve)."""
    return _solve(tmp_path_factory, "w3-seider-vcm-a17", negative_control_change_set())


def _assert(public_case: SimpleNamespace, identifier: str) -> vg.Check:
    check = public_case.checks[identifier]
    print(
        f"\n{identifier}: worst {check.worst!r} ({check.detail}) against {check.tolerance!r}: "
        f"{'pass' if check.passed else 'MISS'}"
    )
    assert check.passed, check
    return check


# -- the run -----------------------------------------------------------------------------------


def test_the_case_runs_on_the_public_route(public_case: SimpleNamespace) -> None:
    """The committed revision is the change set's, the job completes CONVERGED under the
    registered `default` policy (F6-compiled-v1, no case override) and the bundle is written; the
    certificate is VERIFIED."""
    assert public_case.committed["revision_id"] == _read(W3 / "revision.json")["revision_id"]
    assert public_case.solved["job_status"] == "completed"
    assert public_case.solved["outcome"] == "CONVERGED"
    assert public_case.policy.policy_id == F6_COMPILED_V1.policy_id
    assert public_case.run.certificate.as_document()["verification_status"] == "VERIFIED"


def test_vcm_a1_component_flows(public_case: SimpleNamespace) -> None:
    """VCM.A1: the 80 component flows of streams 1-16 within 2.016e-7 mol/s; the 54 registered
    zeros are exact zeros of the run."""
    _assert(public_case, "VCM.A1")
    state = public_case.observed.state
    zeros = [
        (s, c) for s in vg.STREAMS for c in vg.IDS if REF["streams"][s - 1]["n_mol_s"][c] == "0"
    ]
    assert len(zeros) == 54
    assert all(state[f"S{s}@mixed~n[{c}]"] == 0.0 for s, c in zeros)


def test_vcm_a2_recycle_closed(public_case: SimpleNamespace) -> None:
    """VCM.A2: n_EDC at 7, 15, 16 within 2.016e-7 mol/s of 134.39773925925926; one EO solve (no
    tear residual: the declared tear is a seed), the mixer's balances certified."""
    _assert(public_case, "VCM.A2")
    checks = public_case.run.certificate.as_document()["checks"]
    mixer = [c for c in checks if c["id"].startswith("residual.mixer.mole[")]
    assert len(mixer) == 5
    assert all(c["result"] == "pass" for c in mixer)


def test_vcm_a3_totals_and_mass(public_case: SimpleNamespace) -> None:
    """VCM.A3: Σ n and Σ n M of each stream within 1e-9 relative (32 cells)."""
    _assert(public_case, "VCM.A3")


def test_vcm_a4_pressures(public_case: SimpleNamespace) -> None:
    """VCM.A4: P of each stream within 1e-9 relative; stream 4 at the mixer's first inlet's P."""
    _assert(public_case, "VCM.A4")
    state = public_case.observed.state
    assert state["S4~P"] == state["S3~P"]


def test_vcm_a5_specified_temperatures(public_case: SimpleNamespace) -> None:
    """VCM.A5: T of streams 1, 2, 3, 6, 7, 8, 9, 16 within 1e-8 relative."""
    _assert(public_case, "VCM.A5")


def test_vcm_a6_pure_saturation_points(public_case: SimpleNamespace) -> None:
    """VCM.A6: T11, T14, T15 within 1e-8 relative."""
    _assert(public_case, "VCM.A6")


def test_vcm_a7_mixture_bubble_point(public_case: SimpleNamespace) -> None:
    """VCM.A7: T12 = 366.72242697504479 K within 1e-8 relative."""
    _assert(public_case, "VCM.A7")


def test_vcm_a8_stream_13_two_phase(public_case: SimpleNamespace) -> None:
    """VCM.A8: stream 13 (valve PH flash): T within 1e-8 relative; β, x_VC, y_VC within 1e-8
    absolute (the check's worst is the largest error over its own tolerance); two phases."""
    _assert(public_case, "VCM.A8")
    assert len(public_case.observed.points["S13"].signature) == 2
    print(f"\nVCM.A8: stream 13 {dict(public_case.observed.stream13)}")


def test_vcm_a9_mixer_and_valve_temperatures(public_case: SimpleNamespace) -> None:
    """VCM.A9: T4 and T10 within 1e-8 relative; each differs from its inlet's T."""
    _assert(public_case, "VCM.A9")
    points = public_case.observed.points
    assert points["S4"].temperature - points["S3"].temperature > 0.04
    assert points["S10"].temperature - points["S9"].temperature > 0.45


def test_vcm_a10_pump(public_case: SimpleNamespace) -> None:
    """VCM.A10: T5 within 1e-8 relative and P-100's work within 1e-8 relative + τ_E."""
    _assert(public_case, "VCM.A10")


def test_vcm_a11_single_phase_streams(public_case: SimpleNamespace) -> None:
    """VCM.A11: the 15 single-phase streams (8 and 10 near a boundary) exact single-phase."""
    _assert(public_case, "VCM.A11")


def test_vcm_a12_duties(public_case: SimpleNamespace) -> None:
    """VCM.A12: E-101, V-100, E-103, E-108, T-100, T-101 duties within 1e-8 relative + τ_E."""
    _assert(public_case, "VCM.A12")


def test_vcm_a14_reaction_heat_datum_notices(public_case: SimpleNamespace) -> None:
    """VCM.A14: exactly six `reaction_heat_datum` notices in `run-evidence.json`, none in the
    certificate, no R-100 or F-100 duty compared."""
    _assert(public_case, "VCM.A14")


@pytest.mark.parametrize("ident", vg.IDS)
def test_vcm_a15_records_equal_the_registration(public_case: SimpleNamespace, ident: str) -> None:
    """VCM.A15: the records check (`test_w3_records.py`) per component, and the grader's."""
    records.test_a15_the_values_equal_the_reference_inputs_and_are_flagged_derived(ident)
    _assert(public_case, "VCM.A15")


def test_vcm_a16_start_and_budget(public_case: SimpleNamespace) -> None:
    """VCM.A16: from §8's start (the tear seed), CONVERGED under the registered policy's caps in
    one attempt within its iteration cap, inside 300 s; the ledger row carries the iterations
    and the wall."""
    check = _assert(public_case, "VCM.A16")
    observed = public_case.observed
    assert len(observed.iterations) <= F6_COMPILED_V1.max_attempts
    assert max(observed.iterations) <= F6_COMPILED_V1.max_iterations_per_attempt
    row = vg.ledger_row(
        vg.Grade("failed", "a_failed", ("VCM.A18",), ()),  # the row's outcome is not under test
        commit="0" * 40,
        iterations=sum(observed.iterations),
        wall_s=check.worst,
        notices=observed.notices,
        bundle_sha256="0" * 64,
        replay="differs",
    )
    assert (row["iterations"], row["wall_s"]) == (sum(observed.iterations), observed.wall_s)


# -- VCM.A13: Table 2.7 -------------------------------------------------------------------------

#: `predicted_b`'s quoted numbers (§7): |book − ours| at T15 and T12 (K), at vf13, and the largest
#: mass cell (lb/h, streams 7 to 10), each to the digits §7 prints.
PREDICTED_B: Final = {
    (15, "T"): (2.355, 5e-4),
    (12, "T"): (1.028, 5e-4),
    (13, "vf"): (0.0195, 5e-5),
}
PREDICTED_MASS: Final = (90.9, 5e-2)
CLASSES: Final = {"T": "T", "vf": "vf", "n_tot": "molar", "mass": "mass", "P": None}


def _class(cell: Any) -> str:
    """The cell's `predicted_b` class (component flows are `components`; P is not in it)."""
    if cell.quantity.startswith("n["):
        return "components"
    return CLASSES[cell.quantity] or "P"


def test_vcm_a13_table_2_7(public_case: SimpleNamespace) -> None:
    """VCM.A13: the 160 cells (16 streams × T, P, vf, molar total, mass, five component flows) in
    the book's units against §6 (b); the grader's `b_mismatch` equals the cells measured outside,
    and the run meets `predicted_b` (every stream inside; T15 2.355 K, T12 1.028 K, vf13 0.0195,
    mass 90.9 lb/h the largest). Every row and the worst per class are printed."""
    cells = public_case.cells
    assert len(cells) == 160
    assert len({(c.stream, c.quantity) for c in cells}) == 160
    errors = {(c.stream, c.quantity): abs(c.ours - c.book) for c in cells}
    measured = [c.row() for c in cells if not errors[c.stream, c.quantity] <= c.tol]
    for c in cells:
        print(f"\nVCM.A13 S{c.stream} {c.quantity}: book {c.book!r} ours {c.ours!r} tol {c.tol!r}")
    worst: dict[str, Any] = {}
    for c in cells:
        name = "T computed" if c.quantity == "T" and c.stream in vg.COMPUTED_T else _class(c)
        name = "vf13" if (c.stream, c.quantity) == (13, "vf") else name
        if name not in worst or errors[c.stream, c.quantity] > worst[name][0]:
            worst[name] = (errors[c.stream, c.quantity], f"S{c.stream}", c.tol)
    print(f"\nVCM.A13 worst per class (error, cell, tolerance): {worst}")
    assert vg.check_a13(cells) == measured
    predicted = {(int(p["stream"]), k): v for p in REF["predicted_b"] for k, v in p.items()}
    for c in cells:
        assert c.inside == predicted.get((c.stream, _class(c)), True), c
    assert measured == []
    for cell, (value, digits) in PREDICTED_B.items():
        assert abs(errors[cell] - value) < digits, (cell, errors[cell])
    assert worst["T computed"][1] == "S15"
    mass, digits = PREDICTED_MASS
    assert abs(worst["mass"][0] - mass) < digits, worst["mass"]


# -- VCM.A17: the negative control -------------------------------------------------------------


def test_vcm_a17_negative_control_is_failed_with_a1(negative_control: SimpleNamespace) -> None:
    """VCM.A17: F-100's X = 0.5 on the same public route is graded `failed` with A1 listed, never
    `verified` or `mismatch` (a typed refusal here would be a FINDING: the harness could not say
    no). A1's miss is the recycle's: n_F/3 = 67.2 mol/s too much EDC (201.6 against 134.4)."""
    nc = negative_control
    assert nc.code == 0, f"FINDING (A17 refused or errored): {nc.solved}"
    print(f"\nVCM.A17: {nc.solved['outcome']} {nc.solved['verification_status']}, {nc.wall:.1f} s")
    observed = _observe(nc, vc.case_revision())  # observe reads only S16's hint: unchanged
    checks = {c.id: c for c in vg.grade_a(observed, REF)}
    rows = vg.check_a13(vg.book_cells(observed, REF))
    found = vg.grade(tuple(checks.values()), b_mismatch=rows, replay=vg.A18_NOT_BUILT)
    a1 = checks["VCM.A1"]
    print(
        f"\nVCM.A17: {found.outcome} {found.reason} {found.a_failed}; A1 {a1}; {len(rows)} b rows"
    )
    assert (found.outcome, found.reason) == ("failed", "a_failed")
    assert "VCM.A1" in found.a_failed
    third = float(REF["streams"][0]["n_mol_s"]["C2H4"]) / 3
    assert not a1.passed and abs(a1.worst - third) < 1e-6 * third, a1


# -- the real run's grade ----------------------------------------------------------------------

#: A test double for VCM.A18 only (the wheel replay is `slice_e2e.py --case w3-seider-vcm`'s
#: S-5): its verdict "identical".
A18_DOUBLE: Final = "identical"


def test_the_real_run_grade_waits_for_a18(public_case: SimpleNamespace) -> None:
    """The real run: the (a) half clean, A13's rows empty; with A18 `not_yet_built(W3-WO7)` the
    grade raises (DECISION W3-WO6c-1), and with A18 doubled as identical it completes to §8's
    `verified` (reason null); A18 differing would be `failed`."""
    checks = tuple(public_case.checks.values())
    assert [c.id for c in checks if not c.passed] == []
    rows = vg.check_a13(public_case.cells)
    assert rows == []
    with pytest.raises(vg.IncompleteGradeError, match=r"A18 not_yet_built\(W3-WO7\)"):
        vg.grade(checks, b_mismatch=rows, replay=vg.A18_NOT_BUILT)
    found = vg.grade(checks, b_mismatch=rows, replay=A18_DOUBLE)
    print(f"\nthe real run with A18 doubled: {found}")
    assert found == vg.Grade("verified", None, (), ())
    assert vg.grade(checks, b_mismatch=rows, replay="differs").a_failed == ("VCM.A18",)


def test_q_s2_2_the_beta_points_and_their_c_active(public_case: SimpleNamespace) -> None:
    """W3-RV2 S1, Q-S2-2's premise: the run's βP points are exactly beta_11, beta_12, beta_14 and
    beta_15, as (β*, C_active) (1, 1), (0, 2), (1, 1) and (0, 1), so no dew edge (β* 1) has
    C_active > 1; read on the probe's code path (`q7_probe.measure_solve`, no new solve)."""
    points = q7.measure_solve(public_case.run.problem, public_case.run.result)["points"]
    found: dict[str, tuple[float, int]] = {}
    for pid, point in points.items():
        if point["form"] == "PBETA":
            name = pid.split("#")[0]
            found[name] = (point["spec_inputs"][f"{name}~x[vapor_fraction]"], point["c_active"])
    assert found == {
        "beta_11": (1.0, 1),
        "beta_12": (0.0, 2),
        "beta_14": (1.0, 1),
        "beta_15": (0.0, 1),
    }


def test_the_checks_say_no_on_a_perturbed_run(public_case: SimpleNamespace) -> None:
    """The run's view with the recycle at n_F (50 % high) and stream 13's phases swapped: A1, A2,
    A3, A8 and A11 (stream 16's point no longer holds Σ n) miss and the grade is `failed` listing
    them (part 2's A17 is the change-set control)."""
    observed = public_case.observed
    state = dict(observed.state)
    state["S16@mixed~n[EDC]"] = float(REF["streams"][0]["n_mol_s"]["C2H4"])
    swapped = {"beta": 1.0 - observed.stream13["beta"], "x_VC": observed.stream13["y_VC"]}
    perturbed = dataclasses.replace(
        observed, state=state, stream13={**observed.stream13, **swapped}
    )
    checks = vg.grade_a(perturbed, REF)
    found = vg.grade(checks, b_mismatch=[], replay="identical")
    missed = ("VCM.A1", "VCM.A2", "VCM.A3", "VCM.A8", "VCM.A11")
    assert (found.outcome, found.a_failed) == ("failed", missed)


# -- the grader on hand-made inputs ------------------------------------------------------------


def _checks(missed: tuple[str, ...] = (), skipped: tuple[str, ...] = ()) -> tuple[vg.Check, ...]:
    ids = [a for a in vg.A_IDS if a != "VCM.A18" and a not in skipped]
    return tuple(vg.Check(a, 0.0, 1.0, a not in missed, "hand-made") for a in ids)


ROW: Final = {"stream": 15, "quantity": "T", "book": 418.75, "ours": 416.4, "tol": 3.0}


def test_grader_typed_refusal_is_refused_with_its_code() -> None:
    """A typed refusal is `refused` with its code; no comparison is made (no a, no b rows)."""
    code = "construct_unavailable(std.flash, W3-WO4)"
    found = vg.grade_refusal(code)
    assert (found.outcome, found.reason, found.a_failed, found.b_mismatch) == (
        "refused",
        code,
        (),
        (),
    )
    with pytest.raises(ValueError, match="not a typed refusal"):
        vg.grade_refusal("solver_crashed")


def test_grader_an_a_miss_is_failed_listing_it() -> None:
    """An (a) miss is `failed`, listing it, whatever A13 and A18 say."""
    found = vg.grade(_checks(missed=("VCM.A1",)), b_mismatch=[ROW], replay="identical")
    assert (found.outcome, found.reason, found.a_failed) == ("failed", "a_failed", ("VCM.A1",))
    assert found.b_mismatch == ()


def test_grader_a_skipped_assertion_is_never_verified() -> None:
    """An (a) assertion not evaluated counts as missed (§10): `failed`, never `verified`."""
    found = vg.grade(_checks(skipped=("VCM.A8",)), b_mismatch=[], replay="identical")
    assert (found.outcome, found.a_failed) == ("failed", ("VCM.A8",))
    found = vg.grade(_checks(), b_mismatch=[], replay="differs")
    assert (found.outcome, found.a_failed) == ("failed", ("VCM.A18",))
    for b_mismatch, replay in (([], None), ([], vg.A18_NOT_BUILT), (None, "identical")):
        with pytest.raises(vg.IncompleteGradeError):
            vg.grade(_checks(), b_mismatch=b_mismatch, replay=replay)
    with pytest.raises(ValueError, match="not an A18 verdict"):
        vg.grade(_checks(), b_mismatch=[], replay="same")  # type: ignore[arg-type]


def test_grader_a_b_cell_out_is_mismatch_listing_it() -> None:
    """Every (a) met and one A13 cell out: `mismatch` with the §9 row; a malformed row raises."""
    found = vg.grade(_checks(), b_mismatch=[ROW], replay="identical")
    assert (found.outcome, found.reason, found.a_failed) == ("mismatch", "b_mismatch", ())
    assert found.b_mismatch == (ROW,)
    with pytest.raises(ValueError, match="b_mismatch row"):
        vg.grade(_checks(), b_mismatch=[{"stream": 15}], replay="identical")


def test_grader_all_met_and_replay_identical_is_verified() -> None:
    """Every (a) met, no A13 cell out and A18 identical: `verified`, reason null; the §9 row."""
    found = vg.grade(_checks(), b_mismatch=[], replay="identical")
    assert (found.outcome, found.reason, found.a_failed, found.b_mismatch) == (
        "verified",
        None,
        (),
        (),
    )
    row = vg.ledger_row(
        found,
        commit="0" * 40,
        iterations=2,
        wall_s=14.0,
        notices=[],
        bundle_sha256="0" * 64,
        replay="identical",
    )
    assert list(row) == [
        "case",
        "commit",
        "outcome",
        "reason",
        "iterations",
        "wall_s",
        "a_failed",
        "b_mismatch",
        "notices",
        "bundle_sha256",
        "replay",
    ]
    assert row["case"] == "w3-seider-vcm"
    assert json.loads(json.dumps(row)) == row
