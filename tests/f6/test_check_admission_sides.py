"""F6-A10: `check_admission`'s per-side form (ADR 0065 D5, ADR 0019 Amendment 10; R-1079, c_16).

`{"sides": {"unit", "sides": {<side>: {"method", "definition"}}}}` beside ADR 0060 D11's pair and
draft forms. Over a registry with a two-side probe unit (`probe.exchanger`, sides `hot` and
`cold`) and a v2 unit without `sides` (`probe.heater`), installed as the process registry:

- the two-side unit is admitted with one pair per side, in manifest order;
- a refusal stops at the first failing side in manifest order, `capability_missing` with
  `params.side`; the report is `admit_sides`'s verdict (its `admitted`, refusal and notices);
- a side set other than the manifest's is a typed `invalid_request` at `/sides/sides`;
- a unit without `sides` in the new form with `{"main": ...}` reports exactly the pair form's
  document, bitwise, over the built-in registry's full unit x method x definition matrix (E-F6-3);
- two forms at once are refused by the request schema and by the Python transport; a shape the
  schema refuses is refused at the same pointer on both (rule C1).

Through `LocalApplication` and through the REST and MCP bindings.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from openflowsheet.application import capabilities, validation_service
from openflowsheet.application.errors import ApplicationError
from openflowsheet.application.local import LocalApplication
from openflowsheet.application.operations import dispatch
from openflowsheet.canonical import canonical_json
from openflowsheet.registry import ExtensionPackage, Registry, default_registry, discovery
from openflowsheet.units_v2.admission import admit_sides

ROOT = Path(__file__).resolve().parents[2]
VALID = Path(__file__).resolve().parent / "fixtures" / "manifest-v2" / "valid"
PHASES = ["phase:LIQUID", "phase:VAPOR"]


def _manifest(name: str) -> dict[str, Any]:
    document: dict[str, Any] = json.loads((VALID / f"{name}.json").read_text(encoding="utf-8"))
    return document


def _descriptor(kind: str, identifier: str, **fields: Any) -> dict[str, Any]:
    document: dict[str, Any] = {
        "descriptor_format": "openflowsheet-extension-v1",
        "kind": kind,
        "id": identifier,
        "version": "1.0.0",
        "title": identifier,
        "status": "declared",
        "requires": [],
        "provides": [],
        "limitations": [],
        "platforms": ["any"],
        "pip_extra": None,
        "data_rights": None,
        "implementation": {"modules": [], "factory": None},
        "payload": {},
    }
    document.update(fields)
    return document


def _probe_package() -> ExtensionPackage:
    """`tests/f6/test_admission_sides.py`'s probe: four methods on `nTP-v1`, `probe.heater` (no
    `sides`) and `probe.exchanger` (sides `hot`, `cold`; unit-level `x:probe.surface`)."""
    methods = {
        "probe.full": ["x:probe.surface", "x:probe.h_mass", *PHASES],
        "probe.bare": ["x:probe.surface", "x:probe.h_mass"],
        "probe.flat": ["x:probe.h_mass", *PHASES],
        "probe.none": [],
    }
    exchanger = _manifest("exchanger-two-sides")
    exchanger["sides"][0]["requires"] = [["x:probe.h_mass"]]
    exchanger["sides"][1]["requires"] = [["x:probe.h_mass"], PHASES]
    descriptors = [
        _descriptor("property_method", name, provides=["conn:nTP-v1", *tokens])
        for name, tokens in methods.items()
    ]
    descriptors += [
        _descriptor(
            "unit_model",
            "probe.heater",
            requires=[["conn:nTP-v1"]],
            payload=_manifest("heater-energy-forms"),
        ),
        _descriptor(
            "unit_model",
            "probe.exchanger",
            requires=[["conn:nTP-v1"], ["x:probe.surface"]],
            payload=exchanger,
        ),
    ]
    return ExtensionPackage(
        distribution="probe-dist",
        distribution_version="1.0.0",
        entry_point="probe",
        import_root=ROOT,
        document={
            "package_format": "openflowsheet-extension-package-v1",
            "namespace": "probe",
            "descriptors": descriptors,
        },
    )


@pytest.fixture(scope="module")
def probed() -> Registry:
    registry = Registry.build(
        builtin_tables=discovery.builtin_tables(), packages=[_probe_package()]
    )
    assert not registry.quarantined, registry.quarantined
    return registry


@pytest.fixture
def installed(probed: Registry, monkeypatch: pytest.MonkeyPatch) -> Registry:
    """The probe registry as the application's process registry."""
    monkeypatch.setattr(validation_service, "default_registry", lambda: probed)
    return probed


