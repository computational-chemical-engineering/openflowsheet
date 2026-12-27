"""Runs of kind `transient` through `submit_run` (TX-WO6). Not collected.

The shipped registry declares the kind and its route; `offered` is one that offers both, with the
methods of `synthetic_method`. A worker process gets it from `WORKER`, a `sitecustomize` on its
path."""

from __future__ import annotations

import hashlib
import json
import sys
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any, Final

import documents  # type: ignore[import-not-found]
import pytest
from document_support import (  # type: ignore[import-not-found]
    REVISION,
    SCENARIO,
    changed,
)
from synthetic_method import COMPONENTS, _record, registry  # type: ignore[import-not-found]

import openflowsheet.registry
from openflowsheet.application.local import LocalApplication
from openflowsheet.application.operations import dispatch
from openflowsheet.application.store_records import ArtifactRow
from openflowsheet.canonical import canonical_json
from openflowsheet.revision_v2 import content_hash

KIND: Final = "transient"
OFFERED: Final = (KIND, "dae-bdf")
WORKER: Final = """import openflowsheet.registry
from synthetic_method import registry
openflowsheet.registry._process_registry = registry({offered!r})
"""


def offer(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(openflowsheet.registry, "_process_registry", registry(OFFERED))


def offer_to_workers(monkeypatch: pytest.MonkeyPatch, directory: Path) -> None:
    """Every Python process started from here on has the registry of `offer`."""
    directory.mkdir()
    (directory / "sitecustomize.py").write_text(WORKER.format(offered=OFFERED))
    path = [str(directory), *(entry for entry in sys.path if entry)]
    monkeypatch.setenv("PYTHONPATH", ":".join(path))


def project(root: Path, **members: Any) -> Iterator[LocalApplication]:
    LocalApplication.create(root, project_id="tx-wo6").close()
    with LocalApplication.open(root, **members) as app:
        yield app


def stored_scenario(app: LocalApplication, scenario: Mapping[str, Any], name: str) -> str:
    """The artifact id of `scenario`. No operation stores a document of this kind (FINDING
    TX-WO6-A), so it goes in by the store."""
    data = canonical_json(dict(scenario))
    root = app._core.files_root
    path = root / "scenarios" / f"{name}.json"
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(data)
    row = ArtifactRow(
        artifact_id=f"scenario:{name}",
        job_id=None,
        kind="dynamic_scenario",
        name=path.name,
        sha256=hashlib.sha256(data).hexdigest(),
        size_bytes=len(data),
        relpath=path.relative_to(root).as_posix(),
    )
    with app.store.writing() as connection:
        app.store.register_artifacts(connection, [row])
    return row.artifact_id


def committed(app: LocalApplication, revision: Mapping[str, Any]) -> str:
    """The id of `revision`, committed as it is but for its id's parent."""
    from t07_jobs_support import commit  # noqa: PLC0415

    name = str(revision["revision_id"])
    commit(app, dict(revision), name)
    return name


def case(app: LocalApplication, case_id: str, **scenario: Any) -> dict[str, Any]:
    """The documents of TX-4 or TX-9B, stored; `scenario` changes members of the scenario."""
    records = {c: app._core.records.project.add(_record(c))[0] for c in COMPONENTS}
    return stored(app, documents.revision(case_id, records), documents.scenario, case_id, scenario)


def stored(
    app: LocalApplication, revision: Any, scenario: Any, case_id: str, members: Mapping[str, Any]
) -> dict[str, Any]:
    name = committed(app, revision)
    with app.store.reading() as connection:
        found = app.store.get_revision(connection, name)
    assert found is not None
    held = found.as_document()
    made = {**scenario(case_id, held), "revision": content_hash(held), **members}
    given = stored_scenario(
        app, made, f"{name}-{len(app.store.artifacts_of_kind('dynamic_scenario'))}"
    )
    return {"revision": {"revision_id": name}, "dynamic_scenario": {"artifact_id": given}}


def drum(app: LocalApplication, *edits: Any, **scenario: Any) -> dict[str, Any]:
    """The documents of the steam drum with a level loop (`examples/level-loop-revision.json`)."""
    revision = changed(REVISION, list(edits))
    return stored(app, revision, lambda *_: dict(SCENARIO), "drum", scenario)


def request(given: Mapping[str, Any], key: str = "t-1", **members: Any) -> dict[str, Any]:
    kind = {"run_kind": {"id": KIND}, "policy_id": "TX-dynamic-v1"}
    return {**kind, "documents": dict(given), "idempotency_key": key, **members}


def submitted(app: LocalApplication, asked: Mapping[str, Any]) -> Any:
    """The finished job of `asked`."""
    made = dispatch(app, "submit_run", dict(asked))
    return ended(app, made["job_id"])


def ended(app: LocalApplication, job_id: str) -> Any:
    seen, ended = -1, False
    while not ended:
        found = app.wait_job(job_id, after_sequence=seen)
        ended = found.ended
        seen = max([seen, *(event.sequence for event in found.events)])
    return app.get_job(job_id)


def files(app: LocalApplication, job: Any) -> dict[str, bytes]:
    """The outputs of a job by name in its run directory."""
    head = f"{job.job_id}:run/"
    return {
        ref.artifact_id.removeprefix(head): app.artifact_bytes(ref.artifact_id)
        for event in app.list_job_events(job.job_id, limit=500).items
        if (ref := event.output) is not None
    }


def result_of(app: LocalApplication, job: Any) -> dict[str, Any]:
    document: dict[str, Any] = json.loads(files(app, job)["result.json"])
    return document
