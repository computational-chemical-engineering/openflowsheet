"""X11-WO2: the operation `fit_record` (`docs/derivations/X11-registration.md` 1.5, 7) on four
transports, over the fit core of WO1 (`tests/x11/test_x11_fit.py`).

Assertions: X11.F5 (record identity at operation level), X11.R4 and X11.R5 (the operation's
refusals), X11.E5 (one `record_sha256` on Python, HTTP, MCP and the CLI) and X11.E6 (no record,
index or registry SHA moves; the served tool list moves by the one tool, which `without_x11`
takes out; the HTTP route list moves by one route). The surface digests themselves are
`tests/test_m07a_surface_chain.py` (link c_18) and `tests/test_t08_w2_surface_digest.py`.
"""

from __future__ import annotations

import contextlib
import copy
import io
import json
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any, Final

import pytest
from t07_transport_support import (
    CliClient,
    Client,
    HttpClient,
    McpClient,
    PythonInline,
    ThreadStream,
)
from test_x11_fit import SOURCE, _base, _request, _table
from x11_schema_support import X11_OPERATIONS, without_x11

from openflowsheet.application.authz import grant
from openflowsheet.application.cli import main
from openflowsheet.application.errors import ApplicationError
from openflowsheet.application.local import LocalApplication
from openflowsheet.application.operations import OPERATIONS, dispatch
from openflowsheet.application.policy_types import Limits
from openflowsheet.canonical import canonical_json
from openflowsheet.records import fit
from openflowsheet.records.importers import legacy

REPO_ROOT: Final = Path(__file__).resolve().parents[2]
AGENT: Final = "agent-x11"
ABSENT: Final = "0" * 64
#: The served MCP tool list's size and the HTTP route count before X11 (SL-18d's list).
#: All but `fit_record`: 35 tools and 37 routes before X11, and `submit_run` since F7, `get_trajectory` since TX.
TOOLS_WITHOUT_X11: Final = 37
ROUTES_WITHOUT_X11: Final = 39


def _register(app: LocalApplication, record: dict[str, Any]) -> str:
    sha: str = dispatch(app, "register_record", {"record": record})["results"][0]["record_sha256"]
    return sha


def _fit_request(base_sha: str, **members: Any) -> dict[str, Any]:
    """The S2 request (X11 registration section 2, origin [measured], 6 decimals) on `base_sha`."""
    return {"record_sha256": base_sha, **_request(_table("s2-perturbed")), **members}


def _refusal(app: LocalApplication, request: dict[str, Any]) -> dict[str, Any]:
    with pytest.raises(ApplicationError) as refused:
        dispatch(app, "fit_record", request)
    document = refused.value.error.as_document()
    assert isinstance(document, dict)
    return document


DESCRIPTIONS: Final = (
    Path(__file__).resolve().parents[2] / "src/openflowsheet/application/bindings/descriptions"
)


@pytest.fixture
def app() -> Iterator[LocalApplication]:
    with LocalApplication.in_memory() as opened:
        yield opened


def _fit_rows(app: LocalApplication) -> list[dict[str, Any]]:
    """The audit rows of allowed `fit_record` calls (a refused call writes a refused row)."""
    return [
        row
        for row in app.store.audit_rows()
        if row["operation"] == "fit_record" and row["outcome"] == "allowed"
    ]


# -- X11.F5 ----------------------------------------------------------------------------------------


def test_x11_f5_the_same_request_twice_is_one_record_and_one_audit_row_each(
    app: LocalApplication,
) -> None:
    base = _base()
    base_sha = _register(app, base)
    request = _fit_request(base_sha)
    first = dispatch(app, "fit_record", request)
    second = dispatch(app, "fit_record", request)
    (one,), (again,) = first["results"], second["results"]
    assert one["record_sha256"] == again["record_sha256"] != base_sha
    assert (one["created"], again["created"]) == (True, False)
    assert one["findings"] == [] and again["findings"] == []
    rows = _fit_rows(app)
    assert [row["outcome"] for row in rows] == ["allowed", "allowed"]
    assert rows[0]["effect"] == rows[1]["effect"] and rows[0]["effect"].startswith("records:")
    # What is stored is the library's record for the same request (the fit core is WO1's).
    expected = fit.fit_record(app.get_record(base_sha).record, request)
    assert expected.record_sha256 == one["record_sha256"]
    assert dict(app.get_record(one["record_sha256"]).record) == dict(expected.record)