def _form(unit: str, **sides: tuple[str, str]) -> dict[str, Any]:
    bindings = {side: {"method": m, "definition": d} for side, (m, d) in sides.items()}
    return {"sides": {"unit": unit, "sides": bindings}}


def _exchanger(hot: str, cold: str, definition: str = "nTP-v1") -> dict[str, Any]:
    return _form("probe.exchanger", hot=(hot, definition), cold=(cold, definition))


def _missing(method: str, capability: str, side: str) -> dict[str, Any]:
    params = {"unit": "probe.exchanger", "method": method, "capability": capability, "side": side}
    return {"code": "capability_missing", "params": params}


def _local(request: dict[str, Any]) -> dict[str, Any]:
    with LocalApplication.in_memory() as app:
        return app.check_admission(**request).as_document()


def _dispatch(request: dict[str, Any]) -> tuple[bool, dict[str, Any]]:
    with LocalApplication.in_memory() as app:
        try:
            return False, dispatch(app, "check_admission", request)
        except ApplicationError as refused:
            return True, refused.error.as_document()


# ---------------------------------------------------------------------------------------------
# Admitted, refused, wrong side set


def test_the_two_side_unit_is_admitted_with_a_pair_per_side(installed: Registry) -> None:
    report = _local(_exchanger("probe.bare", "probe.full"))
    assert report["admitted"] is True
    assert report["registry_sha256"] == installed.registry_sha256
    assert [(p["instance"], p["unit"], p["method"], p["definition"]) for p in report["pairs"]] == [
        (None, "probe.exchanger", "probe.bare", "nTP-v1"),
        (None, "probe.exchanger", "probe.full", "nTP-v1"),
    ]
    assert all(p["admitted"] and p["refusal"] is None for p in report["pairs"])
    assert all("side" not in p for p in report["pairs"])  # no member added to AdmissionPair
    # The same request over `dispatch` is the same document.
    assert _dispatch(_exchanger("probe.bare", "probe.full")) == (False, report)


@pytest.mark.parametrize(
    ("hot", "cold", "definition", "pairs", "refusal"),
    [
        ("probe.full", "probe.bare", "nTP-v1", 2, _missing("probe.bare", "|".join(PHASES), "cold")),
        ("probe.none", "probe.bare", "nTP-v1", 1, _missing("probe.none", "x:probe.h_mass", "hot")),
        (
            "probe.full",
            "probe.flat",
            "nTP-v1",
            2,
            _missing("probe.flat", "x:probe.surface", "cold"),
        ),
        ("probe.full", "probe.full", "mat-v1", 1, _missing("probe.full", "conn:mat-v1", "hot")),
    ],
)
def test_a_refusal_names_the_first_failing_side_in_manifest_order(
    installed: Registry, hot: str, cold: str, definition: str, pairs: int, refusal: dict[str, Any]
) -> None:
    report = _local(_exchanger(hot, cold, definition))
    assert report["admitted"] is False
    assert len(report["pairs"]) == pairs  # the sides after the first refused one: not evaluated
    assert [p["admitted"] for p in report["pairs"]] == [True] * (pairs - 1) + [False]
    assert report["pairs"][-1]["refusal"] == refusal
    # The report is `admit_sides`'s verdict: its admitted, its refusal, its notices.
    unit = installed.resolve("unit_model", "probe.exchanger")
    conn = installed.resolve("connection_definition", definition)
    verdict = admit_sides(
        unit,
        {
            "hot": (installed.resolve("property_method", hot), conn),
            "cold": (installed.resolve("property_method", cold), conn),
        },
    ).as_document()
    assert (report["admitted"], report["pairs"][-1]["refusal"], report["notices"]) == (
        verdict["admitted"],
        verdict["refusal"],
        verdict["notices"],
    )


