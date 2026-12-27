"""LINE07 SL-18e (SL-18-R §8.3): the public v2-compiled route, through `solve` and `submit_job`.

From an empty project, FB-04's change set and the public `solve` end `completed`, `VERIFIED`, on
`v2_compiled` under `F6-compiled-v1` (e1, G7), and its bundle reproduces exactly (e2, G8). The
two route families refuse each other's policies before a job exists (e3, G9); a request member the
route does not apply is refused at step 3a (e4, G10); S-8's five variants end typed, none
`completed`, none with a bundle (e5, G11, the path each takes recorded in `S8_PATHS`); the
operations outside the solve path refuse FB-04 typed (e6, G12); `select_solve_route` is
`select_route` on every corpus revision (e7, G13); `solve_path` is `v2_compiled` iff the bundle is
a bundle v2 (e8, G1). DECISION F8-1-2's exit: a project policy without the v2 kinds ends typed,
naming what it lacks, never `internal_error` and never a defaulted tolerance.
"""

from __future__ import annotations

import copy
import json
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any, Final

import pytest
from f8_bundle_v2_support import gate
from t07_corpus import A02_FILES, CORPUS
from t07_jobs_support import commit
from test_opt_request import _fixture

from openflowsheet.application.authz import grant
from openflowsheet.application.errors import ApplicationError
from openflowsheet.application.job_requests import JobRequest
from openflowsheet.application.jobs.runner import record_stack
from openflowsheet.application.local import LocalApplication
from openflowsheet.application.policy_types import ReplayPolicy
from openflowsheet.application.replacement import variant_backed_models
from openflowsheet.application.revision_run import (
    NoRoute,
    Route,
    run_v2_compiled_session,
    select_route,
    select_solve_route,
)
from openflowsheet.application.transaction_types import Change, Edit
from openflowsheet.canonical import file_sha256
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1
from openflowsheet.orchestrator.policies import APPLICATION_POLICIES, route_admits
from openflowsheet.run import bundle_v2
from openflowsheet.run.bundle import ARTIFACT_DIR, MANIFEST_NAME, read_artifact
from openflowsheet.run.manifest_v2 import BUNDLE_FORMAT
from openflowsheet.verify.kind_tolerance import KIND_TOLERANCE
from openflowsheet.verify.verdict import REGISTERED_POLICY_ID, CheckPolicy

ROOT: Final = Path(__file__).resolve().parents[1]
FB04: Final = ROOT / "benchmarks/f5/fb04"
#: The five offered v1 policies (`F6-compiled-v1` is the v2-compiled route's).
V1_POLICIES: Final = tuple(sorted(set(APPLICATION_POLICIES) - {"F6-compiled-v1"}))


def _change_set() -> dict[str, Any]:
    document: dict[str, Any] = json.loads((FB04 / "changeset.json").read_text(encoding="utf-8"))
    return document


def _fb04_from(app: LocalApplication) -> str:
    change, expected, key = Change.from_change_set(_change_set())
    committed = app.commit_change(change, expected, key)
    assert committed.status == "committed", committed
    assert committed.revision_id is not None
    return committed.revision_id


@pytest.fixture(scope="module")
def project(tmp_path_factory: pytest.TempPathFactory) -> Iterator[tuple[LocalApplication, str]]:
    app = LocalApplication.create(tmp_path_factory.mktemp("sl18e") / "p", project_id="f8-sl18e")
    try:
        yield app, _fb04_from(app)
    finally:
        app.close()


@pytest.fixture(scope="module")
def public_run(project: tuple[LocalApplication, str]) -> dict[str, Any]:
    app, revision_id = project
    with gate.pinned_threads():
        result = app.solve(revision_id, "default")
    return result.as_document()


def _bundle(app: LocalApplication, job_id: str) -> Path:
    row = app.store.artifact(f"{job_id}:bundle")
    assert row is not None and row.kind == "replay_bundle"
    return app.files_root / row.relpath


def _refusal(call: Callable[[], Any]) -> dict[str, Any]:
    with pytest.raises(ApplicationError) as caught:
        call()
    document: dict[str, Any] = caught.value.error.as_document()
    return document


def _jobs(app: LocalApplication) -> list[Any]:
    return list(app.list_jobs().items)


# -- e1 (G7) -------------------------------------------------------------------------------------