def test_x11_f5_one_changed_member_gives_a_further_distinct_record(app: LocalApplication) -> None:
    base_sha = _register(app, _base())
    before = dict(app.get_record(base_sha).record)
    request = _fit_request(base_sha)
    shas = [dispatch(app, "fit_record", request)["results"][0]["record_sha256"]]
    for changed in (
        {"rounding": None},
        {"origin": ["computed"]},
        {"source": {**SOURCE, "citation": "another citation"}},
    ):
        results = dispatch(app, "fit_record", {**request, **changed})["results"]
        assert results[0]["created"] is True, changed
        shas.append(results[0]["record_sha256"])
    assert len(set(shas)) == 4
    # The base is in the store still, unchanged, and is none of the fits.
    assert dict(app.get_record(base_sha).record) == before
    assert base_sha not in shas


# -- X11.R4, X11.R5 ----------------------------------------------------------------------------


def _parameter_set_sha() -> str:
    (found,) = [
        item["sha256"]
        for entry in legacy.committed_index()["files"]
        for item in entry["records"]
        if item["record_type"] == "parameter_set" and entry["profile"] == "s10"
    ][:1]
    assert isinstance(found, str)
    return found


def test_x11_r4_request_refusals_are_not_found_and_invalid_request(app: LocalApplication) -> None:
    base_sha = _register(app, _base())
    good = _fit_request(base_sha)
    absent = _refusal(app, {**good, "record_sha256": ABSENT})
    assert (absent["code"], absent["detail"]["pointer"]) == ("not_found", "/record_sha256")
    assert absent["detail"]["record_sha256"] == ABSENT
    cases: dict[str, tuple[dict[str, Any], str]] = {
        "a parameter_set base": ({"record_sha256": _parameter_set_sha()}, "/record_sha256"),
        "property and form that do not pair": ({"property": "vapour_pressure"}, "/form"),
        "an empty origin": ({"origin": []}, "/origin"),
        "an unknown origin": ({"origin": ["guessed"]}, "/origin"),
        "a rounding that is no decimals": ({"rounding": {"decimals": 16}}, "/rounding/decimals"),
        "a rounding member it does not define": (
            {"rounding": {"decimals": 6, "mode": "half_up"}},
            "/rounding/mode",
        ),
    }
    for label, (members, pointer) in cases.items():
        refused = _refusal(app, {**good, **members})
        assert (refused["code"], refused["detail"]["pointer"]) == ("invalid_request", pointer), (
            label
        )
    # A source id the base holds with a different entry (the base's own source "base").
    held = {**good, "source": {"id": "base", "version": "2", "citation": "a different entry"}}
    refused = _refusal(app, held)
    assert (refused["code"], refused["detail"]["pointer"]) == ("invalid_request", "/source/id")
    assert _fit_rows(app) == []  # nothing fitted, no allowed row


def test_x11_r4_a_table_that_is_not_a_table_is_a_catalogue_refusal(app: LocalApplication) -> None:
    base_sha = _register(app, _base())
    table = copy.deepcopy(_table("s2-perturbed"))
    table["points"][2][1] = 0
    refused = _refusal(app, _fit_request(base_sha, table=table))
    assert refused["code"] == "invalid_request"
    assert refused["detail"]["reason"] == "fit_table_invalid"
    assert refused["detail"]["pointer"] == "/table/points/2/1"
    other = _refusal(
        app, _fit_request(base_sha, form="ln_psat_abcd_theta", property="vapour_pressure")
    )
    assert other["detail"]["reason"] == "fit_form_unsupported"


