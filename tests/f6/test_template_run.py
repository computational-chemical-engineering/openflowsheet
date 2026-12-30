"""E-F6-11 on the compiled route: a flowsheet with template instances runs as its flat twin.

The store lookup, the refusals at admission, the run, its bundle, certificate and replay (ADR 0065
D13; `application.v2_templates`). `template_support` holds the documents."""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path
from typing import Any, Final

import pytest

TESTS: Final = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(Path(__file__).resolve().parent), str(TESTS / "w3")]

from f8_bundle_v2_support import gate  # noqa: E402
from template_support import (  # type: ignore[import-not-found]  # noqa: E402
    Library,
    element,
    fb04,
    flat,
    instance,
    plant,
    stage,
    train,
)
from test_f8_v2_public import _bundle, _refusal  # noqa: E402
from test_w3_signals import _pid_loop  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.application.local import LocalApplication  # noqa: E402
from openflowsheet.application.policy_types import ReplayPolicy  # noqa: E402
from openflowsheet.application.revision_replay import reproduce_bundle  # noqa: E402
from openflowsheet.application.revision_run import run_v2_compiled_session  # noqa: E402
from openflowsheet.application.transaction_types import Change, Edit  # noqa: E402
from openflowsheet.application.v2_compiled_run import (  # noqa: E402
    V2CompiledRun,
    V2RunRefusedError,
    run_v2_compiled,
)
from openflowsheet.application.validation import v2_admission  # noqa: E402
from openflowsheet.compile.structure_v2 import (  # noqa: E402
    structure_document_v2,
    v2_model_version,
)
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1  # noqa: E402
from openflowsheet.records.importers.legacy import available_records  # noqa: E402
from openflowsheet.records.stack import LegacyStore, StoreStack  # noqa: E402
from openflowsheet.records.store import RecordStore  # noqa: E402
from openflowsheet.revision_v2 import RevisionV2, content_hash, parse  # noqa: E402
from openflowsheet.run.bundle import read_artifact  # noqa: E402
from openflowsheet.verify.verdict import CheckPolicy  # noqa: E402


def _stack(library: Library | None = None) -> StoreStack:
    read = None if library is None else library.read
    return StoreStack(RecordStore.in_memory(), LegacyStore(available_records), read)


def _run(document: dict[str, Any] | RevisionV2, library: Library | None = None) -> V2CompiledRun:
    with gate.pinned_threads():
        return run_v2_compiled(document, _stack(library), F6_COMPILED_V1)


def _hex(values: Any) -> list[str]:
    return [float(v).hex() for v in values]


def _numbers(run: V2CompiledRun) -> dict[str, list[str]]:
    return {"x": _hex(run.result.x), "residual": _hex(run.problem.residual(run.result.x))}


@pytest.fixture(scope="module")
def twins() -> tuple[V2CompiledRun, V2CompiledRun, Library]:
    library = Library()
    # `flat()`'s ids hold `/`, which the schema keeps to flattened documents: not parsed
    return _run(plant(library), library), _run(RevisionV2(flat())), library


# -- (3) the template run is its flat twin ---------------------------------------------------------


def test_the_solution_is_bitwise_the_flat_one(
    twins: tuple[V2CompiledRun, V2CompiledRun, Library],
) -> None:
    templated, plain, _ = twins
    assert templated.certificate.verification_status == "VERIFIED"
    assert plain.certificate.verification_status == "VERIFIED"
    assert templated.problem.variable_ids == plain.problem.variable_ids
    assert "train/S1@mixed~n[H2O]" in templated.problem.variable_ids
    assert "train/stage/turbine~W[work]" in templated.problem.variable_ids
    assert _numbers(templated) == _numbers(plain)
    points = templated.problem.compiled.points
    assert set(points) == set(plain.problem.compiled.points)
    for pid in points:
        ours, theirs = (r.problem.point_inputs(pid, r.result.x) for r in (templated, plain))
        assert _hex(ours) == _hex(theirs)
        ours, theirs = (r.problem.model.evaluate(pid, ours) for r in (templated, plain))
        assert repr(ours) == repr(theirs)
    assert templated.solution_state == plain.solution_state