def test_e1_g7_the_public_solve_of_fb04_is_verified_on_v2_compiled(
    project: tuple[LocalApplication, str], public_run: dict[str, Any], tmp_path: Path
) -> None:
    app, revision_id = project
    run = public_run
    assert (run["job_status"], run["outcome"], run["verification_status"]) == (
        "completed",
        "CONVERGED",
        "VERIFIED",
    )
    assert (run["solve_path"], run["policy_id"]) == ("v2_compiled", "F6-compiled-v1")
    bundle = _bundle(app, run["job_id"])
    manifest, _ = bundle_v2.read_manifest(bundle)
    certificate = read_artifact(bundle, "solution-certificate.json")
    check_file = file_sha256(bundle / ARTIFACT_DIR / "check-policy.json")
    assert (
        run["check_policy_sha256"]
        == manifest.check_policy_sha256
        == certificate["check_policy_sha256"]
        == check_file
    )
    assert run["structural_sha256"] == manifest.structural_sha256
    # The same document on the same stack at the same head, run directly under the admitted
    # check policy, gives the same R0 artifacts and states.
    admitted = CheckPolicy(policy_id=REGISTERED_POLICY_ID, tolerances=dict(KIND_TOLERANCE))
    assert admitted.sha256 == run["check_policy_sha256"]
    with app.store.reading() as connection:
        stored = app.store.get_revision(connection, revision_id)
    assert stored is not None
    document = stored.as_document()
    with gate.pinned_threads():
        direct = run_v2_compiled_session(
            document,
            tmp_path / "direct",
            run_id=manifest.run_id,
            store=record_stack(app.store.directory),
            policy=F6_COMPILED_V1,
            check_policy=admitted,
            policy_requested="default",
        )
    assert direct.artifact_r0_sha256 == manifest.artifact_r0_sha256
    direct_certificate = read_artifact(tmp_path / "direct", "solution-certificate.json")
    assert direct_certificate["target_state_sha256"] == certificate["target_state_sha256"]
    assert direct.artifacts["solution-state.json"] == manifest.artifacts["solution-state.json"]
    assert direct.structural_sha256 == manifest.structural_sha256


def test_e1_g7_submit_job_runs_the_same_route(project: tuple[LocalApplication, str]) -> None:
    app, revision_id = project
    request = {
        "operation": "solve",
        "idempotency_key": "e1-submit",
        "body": {"revision_id": revision_id, "policy_id": "F6-compiled-v1"},
    }
    with gate.pinned_threads():
        submitted = app.submit_job(JobRequest.from_document(request))
    job = app.get_job(submitted.job.job_id)
    assert job.status == "completed"
    result = app.get_job_result(job.job_id).as_document()["run_result"]
    assert (result["solve_path"], result["policy_id"], result["verification_status"]) == (
        "v2_compiled",
        "F6-compiled-v1",
        "VERIFIED",
    )
    stages = [
        event.progress.stage
        for event in app.list_job_events(job.job_id).items
        if event.progress is not None
    ]
    # DECISION F8-SL18e-3: `bind` is emitted; `plan` and `verify` are skipped.
    assert stages == ["resolve", "bind", "solve", "bundle"]


# -- e2 (G8) -------------------------------------------------------------------------------------


def test_e2_g8_the_public_bundle_reproduces_exactly(
    project: tuple[LocalApplication, str], public_run: dict[str, Any]
) -> None:
    app, _ = project
    with gate.pinned_threads():
        report = app.reproduce(_bundle(app, public_run["job_id"]), ReplayPolicy(rerun=True))
    assert (report.mode, report.verdict) == ("exact_replay", "MATCH"), report
    assert report.differences == ()
    assert report.bitwise_floats


# -- e3 (G9) -------------------------------------------------------------------------------------


@pytest.mark.parametrize("policy_id", V1_POLICIES)
def test_e3_g9_a_v1_policy_on_v2_compiled_is_refused_before_a_job(
    tmp_path: Path, policy_id: str
) -> None:
    with LocalApplication.create(tmp_path / "p", project_id="f8-e3") as app:
        revision_id = _fb04_from(app)
        error = _refusal(lambda: app.solve(revision_id, policy_id))
        assert error["code"] == "unsupported"
        assert error["message"] == f"policy_unsupported_on_route({policy_id},v2_compiled)"
        assert error["detail"] == {"policy_id": policy_id, "solve_path": "v2_compiled"}
        assert _jobs(app) == []


