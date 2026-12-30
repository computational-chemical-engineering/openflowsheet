"""`get_trajectory`: the stored rows of a run in time (ADR 0066 Amendment 5, E-2; TX-WO17)."""

from __future__ import annotations

import csv
import io
import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import numpy as np
import numpy.typing as npt
import pytest
import transient_support as support  # type: ignore[import-not-found]

from openflowsheet.application.cli import main
from openflowsheet.application.errors import ApplicationError
from openflowsheet.application.local import LocalApplication
from openflowsheet.application.operations import dispatch
from openflowsheet.application.projection import SIZE_CAP, bounded_size
from openflowsheet.dynamic.thinning import summary, thinned
from openflowsheet.dynamic.trajectory import TrajectoryReader, TrajectoryRow, TrajectoryWriter

LEVEL, PRESSURE = "drum~x[level]", "drum~x[p]"
NAN = float("nan")


# the thinning ------------------------------------------------------------------------------------


def table(rows: list[tuple[float, ...]]) -> npt.NDArray[np.float64]:
    return np.array(rows, dtype=np.float64)


def test_thinning_keeps_the_ends_the_extremes_and_both_rows_at_a_restart() -> None:
    values = np.sin(np.linspace(0.0, 6.0, 1000))
    given = table([(float(k), 2.0, 1.0 + k, v) for k, v in enumerate(values)])
    given[401, :3] = (400.0, 0.0, 0.0)  # a restart
    given[402, :3] = (400.5, 0.0, 0.5)  # its start step: order 0, but no restart
    kept = thinned(given, 20)
    assert len(kept.rows) == 20 and kept.rows == sorted(set(kept.rows))
    least, greatest = int(values.argmin()), int(values.argmax())
    assert {0, 999, least, greatest, 400, 401} <= set(kept.rows)
    assert (kept.restarts_left_out, kept.extremes_left_out) == (0, 0)
    assert max(np.diff(kept.rows)) < 150  # the others lie between, not at one end


