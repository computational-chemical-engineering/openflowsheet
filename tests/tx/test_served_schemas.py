"""ADR 0066 Amendment 5, E-3 (TX-WO17): `get_artifact` serves the published schemas a run in time
needs, and the example in the scenario's schema runs as it stands."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pytest
import transient_support as support  # type: ignore[import-not-found]

from openflowsheet.application.artifact_service import SERVED_SCHEMAS
from openflowsheet.application.errors import ApplicationError
from openflowsheet.application.local import LocalApplication
from openflowsheet.application.operations import dispatch
from openflowsheet.application.store import ArtifactRow
from openflowsheet.schema_check import SCHEMA_BASE, SCHEMA_DIR


def read(app: LocalApplication, name: str, **view: Any) -> dict[str, Any]:
    answer: dict[str, Any] = dispatch(
        app, "get_artifact", {"artifact_id": f"schema:{name}", **view}
    )
    return answer


def test_the_schemas_are_served_as_published_and_in_pages(tmp_path: Path) -> None:
    for app in support.project(tmp_path / "plant"):
        for name in SERVED_SCHEMAS:
            published = json.loads((SCHEMA_DIR / f"{name}.schema.json").read_bytes())
            assert read(app, name, pointer="/$id")["value"] == published["$id"]
            assert read(app, name, pointer="/title")["value"] == published["title"]
        first = read(app, "dynamic-scenario", pointer="/required", limit=3)
        assert first["next_cursor"] is not None
        with pytest.raises(ApplicationError) as error:
            read(app, "job")
        assert error.value.error.code == "not_found"
        assert "schema:dynamic-scenario" in error.value.error.message


def test_a_stored_schema_id_is_served_and_another_is_refused(tmp_path: Path) -> None:
    """A revision may be named `schema`; its replacement report has an id of the reserved form."""
    for app in support.project(tmp_path / "plant"):
        stored = "schema:model_replacement:U1"
        data = b'{"instance_id":"U1"}'
        (app.files_root / "report.json").write_bytes(data)
        row = ArtifactRow(
            artifact_id=stored,
            job_id=None,
            kind="model_replacement_report",
            name="model-replacement-U1.json",
            sha256=hashlib.sha256(data).hexdigest(),
            size_bytes=len(data),
            relpath="report.json",
        )
        with app.store.writing() as connection:
            app.store.register_artifacts(connection, [row])
        answer = dispatch(app, "get_artifact", {"artifact_id": stored})
        assert (answer["value"], answer["sha256"]) == ({"instance_id": "U1"}, row.sha256)
        with pytest.raises(ApplicationError) as error:
            dispatch(app, "get_artifact", {"artifact_id": "schema:model_replacement:U2"})
        assert error.value.error.code == "not_found"
        assert "no such schema" in error.value.error.message


def test_the_run_kind_names_the_schema_of_its_document(tmp_path: Path) -> None:
    for app in support.project(tmp_path / "plant"):
        found = dispatch(app, "list_capabilities", {"kind": "run_kind", "id_prefix": "transient"})
        (kind,) = found["items"]
        inputs = {role["role"]: role["document_kind"] for role in kind["payload"]["inputs"]}
        assert inputs["dynamic_scenario"] == f"{SCHEMA_BASE}dynamic-scenario.schema.json"
        assert inputs["revision"] is None


def test_the_example_of_the_schema_runs(tmp_path: Path) -> None:
    """It is of `examples/level-loop-revision.json`: a step of the feed, and an event that raises
    the duty when the pressure falls to 9.85 bar."""
    for app in support.project(tmp_path / "plant"):
        documents = support.drum(app)
        example = read(app, "dynamic-scenario", pointer="/examples/0", depth=12)["value"]
        documents["dynamic_scenario"] = {"document": example}
        job = support.submitted(app, support.request(documents))
        assert job.status == "completed", job
        result = dispatch(app, "get_job_result", {"job_id": job.job_id})
        assert result["verification_status"] == "VERIFIED"
        table = dispatch(
            app,
            "get_trajectory",
            {"job_id": job.job_id, "variables": ["drum~x[p]", "drum~Q[duty]"]},
        )
        pressure, duty = table["summary"]
        assert (duty["first"]["value"], duty["last"]["value"]) == (1.7e6, 1.75e6)
        restart = next(row for row in table["rows"] if row[3] == 1.75e6)
        assert restart[1] == 0 and restart[2] == pytest.approx(9.85e5, rel=1e-6)
        assert pressure["least"]["value"] < pressure["first"]["value"]