@pytest.mark.parametrize(
    ("case", "route"), [("SYN-001-nominal", "revision_eo"), (A02_FILES[0], "legacy_eo")]
)
def test_e3_g9_f6_compiled_v1_on_a_v1_route_is_refused_before_a_job(
    tmp_path: Path, case: str, route: str
) -> None:
    with LocalApplication.create(tmp_path / "p", project_id="f8-e3") as app:
        revision_id = commit(app, CORPUS[case]())
        error = _refusal(lambda: app.solve(revision_id, "F6-compiled-v1"))
        assert error["message"] == f"policy_unsupported_on_route(F6-compiled-v1,{route})"
        assert _jobs(app) == []


def test_e3_g9_f6_compiled_v1_on_revision_coupled_by_the_predicate() -> None:
    # No coupled corpus fixture is at hand; the predicate is what admission reads.
    assert not route_admits(F6_COMPILED_V1, "revision_coupled")


# -- e4 (G10) ------------------------------------------------------------------------------------

_UNBUILT: Final = (
    ("warm_start", {"warm_start": {"job_id": "job-000001"}}, "/body/warm_start"),
    ("check_tolerances", {"check_tolerances": {"temperature": 1e-9}}, "/body/check_tolerances"),
    ("max_property_calls", {"max_property_calls": 10}, "/body/max_property_calls"),
)


@pytest.mark.parametrize(("member", "extra", "pointer"), _UNBUILT)
def test_e4_g10_a_member_the_route_does_not_apply_is_refused_at_step_3a(
    project: tuple[LocalApplication, str], member: str, extra: dict[str, Any], pointer: str
) -> None:
    app, revision_id = project
    before = len(_jobs(app))
    body = {"revision_id": revision_id, "policy_id": "default", **extra}
    request = {"operation": "solve", "idempotency_key": f"e4-{member}", "body": body}
    error = _refusal(lambda: app.submit_job(JobRequest.from_document(request)))
    construct = f"{member}:v2_compiled"
    assert error == {
        "code": "unsupported",
        "message": f"construct_unavailable({construct}, unassigned)",
        "detail": {"pointer": pointer, "construct": construct, "foundation": "unassigned"},
        "retryable": False,
    }
    assert len(_jobs(app)) == before


# -- e5 (G11) ------------------------------------------------------------------------------------

#: A second component the validation context knows (s07's N2, a legacy component record).
N2_RECORD: Final = "f4c0b8ee96930d1a31e8ed1a18369bc2e465d2b0128823fd16e3c13065247fce"


def _multicomponent(document: dict[str, Any]) -> None:
    document["component_set"]["components"].append({"id": "N2", "record": N2_RECORD})
    document["materials"]["definitions"][0]["substreams"][0]["components"].append("N2")
    second = copy.deepcopy(document["specifications"][0])
    second.update(id="n_n2", target={"variable": "S1@mixed~n[N2]"}, value=1)
    document["specifications"].append(second)


def _dormant(document: dict[str, Any]) -> None:
    document["specifications"][0]["value"] = 0


def _work(document: dict[str, Any]) -> None:
    document["connections"].append(
        {
            "id": "W1",
            "kind": "energy",
            "from": {"instance": "sink", "port": "work"},
            "to": {"instance": "turbine", "port": "work"},
            "definition": "work-v1",
        }
    )


def _ntp(document: dict[str, Any]) -> None:
    for connection in document["connections"]:
        connection["definition"] = "nTP-v1"


def _expression(document: dict[str, Any]) -> None:
    document["reaction_sets"] = [
        {"id": "rs", "reactions": [], "kinetics": {"kind": "expression", "version": "1.0.0"}}
    ]