@pytest.mark.parametrize(
    "sides",
    [
        {"hot": ("probe.full", "nTP-v1")},
        {"main": ("probe.full", "nTP-v1")},
        {"hot": ("probe.full", "nTP-v1"), "cold": ("probe.full", "nTP-v1"), "x": ("p.q", "r")},
    ],
)
def test_a_side_set_other_than_the_manifests_is_invalid_request(
    installed: Registry, sides: dict[str, tuple[str, str]]
) -> None:
    refused, document = _dispatch(_form("probe.exchanger", **sides))
    assert refused and document["code"] == "invalid_request"
    assert document["detail"]["pointer"] == "/sides/sides"
    assert "hot, cold" in document["message"]
    with LocalApplication.in_memory() as app:
        with pytest.raises(ApplicationError) as direct:
            app.check_admission(**_form("probe.exchanger", **sides))
        rows = app.list_audit(operation="check_admission").items
    error = direct.value.error
    assert (error.code, error.message, error.detail["pointer"]) == (
        document["code"],
        document["message"],
        document["detail"]["pointer"],
    )
    assert [(row.outcome, row.code) for row in rows] == [("refused", "invalid_request")]
    # A unit without `sides` has the one side `main`.
    refused, document = _dispatch(_form("probe.heater", hot=("probe.full", "nTP-v1")))
    assert refused and document["code"] == "invalid_request"
    assert "has the sides main:" in document["message"]


def test_an_unknown_id_is_not_found_at_its_pointer(installed: Registry) -> None:
    refused, document = _dispatch(_exchanger("probe.full", "probe.fulll"))
    assert refused and document["code"] == "not_found"
    assert document["detail"]["pointer"] == "/sides/sides/cold/method"
    assert "probe.full" in document["detail"]["suggestions"]


# ---------------------------------------------------------------------------------------------
# E-F6-3 at the operation: a unit without `sides` reports the pair form's document, bitwise


def test_a_unit_without_sides_reports_the_pair_forms_document_bitwise(
    capsys: pytest.CaptureFixture[str],
) -> None:
    registry = default_registry()
    units = registry.descriptors(("unit_model",))
    methods = registry.descriptors(("property_method",))
    definitions = registry.descriptors(("connection_definition",))
    compared = admitted = 0
    for unit in units:
        for method in methods:
            for definition in definitions:
                pair = {"unit": unit.id, "method": method.id, "definition": definition.id}
                main = {"main": {"method": method.id, "definition": definition.id}}
                by_pair = capabilities.admission_report(registry, pair=pair)
                by_side = capabilities.admission_report(
                    registry, sides={"unit": unit.id, "sides": main}
                )
                assert by_side == by_pair
                assert canonical_json(by_side.as_document()) == canonical_json(
                    by_pair.as_document()
                )
                compared += 1
                admitted += by_pair.admitted
    assert compared == len(units) * len(methods) * len(definitions) > 0
    assert 0 < admitted < compared
    with capsys.disabled():
        print(
            f"\nF6-A10 E-F6-3: {compared} pair-form documents equal the per-side form's bitwise "
            f"({len(units)} units x {len(methods)} methods x {len(definitions)} definitions; "
            f"{admitted} admitted)"
        )


def test_a_v2_unit_without_sides_reports_the_pair_forms_document(installed: Registry) -> None:
    pair = {"pair": {"unit": "probe.heater", "method": "probe.full", "definition": "nTP-v1"}}
    side = _form("probe.heater", main=("probe.full", "nTP-v1"))
    assert canonical_json(_local(side)) == canonical_json(_local(pair))
    assert _dispatch(side) == _dispatch(pair)


# ---------------------------------------------------------------------------------------------
# The request: exactly one form; what the schema refuses, the Python transport refuses alike

ADMITTED_PAIR = {"unit": "thermal.heater", "method": "coolprop-heos-v1"}
MAIN = {"unit": "thermal.heater", "sides": {"main": {"method": "x.y", "definition": "nTP-v1"}}}


@pytest.mark.parametrize(
    "request_document",
    [
        {"pair": ADMITTED_PAIR, "sides": MAIN},
        {"revision": {}, "sides": MAIN},
        {"pair": ADMITTED_PAIR, "revision": {}, "sides": MAIN},
    ],
)
def test_two_forms_at_once_are_refused(request_document: dict[str, Any]) -> None:
    refused, document = _dispatch(request_document)
    assert refused and document["code"] == "invalid_request"
    with LocalApplication.in_memory() as app:
        with pytest.raises(ApplicationError) as direct:
            app.check_admission(**request_document)
    assert direct.value.error.code == "invalid_request"
    assert direct.value.error.message == "send exactly one of pair, revision and sides"