@pytest.mark.parametrize(
    ("room", "restarts", "extremes"), [(2, 49, 2), (3, 49, 1), (4, 49, 0), (10, 46, 0)]
)
def test_what_does_not_fit_is_counted(room: int, restarts: int, extremes: int) -> None:
    given = table(
        [(k // 2, 0.0 if k % 2 == 0 else 1.0, NAN, (k + 3) % 7 + k / 1e3) for k in range(100)]
    )
    kept = thinned(given, room)
    assert len(kept.rows) == room and {0, 99} <= set(kept.rows)
    assert (kept.restarts_left_out, kept.extremes_left_out) == (restarts, extremes)


def test_nothing_is_left_out_of_a_table_that_fits() -> None:
    given = table([(0.0, 0.0, 0.0, 1.0), (1.0, 1.0, 1.0, 3.0), (2.0, 1.0, 2.0, 3.0)])
    assert thinned(given, 3).rows == [0, 1, 2]
    assert summary(given, 3) == {
        "first": {"t": 0.0, "value": 1.0},
        "last": {"t": 2.0, "value": 3.0},
        "least": {"t": 0.0, "value": 1.0},
        "greatest": {"t": 1.0, "value": 3.0},
    }


# the reader --------------------------------------------------------------------------------------


def test_only_the_chunks_that_are_needed_are_read() -> None:
    files: dict[str, bytes] = {}
    read: list[str] = []
    writer = TrajectoryWriter(files.__setitem__, "job", "m", ("a", "b"))
    for k in range(50):
        writer.append(TrajectoryRow(float(k), 1, np.array([k, -k], dtype=np.float64)))
        if k % 10 == 9:
            writer.close_chunk()

    def found(name: str) -> bytes | None:
        read.append(name[-5])
        return files.get(name)

    reader = TrajectoryReader(writer.manifest(True), ("a", "b"), found)
    assert reader.between(-1.0, 99.0) == (0, 50) and read == []
    assert reader.between(23.0, 23.0) == (23, 24) and set(read) == {"2"}
    assert reader.between(9.5, 9.7) == (10, 10) and set(read) == {"2"}
    read.clear()
    assert reader.table((18, 21), ["b"])[:, 3].tolist() == [-18.0, -19.0, -20.0]
    assert read == ["1", "2"]
    assert reader.table((5, 5), ["b"]).shape == (0, 4)


# the operation -----------------------------------------------------------------------------------


@pytest.fixture(scope="module")
def plant(tmp_path_factory: pytest.TempPathFactory) -> Iterator[tuple[LocalApplication, Any]]:
    """The level loop's example, run."""
    for app in support.project(tmp_path_factory.mktemp("get") / "plant"):
        asked = support.request(support.drum(app), options={"checkpoint_every": 20})
        yield app, support.submitted(app, asked)


def rows_of(app: LocalApplication, job: Any) -> tuple[list[str], list[TrajectoryRow]]:
    made = support.files(app, job)
    ids = [column["id"] for column in support.named_columns(app, job)]
    manifest = json.loads(made["trajectory/manifest.json"])
    return ids, TrajectoryReader(manifest, ids, made.get).rows()


def asked(app: LocalApplication, job: Any, **members: Any) -> dict[str, Any]:
    answer: dict[str, Any] = dispatch(app, "get_trajectory", {"job_id": job.job_id, **members})
    return answer


def refused(app: LocalApplication, **members: Any) -> Any:
    with pytest.raises(ApplicationError) as error:
        dispatch(app, "get_trajectory", members)
    return error.value.error


def test_without_variables_it_lists_them_in_pages(plant: Any) -> None:
    app, job = plant
    named = support.named_columns(app, job)
    found = asked(app, job)
    assert (found["variables"], found["next_cursor"]) == (named, None)
    assert (found["rows"], found["fields"], found["summary"]) == ([], [], None)
    assert found["complete"] is True and found["span"] == [0.0, 1800.0]
    assert {"id": LEVEL, "kind": "dimensionless", "unit": "1"} in named
    pages, cursor = [], None
    while cursor is not None or not pages:
        page = asked(app, job, max_rows=8, cursor=cursor)
        pages.append(page["variables"])
        cursor = page["next_cursor"]
    assert [len(page) for page in pages] == [8, 8, 5]
    assert sum(pages, []) == named


def test_every_row_is_a_stored_one(plant: Any) -> None:
    app, job = plant
    ids, rows = rows_of(app, job)
    at = [ids.index(LEVEL), ids.index(PRESSURE)]
    stored = [[row.t, row.order, *(float(row.x[k]) for k in at)] for row in rows]
    whole = asked(app, job, variables=[LEVEL, PRESSURE])
    assert whole["rows"] == stored and whole["thinned"] is None
    assert whole["fields"] == ["t", "order", LEVEL, PRESSURE]
    assert whole["returned"] == whole["stored"] == len(stored)
    level = [row[2] for row in stored]
    top = level.index(max(level))
    of_level, of_pressure = whole["summary"]
    assert (of_level["id"], of_pressure["id"]) == (LEVEL, PRESSURE)
    assert of_level["greatest"] == {"t": stored[top][0], "value": max(level)}
    assert of_level["last"] == {"t": 1800.0, "value": level[-1]}

    few = asked(app, job, variables=[LEVEL], max_rows=12)
    assert few["returned"] == 12 and few["stored"] == len(stored)
    assert few["thinned"] == {"restarts_left_out": 0, "extremes_left_out": 0}
    assert few["summary"] == [of_level]
    assert all(row in [one[:3] for one in stored] for row in few["rows"])
    assert [row[1] for row in few["rows"] if row[0] == 60.0][-1] == 0  # after the step
    assert sum(row[0] == 60.0 for row in few["rows"]) == 2

    paged, cursor = [], None
    while cursor is not None or not paged:
        page = asked(app, job, variables=[LEVEL], every=True, max_rows=25, cursor=cursor)
        assert (page["summary"] is None) == (cursor is not None)
        paged += page["rows"]
        cursor = page["next_cursor"]
    assert paged == [row[:3] for row in stored]


def test_the_state_at_the_end_and_an_interval_without_a_row(plant: Any) -> None:
    app, job = plant
    ids, rows = rows_of(app, job)
    end = asked(app, job)["span"][1]
    state = asked(app, job, variables=ids, t_from=end, t_to=end)
    assert state["rows"] == [[rows[-1].t, rows[-1].order, *rows[-1].x.tolist()]]
    between = asked(app, job, variables=[LEVEL], t_from=10.0, t_to=10.0)
    assert (between["rows"], between["stored"], between["summary"]) == ([], 0, None)


def test_the_refusals(plant: Any) -> None:
    app, job = plant
    one = {"job_id": job.job_id, "variables": [LEVEL]}
    error = refused(app, job_id=job.job_id, variables=[LEVEL, "drum.level"])
    assert (error.code, error.detail["pointer"]) == ("invalid_request", "/variables/1")
    assert LEVEL in error.detail["nearest"] and LEVEL in error.message
    backwards = refused(app, **one, t_from=5.0, t_to=1.0)
    assert (backwards.code, backwards.detail["pointer"]) == ("invalid_request", "/t_to")
    for wrong in ("x", "e30"):
        assert refused(app, **one, every=True, cursor=wrong).detail["pointer"] == "/cursor"
    page = asked(app, job, variables=[LEVEL], every=True, max_rows=5)["next_cursor"]
    assert refused(app, **one, cursor=page).detail["pointer"] == "/cursor"
    assert refused(app, job_id="job-999999").code == "not_found"
    with pytest.raises(ApplicationError):
        app.get_trajectory(job.job_id, max_rows=1)
    with pytest.raises(ApplicationError):
        app.get_trajectory(job.job_id, variables=LEVEL)
    table = pytest.raises(ApplicationError, app.get_stream_table, job.job_id).value.error
    assert table.code == "not_found" and "get_trajectory" in table.message
    bundle = pytest.raises(ApplicationError, app.get_artifact, f"{job.job_id}:bundle").value.error
    assert bundle.code == "not_found"


def test_a_steady_job_has_no_trajectory(tmp_path: Path) -> None:
    for app in support.project(tmp_path / "plant"):
        change = json.loads(Path("examples/stirred-tank-reactor.changeset.json").read_text())
        made = dispatch(app, "commit_change", change)
        body = {"revision_id": made["revision_id"], "policy_id": "default"}
        given = {"operation": "solve", "body": body, "idempotency_key": "s"}
        job = dispatch(app, "submit_job", given)["job"]
        support.ended(app, job["job_id"])
        error = refused(app, job_id=job["job_id"])
        assert (error.code, error.detail["output"]) == ("not_found", "trajectory_manifest")


def test_a_damaged_chunk_and_a_manifest_without_names(tmp_path: Path) -> None:
    for app in support.project(tmp_path / "plant"):
        given = support.request(support.drum(app), options={"checkpoint_every": 20})
        job = support.submitted(app, given)
        run = tmp_path / "plant" / "jobs" / job.job_id / "run" / "trajectory"
        chunk = run / "chunk-000001.bin"
        data = chunk.read_bytes()
        chunk.write_bytes(data[:-1] + bytes([data[-1] ^ 1]))
        error = refused(app, job_id=job.job_id, variables=[LEVEL])
        assert (error.code, error.detail["code"]) == ("internal_error", "trajectory_chunk_corrupt")
        assert error.detail["index"] == "1"
        assert asked(app, job, variables=[LEVEL], t_from=1500.0)["stored"] > 0  # not read there
        chunk.unlink()
        error = refused(app, job_id=job.job_id, variables=[LEVEL])
        assert error.detail["code"] == "trajectory_incomplete"

        named = run / "manifest.json"
        document = json.loads(named.read_text())
        del document["variables"]
        named.write_text(json.dumps(document))
        assert refused(app, job_id=job.job_id).code == "internal_error"  # not the registered file


def test_a_cancelled_job_has_the_rows_it_wrote_and_a_resumed_one_all(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from openflowsheet.application.jobs.run_host import JobRunHost  # noqa: PLC0415

    output, seen = JobRunHost.output, []

    def cancelling(host: Any, kind: str, name: str, data: bytes) -> str:
        made = output(host, kind, name, data)
        if kind == "run_checkpoint" and not seen:
            seen.append(asked(app, app.get_job(host.job_id), variables=[LEVEL]))
            app.cancel_job(host.job_id)
        return made

    for app in support.project(tmp_path / "plant"):
        given = support.drum(app)
        options = {"checkpoint_every": 20}
        whole = support.submitted(app, support.request(given, "whole", options=options))
        monkeypatch.setattr(JobRunHost, "output", cancelling)
        made = dispatch(app, "submit_run", support.request(given, "cut", options=options))
        job = support.ended(app, made["job_id"])
        monkeypatch.undo()
        assert job.status == "cancelled"
        running, cut = seen[0], asked(app, job, variables=[LEVEL])
        full = asked(app, whole, variables=[LEVEL])
        for part in (running, cut):
            assert part["complete"] is False and 0 < part["returned"] < full["returned"]
            assert part["rows"] == full["rows"][: part["returned"]]
        refs = [ref for ref in job.outputs if ref.kind == "run_checkpoint"]
        again = support.request(given, "on", options=options, resume_from=refs[-1].as_document())
        rest = asked(app, support.submitted(app, again), variables=[LEVEL])
        assert {**rest, "job_id": 0} == {**full, "job_id": 0}


def test_a_long_run_fits_an_answer(plant: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    """More rows than 64 KiB hold are thinned, or paged, to what fits."""
    app, job = plant
    count = 5000
    files: dict[str, bytes] = {}
    columns = {f"u{k}~x[value]": "temperature" for k in range(100)}
    writer = TrajectoryWriter(files.__setitem__, job.job_id, "m", columns)
    values = np.random.default_rng(1).normal(300.0, 10.0, (count, 100))
    for k in range(count):
        writer.append(TrajectoryRow(k / 7.0, int(k % 50 != 0), values[k]))
    writer.close_chunk()
    service = app._trajectories
    monkeypatch.setattr(service, "_manifest", lambda job: writer.manifest(True))
    monkeypatch.setattr(service, "_chunk", lambda job, name: files.get(name))
    names = list(columns)
    three = asked(app, job, variables=names[:3], max_rows=2000)
    assert 0.8 * SIZE_CAP < bounded_size(three) <= SIZE_CAP
    assert three["stored"] == count > three["returned"] > 500
    assert three["thinned"] == {"restarts_left_out": 0, "extremes_left_out": 0}
    all_of_them = asked(app, job, variables=names, max_rows=2000)
    assert bounded_size(all_of_them) <= SIZE_CAP and all_of_them["thinned"]["extremes_left_out"]
    paged, cursor = 0, None
    while cursor is not None or not paged:
        page = asked(app, job, variables=names[:3], every=True, max_rows=2000, cursor=cursor)
        assert bounded_size(page) <= SIZE_CAP
        assert page["rows"][0][2] == values[paged, 0]
        paged += page["returned"]
        cursor = page["next_cursor"]
    assert paged == count


# the command line --------------------------------------------------------------------------------


def test_the_command_line(plant: Any, capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    app, job = plant
    given = ["trajectory", "--project", str(app.store.directory), "--job", job.job_id]
    one = [*given, "--variable", LEVEL]
    assert main(given) == 0
    listed = capsys.readouterr().out
    assert f"{LEVEL}" in listed and "J/kg" in listed
    assert main([*one, "--max-rows", "10"]) == 0
    text = capsys.readouterr().out
    assert f"{LEVEL} [1]" in text and "10 of" in text and "greatest 0.543" in text
    whole = asked(app, job, variables=[LEVEL])
    assert main([*one, "--every", "--max-rows", "30", "--format", "json"]) == 0
    assert json.loads(capsys.readouterr().out) == whole
    out = tmp_path / "level.csv"
    assert main([*one, "--every", "--format", "csv", "--output", str(out)]) == 0
    head, *rows = csv.reader(io.StringIO(out.read_text()))
    assert head == ["t [s]", "order", f"{LEVEL} [1]"]
    assert [[float(cell) for cell in row] for row in rows] == whole["rows"]
    assert main([*given, "--variable", "level"]) > 1
    assert LEVEL in capsys.readouterr().err
    assert main(["trajectory", "--project", str(tmp_path / "none"), "--job", "job-000001"]) == 1