#: S-8's five variants of FB-04, the path each takes (measured at SL-18e, recorded in
#: `docs/F8_DECISIONS.md` section SL-18e) and the code the refusal carries.
S8_PATHS: Final = {
    # `_topology` refused this variant `construct_unavailable(flash:multicomponent, F5-WO2)` until
    # F5-WO2a lifted the C > 1 guard (SL18e-7); its method composes no second component now
    # (DECISION F5-WO2a-2).
    "multicomponent": (
        _multicomponent,
        "run",
        ("records_not_delegable(composed.iapws95-v1, mixed)",),
    ),
    # The `dormant` variant ended here (`policy_unsupported_on_route(F6-compiled-v1,v2_compiled)`,
    # finding F6-W4b1-F2: no `specific_enthalpy` row tolerance) until X08-R3 (ruling 4) gave the
    # registered policy that tolerance; it runs `completed` now, see
    # `test_x08r3_the_dormant_variant_is_completed_not_refused`.
    # An energy connection compiles (F6-WO7c); this one starts on a port `std.sink` has not.
    "work": (_work, "step 2", ("port_unsupported(sink, work)",)),
    "ntp": (
        _ntp,
        "step 2",
        (
            "thermal_coordinate_mismatch(nTP-v1)",
            "definition_incompatible(S1, turbine.inlet)",
            "definition_incompatible(S2, turbine.outlet)",
            "capability_missing(std.turbine, composed.iapws95-v1, conn:nTP-v1)",
        ),
    ),
    "expression": (_expression, "step 2", ("construct_unavailable(expression:rs, F6-WO3)",)),
}


def _variant(app: LocalApplication, change: Callable[[dict[str, Any]], None], name: str) -> str:
    edits = _change_set()["edits"]
    document = {edit["path"][0]: copy.deepcopy(edit["value"]) for edit in edits}
    change(document)
    committed = app.commit_change(
        Change(
            edits=tuple(Edit("set", (key,), value) for key, value in document.items()),
            new_revision_id=f"fb04-s8-{name}",
        ),
        None,
        f"s8-{name}",
    )
    assert committed.status == "committed", committed
    assert committed.revision_id is not None
    return committed.revision_id


@pytest.mark.parametrize("name", sorted(S8_PATHS))
def test_e5_g11_s8_variants_are_refused_typed_and_never_run(tmp_path: Path, name: str) -> None:
    change, path, strings = S8_PATHS[name]
    with LocalApplication.create(tmp_path / "p", project_id="f8-e5") as app:
        revision_id = _variant(app, change, name)
        if path == "step 2":
            error = _refusal(lambda: app.solve(revision_id, "default"))
            assert error["code"] == "revision_not_ready"
            errors = [
                check["message"]
                for check in error["detail"]["report"]["checks"]
                if check["result"] == "FAIL"
            ]
            for string in strings:
                assert any(string in message for message in errors), (string, errors)
            assert _jobs(app) == []
        else:
            with gate.pinned_threads():
                run = app.solve(revision_id, "default").as_document()
            assert (run["job_status"], run["solve_path"]) == ("failed", "v2_compiled")
            assert run["error"]["code"] == "unsupported"
            assert run["error"]["message"] == strings[0]
            (job,) = _jobs(app)
            assert app.store.artifact(f"{job.job_id}:bundle") is None


# -- e6 (G12) ------------------------------------------------------------------------------------


def test_e6_g12_the_other_operations_refuse_fb04_typed(
    project: tuple[LocalApplication, str],
) -> None:
    app, revision_id = project
    structure = app.inspect_structure(revision_id).as_document()["value"]
    assert structure["not_run_reason"] == (
        "the revision runs on the v2-compiled route; its structure is analysed by the compiler"
    )
    assert structure["rows"] is None
    request = {
        "operation": "optimize",
        "idempotency_key": "e6-optimize",
        "body": {"revision_id": revision_id, "request": _fixture("valid", "th_r1_minimal")},
    }
    try:
        submitted = app.submit_job(JobRequest.from_document(request))
    except ApplicationError as refused:
        # No audited NLP solver on this platform: refused at admission, typed.
        assert refused.error.code == "unsupported", refused.error
    else:
        job = app.get_job(submitted.job.job_id)
        assert job.status != "completed" or job.error is None
        assert job.error is None or job.error.code != "internal_error", job.error
    instances = copy.deepcopy(app.get_revision(revision_id).as_document()["value"]["instances"])
    instances[1]["model"] = {
        "id": sorted(variant_backed_models())[0],
        "version": "1.0.0",
        "artifact_ref": None,
    }
    replaced = app.commit_change(
        Change(edits=(Edit("set", ("instances",), instances),)), revision_id, "e6-replace"
    )
    assert replaced.status == "rejected"
    assert replaced.error is not None
    assert replaced.error.code == "model_replacement_incompatible"


# -- e7 (G13) ------------------------------------------------------------------------------------


def _routed(found: Route | NoRoute) -> tuple[str | None, str | None]:
    if isinstance(found, Route):
        return found.solve_path, found.reason
    return None, found.reason