@pytest.mark.parametrize(
    "points",
    [
        [[200.0 + 100.0 * k, 1e200 * (30.0 + k)] for k in range(6)],
        [[1e-300 * (200.0 + 100.0 * k), 30.0 + k] for k in range(6)],
    ],
    ids=["c_p 1e200", "T 1e-300"],
)
def test_x11_s1_a_fit_that_overflows_is_refused_not_a_crash(
    app: LocalApplication, points: list[list[float]]
) -> None:
    base_sha = _register(app, _base())
    table = {**_table("s2-perturbed"), "points": points}
    refused = _refusal(app, _fit_request(base_sha, table=table, rounding=None))
    assert refused["code"] == "invalid_request"
    assert refused["detail"]["reason"] == "fit_table_invalid"
    assert refused["detail"]["pointer"] == "/table/points"
    assert _fit_rows(app) == []


def test_x11_m1_the_description_example_is_accepted(app: LocalApplication) -> None:
    """The example table of `fit_record.md` (review M1) is the table `dispatch` accepts."""
    text = (DESCRIPTIONS / "fit_record.md").read_text(encoding="utf-8")
    variable = {"name": "T", "kind": "temperature", "unit": "K"}
    result = {"kind": "molar_heat_capacity", "unit": "J/(mol K)"}
    assert json.dumps(variable) in text and json.dumps(result) in text
    assert '"table_format": "openflowsheet-fit-table-v1"' in text
    table = {**_table("s2-perturbed"), "variable": variable, "result": result}
    base_sha = _register(app, _base())
    done = dispatch(app, "fit_record", _fit_request(base_sha, table=table))
    assert done["results"][0]["created"] is True


def test_x11_r4_a_read_only_principal_is_forbidden(tmp_path: Path) -> None:
    pytest.importorskip("httpx")
    project = tmp_path / "project"
    LocalApplication.create(project).close()
    with LocalApplication.open(project) as owner:
        base_sha = _register(owner, _base())
    _, token = grant(
        project,
        principal_id=AGENT,
        rights=("read",),
        limits=Limits(default_wall_time_s=60.0, max_wall_time_s=60.0, max_active_jobs=1),
        capability_id="cap-x11-read",
    )
    client = HttpClient(project, token)
    try:
        error, document = client.call("fit_record", _fit_request(base_sha))
    finally:
        client.close()
    assert error and document["code"] == "forbidden"
    with LocalApplication.open(project) as owner:
        assert _fit_rows(owner) == []


def test_x11_r5_a_legacy_base_is_reserved_and_nothing_is_stored(app: LocalApplication) -> None:
    (ethylene,) = [
        item["sha256"]
        for entry in legacy.committed_index()["files"]
        if entry["profile"] == "s07"
        for item in entry["records"]
        if item["id"] == "Ethylene"
    ]
    refused = _refusal(app, _fit_request(ethylene))
    assert (refused["code"], refused["detail"]["reason"]) == (
        "invalid_request",
        "reserved_namespace",
    )
    assert refused["detail"]["refusal"] == {
        "code": "reserved_namespace",
        "params": {"namespace": "legacy"},
    }
    # A request source id in the reserved namespace goes to the service's `forged` check.
    base_sha = _register(app, _base())
    forged = _refusal(app, _fit_request(base_sha, source={**SOURCE, "id": "legacy.mine"}))
    assert forged["detail"]["reason"] == "reserved_namespace"
    assert forged["detail"]["pointer"] == "/source/id"
    assert len(app.search_records(key="X11BASE").items) == 1  # the base only: no fit stored
    assert _fit_rows(app) == []


# -- X11.E5 --------------------------------------------------------------------------------


