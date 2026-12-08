"""X08-WO3a (X08 design round 5, `docs/derivations/F6-X08-round5-rulings.md` §3, §4; R-1084): on
D-S5's compiled branch F2's context knows a component by its record in the project's stack.

The project is built as X08-WO3's step 0 probe built it: `register_record` of the identity
projections of the four records of `benchmarks/x08/components.yaml` (W, H, HO and the `pr_kij`
set); the revision is §4's case (`decanter_revision()`) with `cubic.pr-v1`, HO last in
`component_set` (in no substream, no feed) and the `pr_kij` set.

- T1: without the stack the revision is INVALID with F2's `component_unknown` of each component
  and no route; with it, READY on the v2-compiled route (strict xfail: the X08-WO3a STOP, F2's
  `specification_target_unknown(q_decanter)`, `docs/F6_DECISIONS.md` `## X08-WO3a`).
- T2, T3: a W record the stack lacks, or one that is not a component record (the set's), stays
  `component_unknown(W)`.
- T4: a v2 revision `lower` accepts (H2O, N2 of `benchmarks/l01/components.yaml`, SYN-001's
  provider and convention by ADR 0050 D1) admits field by field the same with the stack as
  without: the lowered branch is not widened.
- T5: through the application service: commit, the validate operation, the solve admission and
  the job's route (strict xfail, as T1's second half).
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any, Final

import pytest
from t07_corpus import CORPUS
from test_std_decanter import decanter_revision

from openflowsheet.application.job_requests import JobRequest, SolveBody
from openflowsheet.application.jobs.runner import record_stack
from openflowsheet.application.local import LocalApplication
from openflowsheet.application.operations import dispatch
from openflowsheet.application.revision_run import Route, select_solve_route
from openflowsheet.application.validation import V2_COMPILED_MESSAGE, v2_admission, validate
from openflowsheet.models.revision_flowsheet import legacy_providers
from openflowsheet.revision_v2 import lower, parse
from openflowsheet.revision_v2.raise_v1 import raise_v1

#: The X08 records' SHAs (the legacy index's, which `register_record` reproduces).
X08: Final = {
    "W": "765dbd4e508162dc9092b6ef5900aa1356da6a6faac4e20fe568a5ef6f6ebaa2",
    "H": "6c56a69a486fa8dd1286da8d39b22541fcc90bdb014da41a410e57001e5c3989",
    "HO": "d904f1656dd3802431beb701700a1e4c5385bf3dbb5d4bdf648415c0250310b8",
    "pr_kij": "4b1ea5b21e15e47c9649db4e9332d42622289690b2e4cbb8198792c2ba34bf76",
}
#: F2's refusal without the stack, as the base 6cf34660 renders it (DECISION X08-WO3a-1).
WITHOUT: Final = (
    "component_unknown(H); component_unknown(HO); component_unknown(W); "
    "construct_unavailable(property_methods, F4)"
)
STOP: Final = (
    "X08-WO3a STOP: with the stack F2 refuses specification_target_unknown(q_decanter), a unit "
    "field target F2's variables do not render (docs/F6_DECISIONS.md ## X08-WO3a)"
)


def case_revision() -> dict[str, Any]:
    """§4's case as round 5 ruling 2 lists it: HO last, the `pr_kij` set, `cubic.pr-v1`."""
    document = decanter_revision()
    document["component_set"]["components"].append({"id": "HO", "record": X08["HO"]})
    document["component_set"]["parameter_sets"] = [X08["pr_kij"]]
    document["property_methods"]["default"] = "cubic.pr-v1"
    return document


def _projections() -> list[dict[str, Any]]:
    """The identity projections of the four X08 records, as a `record-v2-json` file holds them."""
    legacy = record_stack(None)
    return [json.loads(json.dumps(legacy.record(sha), default=dict)) for sha in X08.values()]


@pytest.fixture
def app() -> Iterator[LocalApplication]:
    with LocalApplication.in_memory() as application:
        content = json.dumps(_projections())
        out = dispatch(
            application,
            "register_record",
            {"file": {"format": "record-v2-json", "content": content}},
        )
        assert [r["record_sha256"] for r in out["results"]] == list(X08.values())
        yield application


def _message(document: dict[str, Any], records: Any) -> tuple[str, str]:
    report = validate(document, records=records)
    (check,) = report.checks
    return report.status, check.message


def test_t1_without_the_stack_component_unknown_and_no_route(app: LocalApplication) -> None:
    document = case_revision()
    assert _message(document, None) == ("INVALID", WITHOUT)
    assert not isinstance(select_solve_route(document), Route)