@pytest.mark.parametrize("case", sorted(CORPUS))
def test_e7_g13_select_solve_route_is_select_route_on_the_corpus(case: str) -> None:
    document = CORPUS[case]()
    assert _routed(select_solve_route(document)) == _routed(select_route(document))


def test_e7_g13_fb04_alone_takes_v2_compiled() -> None:
    document = json.loads((FB04 / "revision.json").read_text(encoding="utf-8"))
    assert _routed(select_solve_route(document)) == ("v2_compiled", None)
    assert isinstance(select_route(document), NoRoute)


# -- e8 (G1) -------------------------------------------------------------------------------------


def test_e8_g1_v2_compiled_iff_a_bundle_v2(
    project: tuple[LocalApplication, str], public_run: dict[str, Any], tmp_path: Path
) -> None:
    app, _ = project
    manifest = json.loads((_bundle(app, public_run["job_id"]) / MANIFEST_NAME).read_bytes())
    assert public_run["solve_path"] == "v2_compiled"
    assert manifest["bundle_format"] == BUNDLE_FORMAT
    with LocalApplication.create(tmp_path / "p", project_id="f8-e8") as v1:
        revision_id = commit(v1, CORPUS["SYN-001-nominal"]())
        run = v1.solve(revision_id, "default").as_document()
        assert run["job_status"] == "completed"
        recorded = json.loads((_bundle(v1, run["job_id"]) / MANIFEST_NAME).read_bytes())
    assert run["solve_path"] == "revision_eo"
    assert "bundle_format" not in recorded


# -- DECISION F8-1-2's exit ------------------------------------------------------------------------

#: `F6-compiled-v1`'s members the v1 kind registry refuses (E-X06-11c, DECISION F8-SL18d-7).
V2_KIND_MEMBERS: Final = (
    ("residual_tolerances", "dimensionless"),  # W3-R5 (W3 rulings §18): a v2 kind too
    ("residual_tolerances", "entropy_flow"),
    ("residual_tolerances", "specific_enthalpy"),  # X08-R3: the row tolerance is a v2 kind too
    ("scales", "dimensionless"),
    ("scales", "entropy_flow"),
    ("scales", "power"),
    ("scales", "specific_enthalpy"),
)


def test_f8_1_2_a_project_policy_without_the_v2_kinds_ends_typed_naming_the_kind(
    tmp_path: Path,
) -> None:
    policy = F6_COMPILED_V1.as_document()
    policy["policy_id"] = "user.f6-without-v2-kinds"
    for member, kind in V2_KIND_MEMBERS:
        del policy[member][kind]
    assert route_admits(F6_COMPILED_V1.__class__.from_document(policy), "v2_compiled")
    with LocalApplication.create(tmp_path / "p", project_id="f8-1-2") as app:
        registered = app.register_solve_policy(policy=policy, idempotency_key="f8-1-2")
        assert registered.as_document()["status"] == "registered", registered
        revision_id = _fb04_from(app)
        with gate.pinned_threads():
            run = app.solve(revision_id, policy["policy_id"]).as_document()
        (job,) = _jobs(app)
        assert app.store.artifact(f"{job.job_id}:bundle") is None
    assert (run["job_status"], run["solve_path"]) == ("failed", "v2_compiled")
    error = run["error"]
    assert error["code"] == "unsupported"
    assert error["message"] == "policy_unsupported_on_route(user.f6-without-v2-kinds,v2_compiled)"
    assert error["detail"]["policy_id"] == "user.f6-without-v2-kinds"
    assert error["detail"]["missing"] == (
        "policy carries no scales['specific_enthalpy'] (ADR 0063 D6)"
    )


def test_sl18e_2_several_refusals_are_joined_in_order_and_audited() -> None:
    """DECISION F8-SL18e-2: a `V2RunRefusedError`'s refusals, rendered and joined by `"; "` in
    their order, are one `RunUnsupportedError` code the MSG-G3 audit reads without a miss."""
    from openflowsheet.application.revision_run import RunUnsupportedError, _refused_typed
    from openflowsheet.application.v2_compiled_run import V2RunRefusedError
    from openflowsheet.messages import audit
    from openflowsheet.registry.tokens import Coded

    refusals = [
        Coded("construct_unavailable", {"construct": "expression:rs", "foundation": "F6-WO3"}),
        Coded("construct_unavailable", {"construct": "template:u", "foundation": "F6-WO8"}),
    ]

    def refused() -> None:
        raise V2RunRefusedError(refusals)

    before = dict(audit.misses())
    with pytest.raises(RunUnsupportedError) as caught:
        _refused_typed(refused, "F6-compiled-v1")
    assert caught.value.code == (
        "construct_unavailable(expression:rs, F6-WO3); construct_unavailable(template:u, F6-WO8)"
    )
    assert caught.value.detail == {}
    assert audit.misses() == before