def test_identity_differs_in_the_template_sources_only(
    twins: tuple[V2CompiledRun, V2CompiledRun, Library],
) -> None:
    templated, plain, library = twins
    ours, theirs = (r.problem.compiled.spec for r in (templated, plain))
    added = [s for s in ours.structure_sources if s not in theirs.structure_sources]
    assert added == [
        ("template", "train", content_hash(train(library))),
        ("template", "train/stage", content_hash(stage())),
    ]
    assert [s for s in ours.structure_sources if s not in added] == list(theirs.structure_sources)
    versions = [r.problem.backend.metadata.model_version for r in (templated, plain)]
    assert versions[0] != versions[1]
    assert versions[0].partition("@")[0] == versions[1].partition("@")[0]  # the configuration
    assert (
        templated.problem.backend.metadata.constants_sha256
        == plain.problem.backend.metadata.constants_sha256
    )
    ours, theirs = (r.artifacts["solution-certificate.json"] for r in (templated, plain))
    assert {k for k in ours if ours[k] != theirs[k]} == {"model_version"}


def test_the_run_record_names_the_authored_revision_and_replays_match(tmp_path: Path) -> None:
    library = Library()
    document = plant(library)
    with gate.pinned_threads():
        recorded = run_v2_compiled_session(
            document,
            tmp_path / "run",
            run_id="wo8",
            store=_stack(library),
            policy=F6_COMPILED_V1,
            check_policy=CheckPolicy(),
            policy_requested=F6_COMPILED_V1.policy_id,
        )
        again = reproduce_bundle(
            tmp_path / "run",
            rerun=True,
            rerun_directory=tmp_path / "rerun",
            run_id="wo8-rerun",
            store=_stack(library),
        )
        bare = reproduce_bundle(
            tmp_path / "run",
            rerun=True,
            rerun_directory=tmp_path / "bare",
            run_id="wo8-bare",
            store=_stack(),
        )
    assert recorded.verification_status == "VERIFIED"
    assert read_artifact(tmp_path / "run", "revision.json") == document
    used = {(kind, ident) for kind, ident, *_ in recorded.extensions_used}
    assert {("unit_model", f"std.{unit}") for unit in ("feed", "turbine", "sink")} <= used
    assert ("unit_model", "template") not in used
    assert again.report.verdict == "MATCH", again.report
    for name in ("solution-certificate.json", "solution-state.json"):
        ours, theirs = (tmp_path / d / "artifacts" / name for d in ("run", "rerun"))
        assert ours.read_bytes() == theirs.read_bytes()
    # a store without the template: the archive is inspected, typed, never a silent pass
    sha = document["instances"][0]["template"]["revision"]
    assert bare.report.verdict == "NOT_RUN"
    assert f"rerun_unsupported(template_unavailable({sha}))" in bare.report.reasons


def test_a_controller_loop_in_a_template_runs_as_its_flat_twin() -> None:
    """A probe, a specification sink, signal ports and a derived target, all under a prefix: the
    same x, bit for bit, as the loop outside a template, the ids prefixed."""
    library, body = Library(), _pid_loop()
    outer = copy.deepcopy(body)
    outer.update(revision_id="outer", connections=[], specifications=[])
    outer["instances"] = [instance("U", library.add(body), {}, {})]
    ours, theirs = _run(outer, library), _run(body)
    assert ours.certificate.verification_status == "VERIFIED"
    assert ours.problem.variable_ids == tuple(f"U/{v}" for v in theirs.problem.variable_ids)
    assert _hex(ours.result.x) == _hex(theirs.result.x)


# -- (2) refusals at admission and at the run ------------------------------------------------------


def test_an_unknown_revision_is_refused_at_admission_and_at_the_run() -> None:
    document = plant(Library())
    sha = document["instances"][0]["template"]["revision"]
    for stack in (_stack(Library()), _stack(), None):
        found = v2_admission(parse(document), stack)
        assert (found.outcome, found.lowered) == ("refused", None)
        assert [(c.code, dict(c.params)) for c in found.refusals] == [
            ("template_unavailable", {"revision": sha})
        ]
    with pytest.raises(V2RunRefusedError, match="template_unavailable"):
        run_v2_compiled(document, _stack(), F6_COMPILED_V1)


def test_an_exposed_port_its_unit_does_not_have_is_f2_s_refusal() -> None:
    library, body = Library(), stage()
    document = plant(library)
    slot = instance("train", library.add(body), {"outlet": "turbine.drain"}, {})
    document["instances"][0] = slot
    found = v2_admission(parse(document), _stack(library))
    refusals = [(c.code, dict(c.params)) for c in found.refusals]
    assert ("port_unsupported", {"instance": "train/turbine", "port": "drain"}) in refusals


# -- (4) a revision without a template -------------------------------------------------------------