@pytest.mark.xfail(strict=True, reason=STOP)
def test_t1_with_the_stack_ready_on_the_compiled_route(app: LocalApplication) -> None:
    document = case_revision()
    assert _message(document, app._core.records) == ("READY_FOR_SIMULATION", V2_COMPILED_MESSAGE)
    route = select_solve_route(document, records=app._core.records)
    assert isinstance(route, Route)
    assert route.solve_path == "v2_compiled"


@pytest.mark.parametrize("sha", ["0" * 64, X08["pr_kij"]], ids=["absent", "parameter_set"])
def test_t2_t3_a_w_record_the_stack_does_not_serve_stays_unknown(
    app: LocalApplication, sha: str
) -> None:
    document = case_revision()
    (w,) = (c for c in document["component_set"]["components"] if c["id"] == "W")
    w["record"] = sha
    assert _message(document, app._core.records) == (
        "INVALID",
        "component_unknown(W); construct_unavailable(property_methods, F4)",
    )


def l01_revision() -> dict[str, Any]:
    """A v2 revision `lower` accepts: SYN-001-T06-NET02 raised with H2O, N2 of the L01 file in
    place of A, B (C's specification dropped); `raise_v1` selects ADR 0050 D1's provider and
    convention for the source (SYN-001's)."""
    document = json.loads(
        json.dumps(CORPUS["SYN-001-T06-NET02"]()).replace('"A"', '"H2O"').replace('"B"', '"N2"')
    )
    document["component_set"] = {
        "record_source": "benchmarks/l01/components.yaml",
        "components": ["H2O", "N2"],
    }
    document["specifications"] = [
        s for s in document["specifications"] if s["target"].get("component") != "C"
    ]
    return raise_v1(document, legacy_providers())


def test_t4_the_lowered_branch_is_not_widened(app: LocalApplication) -> None:
    revision = parse(l01_revision())
    lower(revision, legacy_providers())
    stack = app._core.records
    for entry in revision.document["component_set"]["components"]:
        assert stack.record(entry["record"])["record_type"] == "component"
    without, with_stack = v2_admission(revision), v2_admission(revision, stack)
    assert without.outcome == "refused"
    for field in without._fields:
        assert getattr(with_stack, field) == getattr(without, field), field


@pytest.mark.xfail(strict=True, reason=STOP)
def test_t5_through_the_application_service(app: LocalApplication) -> None:
    document = case_revision()
    edits = [
        {"operation": "set", "path": [key], "value": value}
        for key, value in document.items()
        if key not in ("revision_id", "parent_revision")
    ]
    committed = dispatch(
        app,
        "commit_change",
        {
            "edits": edits,
            "expected_revision": None,
            "new_revision_id": "x08-r1",
            "idempotency_key": "x08-1",
        },
    )
    assert committed["validation"]["status"] == "READY_FOR_SIMULATION"
    validated = dispatch(app, "validate", {"revision_id": "x08-r1", "task": "simulation"})
    assert validated["status"] == "READY_FOR_SIMULATION"
    body = SolveBody(revision_id="x08-r1")
    request = JobRequest(operation="solve", idempotency_key="x08-solve", body=body)
    caller = app._core.caller("submit_job")
    app._validation.admit(request, caller, "submit_job", request.request_sha256)
    with app._core.store.reading() as connection:
        revision = app._core.store.get_revision(connection, "x08-r1")
    assert app._jobs._resolution(revision, body)["solve_path"] == "v2_compiled"


def test_t5_plumbing_without_the_duty_specification(app: LocalApplication) -> None:
    """DECISION X08-WO3a-2: T5's service path on the case less its `q_decanter` specification
    (the STOP's one refusal), so that each project-scoped caller (§3.5) is seen to pass the
    stack while T1 and T5 wait for the design lane. Admission only: nothing is solved."""
    document = case_revision()
    document["specifications"] = [s for s in document["specifications"] if s["id"] != "q_decanter"]
    assert _message(document, None)[0] == "INVALID"
    edits = [
        {"operation": "set", "path": [key], "value": value}
        for key, value in document.items()
        if key not in ("revision_id", "parent_revision")
    ]
    committed = dispatch(
        app,
        "commit_change",
        {
            "edits": edits,
            "expected_revision": None,
            "new_revision_id": "x08-r1",
            "idempotency_key": "x08-1",
        },
    )
    assert committed["validation"]["status"] == "READY_FOR_SIMULATION"
    validated = dispatch(app, "validate", {"revision_id": "x08-r1", "task": "simulation"})
    assert validated["status"] == "READY_FOR_SIMULATION"
    body = SolveBody(revision_id="x08-r1")
    request = JobRequest(operation="solve", idempotency_key="x08-solve", body=body)
    caller = app._core.caller("submit_job")
    app._validation.admit(request, caller, "submit_job", request.request_sha256)
    with app._core.store.reading() as connection:
        revision = app._core.store.get_revision(connection, "x08-r1")
    assert app._jobs._resolution(revision, body)["solve_path"] == "v2_compiled"