def test_x08r3_the_dormant_variant_is_completed_not_refused(tmp_path: Path) -> None:
    """X08-R3 (LINE07-X08 ruling 4): FB-04 with the feed dormant, once refused typed at the
    missing `specific_enthalpy` row tolerance (F6-W4b1-F2), runs `completed` on `v2_compiled`."""
    with LocalApplication.create(tmp_path / "p", project_id="f8-x08r3") as app:
        revision_id = _variant(app, _dormant, "dormant")
        with gate.pinned_threads():
            run = app.solve(revision_id, "default").as_document()
        print(f"\nX08-R3 dormant: {run['job_status']} {run['solve_path']} {run.get('error')}")
    assert (run["job_status"], run["solve_path"]) == ("completed", "v2_compiled")


def test_sl18f_1_a_dormant_feed_opens_dormant_and_reaches_the_label_rows(
    project: tuple[LocalApplication, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Sheet C4 (ADR 0065 D6; F6-W4b3a, DECISION F6-W4b3a-6): the feed's dormant point is opened
    and evaluated (labels, no flash) and the run reaches the turbine's `present` form, whose
    label row's kind the registered policy now carries a tolerance for (X08-R3, ruling 4; it
    ended `PolicyScalesError` at finding F6-W4b1-F2): the solve runs to its result."""
    from openflowsheet.application.v2_compiled_run import run_v2_compiled
    from openflowsheet.material.model import MaterialModel

    app, revision_id = project
    with app.store.reading() as connection:
        stored = app.store.get_revision(connection, revision_id)
    assert stored is not None
    document = copy.deepcopy(stored.as_document())
    _dormant(document)
    recorded: list[str] = []
    original_open, original_evaluate = MaterialModel.open, MaterialModel.evaluate

    def opened(self: Any, point: str, *args: Any, **kwargs: Any) -> Any:
        recorded.append(point)
        return original_open(self, point, *args, **kwargs)

    def evaluated(self: Any, point: str, *args: Any, **kwargs: Any) -> Any:
        recorded.append(point)
        return original_evaluate(self, point, *args, **kwargs)

    monkeypatch.setattr(MaterialModel, "open", opened)
    monkeypatch.setattr(MaterialModel, "evaluate", evaluated)
    with gate.pinned_threads():
        found = run_v2_compiled(document, record_stack(app.store.directory), F6_COMPILED_V1)
    print(f"\nX08-R3 dormant feed: {found.result.outcome}")
    assert found.result.outcome == "CONVERGED", found.result.message
    assert "feed#feed" in recorded


def test_stv2_the_stream_table_of_a_v2_job_shows_its_temperatures(
    project: tuple[LocalApplication, str],
    public_run: dict[str, Any],
    capsys: pytest.CaptureFixture[str],
) -> None:
    """ADR 0068, the amendment on v2 runs (it replaces LINE07-SL-18-R2 §12.4's refusal): the
    operation, and the CLI on the project's job and on the bundle, give the same streams."""
    from openflowsheet.application import cli

    app, _ = project
    job = public_run["job_id"]
    view = app.get_stream_table(job).value
    assert view["verification_status"] == "VERIFIED"
    outlet = pytest.approx(364.90799888540881, abs=1e-9)
    assert [s["T"] for s in view["streams"]] == [623.15, outlet]
    places = (["--project", str(app.store.directory), "--job", job], [str(_bundle(app, job))])
    for place in places:
        assert cli.main(["streams", *place]) == 0
        text = capsys.readouterr().out
        assert "364.908" in text and "VAPOR+LIQUID" in text
        assert cli.main(["streams", *place, "--format", "csv"]) == 0
        assert "364.90799" in capsys.readouterr().out


def test_stv2_http_serves_the_same_table_as_the_operation(
    project: tuple[LocalApplication, str], public_run: dict[str, Any]
) -> None:
    """The amendment's table crosses the HTTP binding unchanged, for a client with a read grant."""
    pytest.importorskip("starlette")
    pytest.importorskip("httpx")
    from starlette.testclient import TestClient

    from openflowsheet.application.bindings import http
    from openflowsheet.application.operations import OPERATIONS

    app, _ = project
    assert app.store.directory is not None
    _, token = grant(
        app.store.directory, principal_id="reader", rights=("read",), capability_id="stv2-reader"
    )
    route = OPERATIONS["get_stream_table"].http
    assert route is not None and route[0] == "GET"
    url = route[1].replace("{job_id}", public_run["job_id"])
    with TestClient(http.create_app(app), raise_server_exceptions=False) as client:
        response = client.get(url, headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200, response.text
    served = response.json()["value"]
    assert served == json.loads(json.dumps(app.get_stream_table(public_run["job_id"]).value))
    assert served["evaluator"]["phase_rule"] == "st-phase-rule-v2"


def test_sl19b_f2_a_bundle_whose_record_is_unavailable_is_inspected_with_that_reason_alone(
    tmp_path: Path, project: tuple[LocalApplication, str]
) -> None:
    """LINE07-SL-19b F-2 (slice S-6): a v2 bundle referencing a project-registered record,
    reproduced in a project without it, is `inspected_archived_results` / `NOT_RUN` with the
    reasons `[data_unavailable(<sha>)]` exactly; "no rerun was supplied" is dropped, as the v1
    path's `_inspected` drops it (`revision_replay.py`), and the writing project replays it."""
    app, revision_id = project
    with app.store.reading() as connection:
        document = app.store.get_revision(connection, revision_id).as_document()
    (component,) = document["component_set"]["components"]
    water = app.get_record(component["record"]).record
    imported = json.loads(json.dumps(water).replace("legacy.s05", "user.s05"))
    del imported["legacy"]
    (registered,) = app.register_record(record=imported).results
    sha = registered["record_sha256"]
    app.assess_rights(
        source_id="user.s05",
        record_sha256=sha,
        scope="source",
        assessment="unknown",
        basis="SL-19b F-2: the s05 water payload re-imported under a project source",
    )
    component["record"] = sha
    admitted = CheckPolicy(policy_id=REGISTERED_POLICY_ID, tolerances=dict(KIND_TOLERANCE))
    bundle = tmp_path / "bundle"
    with gate.pinned_threads():
        run_v2_compiled_session(
            document,
            bundle,
            run_id="sl19b-f2",
            store=record_stack(app.store.directory),
            policy=F6_COMPILED_V1,
            check_policy=admitted,
            policy_requested="default",
        )
    # The replay pins the threads as the run did, so the one reason is the record's (not the
    # ambient environment's thread variables, which CI sets and a local gate need not).
    with (
        gate.pinned_threads(),
        LocalApplication.create(tmp_path / "without", project_id="sl19b-without") as empty,
    ):
        report = empty.reproduce(bundle, ReplayPolicy(rerun=True))
    assert (report.mode, report.verdict) == ("inspected_archived_results", "NOT_RUN")
    assert report.reasons == (f"data_unavailable({sha})",)
    with gate.pinned_threads():
        within = app.reproduce(bundle, ReplayPolicy(rerun=True))
    assert (within.mode, within.verdict, within.differences) == ("exact_replay", "MATCH", ())


def test_sl19b_f3_the_cli_inspects_a_public_v2_bundle(
    project: tuple[LocalApplication, str],
    public_run: dict[str, Any],
    capsys: pytest.CaptureFixture[str],
) -> None:
    """LINE07-SL-19b F-3: `openflowsheet inspect` reads the public solve's v2 bundle, which
    records no `solve-events.json`, and ends 0 with its run, certificate and an empty trace
    section, not `internal_error`."""
    from openflowsheet.application import cli

    app, _ = project
    bundle = _bundle(app, public_run["job_id"])
    manifest, _ = bundle_v2.read_manifest(bundle)
    assert "solve-events.json" not in manifest.artifacts
    assert cli.main(["inspect", str(bundle)]) == 0
    captured = capsys.readouterr()
    assert f"structural sha256 {manifest.structural_sha256}" in captured.out
    assert "integrity         ok" in captured.out
    assert "=== trace  not recorded (the bundle has no solve-events.json)" in captured.out
    assert captured.err == ""