#: FB-04 at b8b45106 (wp/F6-WO7's head): its content hash and configuration label.
FB04_CONTENT: Final = "ffa742205d6c7a731ce48b895dba28506800b8a26246c0f62edb3a0af7efde49"
FB04_LABEL: Final = "FSR2-4dc08514026c"


def test_a_revision_without_a_template_keeps_its_identity() -> None:
    """The content hash, the label and every structure source but the compiler's own hash (its
    modules were edited: DECISION F6-WO8-1) are the base's; no `template` source appears."""
    document = fb04()
    assert content_hash(document) == FB04_CONTENT
    run = _run(document)
    spec = run.problem.compiled.spec
    assert spec.label == FB04_LABEL
    sources = {(role, ident): sha for role, ident, sha in spec.structure_sources}
    assert not [key for key in sources if key[0] == "template"]
    sources["compiler", "openflowsheet.units_v2"] = BASE_COMPILER
    structure = structure_document_v2(
        spec.variable_ids,
        spec.equation_ids,
        spec.parameter_ids,
        spec.row_accumulation,
        [(role, ident, sha) for (role, ident), sha in sources.items()],
    )
    configuration = sources["configuration", ""]
    assert v2_model_version(configuration, structure) == BASE_MODEL_VERSION


BASE_COMPILER: Final = "973c1959902487087c8a8b7f13d0f258553c230274f21310eda09bc4ffef5cd8"
#: Re-pinned once at the merged F6 head (`docs/F6_DECISIONS.md` "F6-INTEG3-PIN"; old 071a7d20): the
#: merge of F4, F5 and X17 moved `composed.iapws95-v1`'s `implementation_sha256` (ba6fd3dd ->
#: eac2a284), which the `data_lock` source and each unit's (`sides[0].method_set_sha256`) carry.
#: With those four sources as before the merge the version is the old one. Re-pinned at F7-WO1
#: (`docs/F7_DECISIONS.md` "F7-WO1-PIN2"; old 8923bbc0) for the same cause: that row's set holds
#: `compiled.py` and `registry/descriptor.py`. Re-pinned at F7-WO7a (`docs/F7_DECISIONS.md`
#: "F7-WO7a-PIN"; old b3f97698): `registry/descriptor.py` again. Re-pinned at TX-MRG
#: (`docs/TX_DECISIONS.md` "TX-MRG-PIN"; old d1346d5b): `canonical.py` is in that row's set too.
BASE_MODEL_VERSION: Final = (
    "FSR2-4dc08514026c@8dca3d1afb4fef9908d471cc887ee90d00f771d83ac0bb96d9530867d6a918c2"
)


# -- the public route ------------------------------------------------------------------------------


def _commit(app: LocalApplication, document: dict[str, Any], name: str) -> str:
    members = {k: v for k, v in document.items() if k not in ("revision_id", "parent_revision")}
    with app.store.reading() as connection:
        head = app.store.head(connection)
    committed = app.commit_change(
        Change(
            edits=tuple(Edit("set", (key,), value) for key, value in members.items()),
            new_revision_id=name,
        ),
        head,
        name,
    )
    assert committed.status == "committed", committed
    assert committed.revision_id is not None
    return committed.revision_id


def test_the_public_solve_reads_templates_from_the_project(tmp_path: Path) -> None:
    library = Library()
    document = plant(library)
    with LocalApplication.create(tmp_path / "p", project_id="wo8") as app:
        error = _refusal(lambda: app.solve(_commit(app, document, "early"), "default"))
        assert error["code"] == "revision_not_ready"
        assert "template_unavailable(" in json.dumps(error)
        for index, body in enumerate(library.values()):
            _commit(app, body, f"template-{index}")
        revision_id = _commit(app, document, "plant")
        with gate.pinned_threads():
            run = app.solve(revision_id, "default").as_document()
        assert (run["outcome"], run["verification_status"]) == ("CONVERGED", "VERIFIED")
        assert run["solve_path"] == "v2_compiled"
        bundle = _bundle(app, run["job_id"])
        state = read_artifact(bundle, "solution-state.json")
        assert "train/S1@mixed~n[H2O]" in json.dumps(state)
        stored = read_artifact(bundle, "revision.json")
        assert (
            element(stored, "instances", "train")["template"]
            == (document["instances"][0]["template"])
        )
        with gate.pinned_threads():
            report = app.reproduce(bundle, ReplayPolicy(rerun=True))
        assert (report.verdict, report.differences) == ("MATCH", ()), report