#: Arguments the request schema refuses: the same typed refusal at the same pointer over
#: `dispatch` and on the Python transport (rule C1; F1 review SF-1).
UNREADABLE_SIDES: tuple[tuple[Any, str], ...] = (
    ("x", "/sides"),
    ({"unit": "thermal.heater"}, "/sides"),
    ({**MAIN, "extra": 1}, "/sides"),
    ({**MAIN, "unit": "Bad Id"}, "/sides/unit"),
    ({**MAIN, "unit": 5}, "/sides/unit"),
    ({"unit": "thermal.heater", "sides": {}}, "/sides/sides"),
    ({"unit": "thermal.heater", "sides": []}, "/sides/sides"),
    ({"unit": "thermal.heater", "sides": {"main": "x"}}, "/sides/sides/main"),
    ({"unit": "thermal.heater", "sides": {"main": {"method": "x.y"}}}, "/sides/sides/main"),
    (
        {"unit": "thermal.heater", "sides": {"main": {"method": "x.y", "definition": "a", "z": 1}}},
        "/sides/sides/main",
    ),
    (
        {"unit": "thermal.heater", "sides": {"main": {"method": 5, "definition": "nTP-v1"}}},
        "/sides/sides/main/method",
    ),
    (
        {"unit": "thermal.heater", "sides": {"a/b": {"method": "x.y", "definition": "Bad Id"}}},
        "/sides/sides/a~1b/definition",
    ),
)


@pytest.mark.parametrize(("sides", "pointer"), UNREADABLE_SIDES)
def test_the_python_transport_refuses_what_the_request_schema_refuses(
    sides: Any, pointer: str
) -> None:
    refused, over_dispatch = _dispatch({"sides": sides})
    assert refused and over_dispatch["code"] == "invalid_request"
    assert over_dispatch["detail"]["pointer"] == pointer
    with LocalApplication.in_memory() as app:
        with pytest.raises(ApplicationError) as direct:
            app.check_admission(sides=sides)
    assert direct.value.error.code == "invalid_request"
    assert direct.value.error.detail["pointer"] == pointer


# ---------------------------------------------------------------------------------------------
# The REST and MCP bindings


@pytest.fixture
def served(tmp_path: Path, installed: Registry) -> Iterator[dict[str, Any]]:
    """REST and MCP clients on their own fresh projects as a `read` grant, the probe registry
    installed (the servers run in this process)."""
    pytest.importorskip("mcp")
    pytest.importorskip("httpx")
    sys.path.insert(0, str(ROOT / "tests"))
    from t07_transport_support import (  # type: ignore[import-not-found]  # noqa: PLC0415
        HttpClient,
        McpClient,
    )

    from openflowsheet.application.authz import grant  # noqa: PLC0415
    from openflowsheet.application.policy_types import Limits  # noqa: PLC0415

    clients: dict[str, Any] = {}
    for name in ("http", "mcp"):
        project = tmp_path / name
        LocalApplication.create(project, project_id="f6-a10").close()
        capability, token = grant(
            project,
            principal_id="agent-f6",
            rights=("read",),
            limits=Limits(default_wall_time_s=60.0, max_wall_time_s=60.0, max_active_jobs=1),
            capability_id="cap-f6",
        )
        clients[name] = (
            HttpClient(project, token) if name == "http" else McpClient(project, capability)
        )
    try:
        yield clients
    finally:
        for client in clients.values():
            client.close()


def test_the_rest_and_mcp_bindings_give_the_operations_documents(
    served: dict[str, Any],
) -> None:
    requests = (
        _exchanger("probe.bare", "probe.full"),  # admitted
        _exchanger("probe.full", "probe.bare"),  # refused on `cold`
        _form("probe.exchanger", hot=("probe.full", "nTP-v1")),  # wrong side set
        {"pair": ADMITTED_PAIR, "sides": MAIN},  # two forms
    )
    for request in requests:
        expected = _dispatch(request)
        for transport, client in served.items():
            found = client.call("check_admission", request)
            assert found == expected, (transport, request)
    refused = served["mcp"].call("check_admission", requests[1])[1]
    assert refused["pairs"][-1]["refusal"]["params"]["side"] == "cold"