def test_x11_e5_one_record_sha_on_python_http_mcp_and_the_cli(tmp_path: Path) -> None:
    pytest.importorskip("mcp")
    pytest.importorskip("httpx")
    projects = {name: tmp_path / name for name in ("python", "cli", "http", "mcp")}
    for project in projects.values():
        LocalApplication.create(project).close()
    granted = {
        name: grant(
            projects[name],
            principal_id=AGENT,
            rights=("read", "draft"),
            limits=Limits(default_wall_time_s=60.0, max_wall_time_s=60.0, max_active_jobs=1),
            capability_id="cap-x11",
        )
        for name in ("http", "mcp")
    }
    out, err = ThreadStream(sys.stdout), ThreadStream(sys.stderr)
    found: dict[str, Any] = {}
    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.setattr(sys, "stdout", out)
        monkeypatch.setattr(sys, "stderr", err)
        clients: dict[str, Client] = {
            "python": PythonInline(projects["python"]),
            "cli": CliClient(projects["cli"], tmp_path / "raw.bin", out, err),
            "http": HttpClient(projects["http"], granted["http"][1]),
            "mcp": McpClient(projects["mcp"], granted["mcp"][0]),
        }
        try:
            for transport, client in clients.items():
                error, registered = client.call("register_record", {"record": _base()})
                assert not error, registered
                base_sha = registered["results"][0]["record_sha256"]
                error, fitted = client.call("fit_record", _fit_request(base_sha))
                assert not error, fitted
                found[transport] = fitted
        finally:
            for client in clients.values():
                client.close()
    assert {canonical_json(document) for document in found.values()} == {
        canonical_json(found["python"])
    }
    (result,) = found["python"]["results"]
    assert result["created"] is True and len(result["record_sha256"]) == 64


@contextlib.contextmanager
def _captured() -> Iterator[io.StringIO]:
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        yield out


def test_x11_e5_the_cli_convenience_prints_the_operations_document(tmp_path: Path) -> None:
    project = tmp_path / "project"
    LocalApplication.create(project).close()
    with LocalApplication.open(project) as owner:
        base_sha = _register(owner, _base())
    request = _fit_request(base_sha)
    request_file = tmp_path / "request.json"
    request_file.write_text(json.dumps(request), encoding="utf-8")
    with _captured() as out:
        code = main(["records", "fit", "--request", str(request_file), "--project", str(project)])
    assert code == 0
    with LocalApplication.in_memory() as fresh:
        _register(fresh, _base())
        expected = dispatch(fresh, "fit_record", request)
    assert json.loads(out.getvalue()) == {"results": [{**expected["results"][0], "created": True}]}
    # The same file again: idempotent, created false.
    with _captured() as out:
        assert (
            main(["records", "fit", "--request", str(request_file), "--project", str(project)]) == 0
        )
    assert json.loads(out.getvalue())["results"][0]["created"] is False


# -- X11.E6 --------------------------------------------------------------------------------


def test_x11_e6_the_operation_is_the_one_row_on_every_transport() -> None:
    assert X11_OPERATIONS == {"fit_record"}
    operation = OPERATIONS["fit_record"]
    assert operation.right == "draft"
    assert operation.http == ("POST", "/v1/records/fit")
    assert {"python", "cli", "http", "mcp"} <= set(operation.transports)
    assert operation.mcp_tool == "fit_record"


def test_x11_e6_the_served_list_moves_by_fit_record_and_the_http_routes_by_one() -> None:
    pytest.importorskip("mcp")
    from openflowsheet.application.bindings import http, mcp

    served = [tool.model_dump(mode="json", exclude_none=True) for tool in mcp.tools()]
    stripped = without_x11(copy.deepcopy(served))
    # fit_record is the one new tool; search_records moved by WO3's `origins` member (E3)
    assert [t["name"] for t in served if t not in stripped] == ["search_records", "fit_record"]
    assert len(served) == len(stripped) + 1 == TOOLS_WITHOUT_X11 + 1
    assert [t for t in served if t["name"] not in ("fit_record", "search_records")] == [
        t for t in stripped if t["name"] != "search_records"
    ]
    assert len(http.HTTP_OPERATIONS) == ROUTES_WITHOUT_X11 + 1


@pytest.mark.parametrize(
    "script", ["records_legacy_index.py", "registry_builtin.py"], ids=["legacy index", "registry"]
)
def test_x11_e6_no_index_or_registry_sha_moves(script: str) -> None:
    done = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / script), "--check"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stdout[-500:] + done.stderr[-500:]
