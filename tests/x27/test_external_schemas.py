"""X27-WO1 (ADR 0084; design note X27 sections 4.1, 5.4, 9): `external-unit-v1`,
`external-calls.jsonl` lines, `external_descriptor`, the manifest constructs `multiplicity:
"optional"` and a trigger of several ports, and the message entries.
"""

from __future__ import annotations

import copy
import json
import re
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from conftest import REPO_ROOT
from f1_harness import FakeSite

import openflowsheet.registry as registry_module
from openflowsheet.application.v2_instances import parameter_refusals
from openflowsheet.messages.catalogue import CATALOGUE
from openflowsheet.registry import Registry, discovery
from openflowsheet.registry.descriptor import descriptor_problem
from openflowsheet.registry.external import (
    ExternalDescriptionError,
    external_descriptor,
    input_names,
    read_description,
)
from openflowsheet.schema_check import schema_errors
from openflowsheet.units_v2.binding import (
    _external_refusals,
    _multiplicity_refusals,
    external_stream_refusals,
)
from openflowsheet.units_v2.manifest import manifest_problem

Edit = Callable[[dict[str, Any]], object]
PORT = {"kind": "material", "presence": "required", "zero_flow": "refused"}
BASE: dict[str, Any] = {
    "format": "external-unit-v1",
    "id": "lab.reactor",
    "version": "1.0.0",
    "title": "Shift reactor",
    "level": "connects",
    "command": ["{python}", "model.py"],
    "files": ["model.py", "fit.json"],
    "components": [{"name": "CO", "formula": "CO"}, {"name": "H2", "formula": "H2"}],
    "ports": [
        {**PORT, "name": "feed", "direction": "inlet", "pressure": "given"},
        {**PORT, "name": "outlet", "direction": "outlet", "pressure": "returned"},
    ],
    "thermal": "temperature",
    "conserves": "elements",
    "parameters": [
        {
            "name": "volume",
            "quantity_kind": "volume",
            "default": 1.0,
            "movable": True,
            "integer": False,
            "data_range": None,
            "call_range": {"min": 0.1, "max": 10.0},
        }
    ],
    "ranges": {"data": [], "call": [{"quantity": "feed.T", "min": 300, "max": 700}]},
    "nominal": {"n_total": {"feed": 4.0, "outlet": 4.0}},
    "repeatability": 1e-6,
    "derivatives": {"method": "none"},
    "grid_error": None,
}


def _port(name: str, direction: str, pressure: str, **members: Any) -> dict[str, Any]:
    return {**PORT, "name": name, "direction": direction, "pressure": pressure, **members}


def _parameter(**members: Any) -> dict[str, Any]:
    return {**copy.deepcopy(BASE["parameters"][0]), **members}


def _membrane(document: dict[str, Any]) -> None:
    document["ports"] = [
        _port("feed", "inlet", "given"),
        _port("sweep", "inlet", "given", presence="optional", zero_flow="accepted"),
        _port("retentate", "outlet", "returned"),
        _port("permeate", "outlet", "returned"),
    ]
    document["nominal"] = {"n_total": dict.fromkeys(("feed", "sweep", "retentate", "permeate"), 1)}


def _sets(document: dict[str, Any], *ids: str) -> None:
    document["constant_sets"] = [
        {
            "id": identifier,
            "note": "",
            "misfit": {"measure": "rmse", "value": 0.1, "unit": "1", "data": "d"},
            "file": "fit.json",
        }
        for identifier in ids
    ]


def _exact(document: dict[str, Any]) -> None:
    document["derivatives"] = {"method": "exact", "inputs": "all"}
    document["grid_error"] = {"quantity": "outlet.T", "value": 0.1, "unit": "K", "how": "2x"}
    document["level"] = "efficient"


VALID: dict[str, Edit] = {
    "base": lambda d: None,
    "membrane with an optional sweep": _membrane,
    "duty input": lambda d: d.update(thermal="duty", duty_input=True),
    "energy port": lambda d: d["ports"].append(
        {"name": "duty", "kind": "energy", "direction": "inlet", "presence": "optional"}
    ),
    "components conserved": lambda d: d.update(conserves="components"),
    "reactions conserved": lambda d: d.update(
        components=[{"name": "o-H2", "formula": "H2"}, {"name": "p-H2", "formula": "H2"}],
        conserves={"reactions": [{"o-H2": -0.1, "p-H2": 0.1}]},
    ),
    "a reaction with a component without a formula": lambda d: d.update(
        components=[{"name": "CO", "formula": "CO"}, {"name": "tar", "formula": None}],
        conserves={"reactions": [{"CO": -1, "tar": 2}]},
    ),
    "mass without formulas": lambda d: d.update(
        conserves="mass",
        components=[{"name": "CO", "formula": None}, {"name": "H2", "formula": None}],
    ),
    "exact derivatives at level efficient": _exact,
    "listed derivatives": lambda d: d.update(
        derivatives={"method": "approximate", "inputs": ["feed.n.CO", "feed.T", "volume"]}
    ),
    "one constant set": lambda d: _sets(d, "a"),
    "constant sets": lambda d: _sets(d, "a", "b"),
    # S5: a name may start with a digit; `duty_input` is refused for its value, not its presence
    "component names of a revision": lambda d: (
        d.update(
            components=[{"name": "1-butene", "formula": "C4H8"}, {"name": "n,n'-x", "formula": "H"}]
        ),
        d["ranges"]["call"].append({"quantity": "feed.x.1-butene", "min": 0, "max": 1}),
    ),
    "no duty input in mode temperature": lambda d: d.update(duty_input=False),
    "ratio, x and n_total ranges": lambda d: d["ranges"]["data"].extend(
        {"quantity": q, "min": 0, "max": 5}
        for q in ("feed.n.CO/feed.n.H2", "outlet.x.CO", "feed.n_total", "volume")
    ),
    "a setting and the optional members": lambda d: d.update(
        parameters=[_parameter(movable=False, integer=True, call_range=None)],
        element_defect=1e-4,
        time={"typical_s": 1, "limit_s": 5},
        reports=["peak_temperature"],
        nominal={"n_total": {"feed": 1, "outlet": 1}, "typical": {"feed.T": 500}},
    ),
}

#: (edit, code, one param the refusal carries)
REFUSED: dict[str, tuple[Edit, str, str]] = {
    "unknown member": (lambda d: d.update(extra=1), "external_description_invalid", ""),
    "a later format": (
        lambda d: d.update(format="external-unit-v2"),
        "external_description_invalid",
        "/format",
    ),
    "repeatability above 1e-4": (
        lambda d: d.update(repeatability=2e-4),
        "external_description_invalid",
        "/repeatability",
    ),
    "element defect above 1e-4": (
        lambda d: d.update(element_defect=2e-4),
        "external_description_invalid",
        "/element_defect",
    ),
    "time limit of zero": (
        lambda d: d.update(time={"limit_s": 0}),
        "external_description_invalid",
        "/time/limit_s",
    ),
    "level efficient without a grid error": (
        lambda d: d.update(level="efficient"),
        "external_description_invalid",
        "/grid_error",
    ),
    "duty input in mode temperature": (
        lambda d: d.update(duty_input=True),
        "external_description_invalid",
        "/thermal",
    ),
    **{
        f"a component name with {character!r}": (
            lambda d, name=f"a{character}": d["components"][0].update(name=name),
            "external_description_invalid",
            "/components/0/name",
        )
        for character in "./@ \n"
    },
    "a parameter with the name of the choice of constants": (
        lambda d: (_sets(d, "a"), d.update(parameters=[_parameter(name="constants")])),
        "external_name_repeated",
        "/parameters/0/name",
    ),
    "movable without a call range": (
        lambda d: d.update(parameters=[_parameter(call_range=None)]),
        "external_description_invalid",
        "/parameters/0/call_range",
    ),
    "no material outlet": (
        lambda d: d.update(ports=d["ports"][:1]),
        "external_description_invalid",
        "/ports",
    ),
    "two energy ports": (
        lambda d: d["ports"].extend(
            {"name": n, "kind": "energy", "direction": "inlet", "presence": "required"}
            for n in ("q1", "q2")
        ),
        "external_description_invalid",
        "/ports",
    ),
    "no returned pressure": (
        lambda d: d["ports"][1].update(pressure="given"),
        "external_pressure_count",
        "lab.reactor",
    ),
    "optional port that unbalances the pressures": (
        lambda d: (
            d["ports"][0].update(presence="optional", pressure="returned"),
            d["ports"][1].update(pressure="given"),
        ),
        "external_pressure_count",
        "lab.reactor",
    ),
    "a port name twice": (
        lambda d: d["ports"][1].update(name="feed"),
        "external_name_repeated",
        "/ports/1/name",
    ),
    "nominal of no port": (
        lambda d: d["nominal"]["n_total"].update(bypass=1),
        "external_name_unknown",
        "/nominal/n_total/bypass",
    ),
    "range of no port": (
        lambda d: d["ranges"]["call"].append({"quantity": "bypass.T", "min": 0, "max": 1}),
        "external_name_unknown",
        "/ranges/call/1/quantity",
    ),
    "ratio over two ports": (
        lambda d: d["ranges"]["data"].append(
            {"quantity": "feed.n.CO/outlet.n.H2", "min": 0, "max": 1}
        ),
        "external_name_unknown",
        "/ranges/data/0/quantity",
    ),
    "reaction of no component": (
        lambda d: d.update(conserves={"reactions": [{"CO": -1, "Ar": 1}]}),
        "external_name_unknown",
        "/conserves/reactions/0",
    ),
    "derivative of no input": (
        lambda d: d.update(derivatives={"method": "exact", "inputs": ["feed.n.Ar"]}),
        "external_name_unknown",
        "/derivatives/inputs/0",
    ),
    # `@` is kept for a substream: no version 1 name holds it (format check FIT)
    "a substream name in version 1": (
        lambda d: d.update(derivatives={"method": "exact", "inputs": ["feed@s.n.CO.c"]}),
        "external_name_unknown",
        "feed@s.n.CO.c",
    ),
    "constant set of an unlisted file": (
        lambda d: (_sets(d, "a"), d["constant_sets"][0].update(file="other.json")),
        "external_name_unknown",
        "/constant_sets/0/file",
    ),
    "unknown quantity kind": (
        lambda d: d.update(parameters=[_parameter(quantity_kind="furlong")]),
        "external_name_unknown",
        "/parameters/0/quantity_kind",
    ),
    "mass with a formula": (
        lambda d: d.update(conserves="mass"),
        "external_mass_conservation",
        "CO",
    ),
    "elements without a formula": (
        lambda d: d["components"][0].update(formula=None),
        "external_formula_missing",
        "CO",
    ),
    # S2: the reactions of a description keep the rule of a revision's (`records.reactions`)
    "a reaction that creates mass": (
        lambda d: d.update(conserves={"reactions": [{"CO": -1, "H2": 1}]}),
        "reaction_element_imbalance",
        "/conserves/reactions/0",
    ),
    "a formula that is not one": (
        lambda d: d["components"][0].update(formula="not a formula"),
        "external_formula_invalid",
        "not a formula",
    ),
    "a formula of no element": (
        lambda d: d["components"][0].update(formula="Xx2"),
        "external_formula_invalid",
        "Xx2",
    ),
    "a formula with a count of zero": (
        lambda d: d["components"][0].update(formula="CO0"),
        "external_formula_invalid",
        "CO0",
    ),
    "empty range": (
        lambda d: d["ranges"]["call"][0].update(min=800),
        "external_range_empty",
        "/ranges/call/0",
    ),
    "a port without a nominal flow": (
        lambda d: d["nominal"]["n_total"].pop("outlet"),
        "external_nominal_missing",
        "outlet",
    ),
    "empty call range of a parameter": (
        lambda d: d["parameters"][0]["call_range"].update(min=20.0),
        "external_range_empty",
        "/parameters/0/call_range",
    ),
    "empty data range of a parameter": (
        lambda d: d["parameters"][0].update(data_range={"min": 2.0, "max": 1.0}),
        "external_range_empty",
        "/parameters/0/data_range",
    ),
    "optional outlet with a given pressure": (
        # as many returned pressures as outlets while it is connected, one too many when not
        lambda d: d.update(
            ports=[
                _port("feed", "inlet", "returned"),
                _port("outlet", "outlet", "returned"),
                _port("bleed", "outlet", "given", presence="optional"),
            ],
            nominal={"n_total": {"feed": 1, "outlet": 1, "bleed": 1}},
        ),
        "external_pressure_count",
        "lab.reactor",
    ),
    "a missing file": (
        lambda d: d["files"].append("absent.py"),
        "external_file_missing",
        "absent.py",
    ),
    # M2: the files that the command names are hashed
    "a command whose program is not listed": (
        lambda d: d.update(files=["fit.json"]),
        "external_command_file_unlisted",
        "model.py",
    ),
    "a command with an unlisted file as an option's value": (
        lambda d: d.update(
            command=["{python}", "model.py", "--fit=./fit.json"], files=["model.py"]
        ),
        "external_command_file_unlisted",
        "fit.json",
    ),
    "a command that runs an unlisted module": (
        lambda d: d.update(command=["{python}", "-m", "model"], files=["fit.json"]),
        "external_command_file_unlisted",
        "model.py",
    ),
    "a command with an absent file": (
        lambda d: d.update(command=["{python}", "modle.py"]),
        "external_file_missing",
        "modle.py",
    ),
    "a command with an absent program": (
        lambda d: d.update(command=["bin/model"]),
        "external_file_missing",
        "bin/model",
    ),
    "a command with a file outside the package": (
        lambda d: d.update(command=["{python}", "../outside.py"]),
        "external_path_outside_package",
        "../outside.py",
    ),
    "a path outside the package": (
        lambda d: d["files"].append("../outside.py"),
        "external_path_outside_package",
        "../outside.py",
    ),
}


def _write(root: Path, document: dict[str, Any]) -> Path:
    package = root / "package"
    package.mkdir(exist_ok=True)
    (package / "model.py").write_text("VALUE = 1\n", encoding="utf-8")
    (package / "fit.json").write_text("{}\n", encoding="utf-8")
    (root / "outside.py").write_text("\n", encoding="utf-8")
    path = package / "external-unit.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


def _edited(edit: Edit) -> dict[str, Any]:
    document = copy.deepcopy(BASE)
    edit(document)
    return document


@pytest.mark.parametrize("name", VALID)
def test_a_valid_description_gives_a_descriptor_the_registry_accepts(
    name: str, tmp_path: Path
) -> None:
    document = _edited(VALID[name])
    assert schema_errors("external-unit.schema.json", document) == []
    found = external_descriptor(_write(tmp_path, document), tmp_path)
    assert descriptor_problem(found) is None
    assert manifest_problem(found["payload"]) is None
    assert found["implementation"]["modules"] == [
        "package/external-unit.json",
        "package/fit.json",
        "package/model.py",
    ]
    assert found["payload"]["execution"]["class"] == "external_process"


@pytest.mark.parametrize("name", REFUSED)
def test_a_description_is_refused_for_its_reason(name: str, tmp_path: Path) -> None:
    edit, code, param = REFUSED[name]
    with pytest.raises(ExternalDescriptionError) as refused:
        read_description(_write(tmp_path, _edited(edit)), tmp_path)
    assert refused.value.coded.code == code
    assert param in (*refused.value.coded.params.values(), "")
    assert CATALOGUE.entry(code) is not None


@pytest.mark.parametrize(
    "command",
    [
        ["{python}", "-u", "./model.py", "--tol=1.5", "--unit", "mol/s", "external-unit.json"],
        ["{python}", "-m", "lab.installed", "--url", "http://localhost/a.json"],
        ["{python}", "-c", "import model; model.run"],
        ["octave-cli", "--config=/etc/model.conf"],
        ["/opt/tool/bin/solver"],
        ["octave-cli", "--config=C:\\tool\\model.conf"],
        ["C:/tool/bin/solver.exe"],
    ],
)
def test_a_command_may_name_what_is_not_the_packages(command: list[str], tmp_path: Path) -> None:
    read_description(_write(tmp_path, {**BASE, "command": command}), tmp_path)


@pytest.mark.parametrize("text", ["format: external-unit-v1\n", '{"id": 1, "id": 2}', "{"])
def test_a_file_that_is_not_a_json_object_is_refused(text: str, tmp_path: Path) -> None:
    path = _write(tmp_path, BASE)
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ExternalDescriptionError) as refused:
        read_description(path, tmp_path)
    assert refused.value.coded.code == "external_description_invalid"


@pytest.mark.parametrize("listed", [True, False], ids=["listed", "in the command only"])
def test_a_link_that_leads_out_of_the_package_is_refused(listed: bool, tmp_path: Path) -> None:
    document = _edited(lambda d: d["files" if listed else "command"].append("link.py"))
    path = _write(tmp_path, document)
    try:
        (path.parent / "link.py").symlink_to(tmp_path / "outside.py")
    except OSError:
        pytest.skip("this system makes no symbolic link here")
    with pytest.raises(ExternalDescriptionError) as refused:
        read_description(path, tmp_path)
    assert refused.value.coded.code == "external_path_outside_package"
    assert refused.value.coded.params == {"path": "link.py"}


def test_the_inputs_hold_each_given_pressure_and_no_returned_one() -> None:
    """An inlet that returns its pressure gives none; an outlet that takes one adds it after the
    inlets (R6, design note section 4.2)."""
    swapped = _edited(
        lambda d: (
            d["ports"][0].update(pressure="returned"),
            d["ports"][1].update(pressure="given"),
        )
    )
    assert input_names(swapped) == ["feed.n.CO", "feed.n.H2", "feed.T", "outlet.P", "volume"]


@pytest.mark.parametrize("movable", [True, False])
def test_a_parameter_that_does_not_move_is_structural(movable: bool, tmp_path: Path) -> None:
    document = _edited(lambda d: d.update(parameters=[_parameter(movable=movable)]))
    (found,) = external_descriptor(_write(tmp_path, document), tmp_path)["payload"]["parameters"]
    assert (found["structural"], found["manipulable"]) == (not movable, movable)
    assert found["domain"] == {"integer": False, "min": 0.1, "max": 10.0}


@pytest.mark.parametrize(
    ("method", "declared"),
    [("exact", "analytic"), ("approximate", "finite_difference"), ("none", "finite_difference")],
)
def test_the_derivatives_are_declared_by_their_method(
    method: str, declared: str, tmp_path: Path
) -> None:
    derivatives = {"method": method} | ({} if method == "none" else {"inputs": ["feed.T"]})
    document = _edited(lambda d: d.update(derivatives=derivatives))
    found = external_descriptor(_write(tmp_path, document), tmp_path)["payload"]
    (entry,) = found["derivatives"]
    assert entry["method"] == found["execution"]["derivative_method"] == declared
    assert entry["with_respect_to"] == (input_names(document) if method == "none" else ["feed.T"])


@pytest.mark.parametrize("conserves", ["mass", "components"])
def test_a_model_that_closes_mass_only_says_so(conserves: str, tmp_path: Path) -> None:
    document = _edited(VALID["mass without formulas"])
    document["conserves"] = conserves
    found = external_descriptor(_write(tmp_path, document), tmp_path)["payload"]
    limitations = found["validity"]["limitations"]
    assert limitations[0] == "The equations inside the external model are not checked."
    only = "Only the total mass balance of the external model is closed."
    assert (only in limitations) == (conserves == "mass")


def test_the_inputs_are_named_in_the_order_of_u() -> None:
    assert input_names(_edited(lambda d: d.update(thermal="duty", duty_input=True))) == [
        "feed.n.CO",
        "feed.n.H2",
        "feed.T",
        "feed.P",
        "Q",
        "volume",
    ]


@pytest.fixture
def site(tmp_path: Path) -> Iterator[FakeSite]:
    registry_module.default_registry()  # built before any fake site is on `sys.path`
    fake = FakeSite(tmp_path)
    try:
        yield fake
    finally:
        fake.close()


def _registered(site: FakeSite, root: Path, model: str) -> registry_module.Registered:
    """`lab.reactor` of a plugin whose package holds the description and `model.py`."""
    module = site.module_name("lab")
    files = {
        "external-unit.json": json.dumps(BASE),
        "model.py": model,
        "fit.json": "{}\n",
    }
    package = root / module
    package.mkdir(parents=True)
    for name, text in files.items():
        (package / name).write_text(text, encoding="utf-8")
    found = external_descriptor(package / "external-unit.json", root)
    site.add("lab-dist", "lab", [found], files=files, module=module)
    registry = Registry.build(
        builtin_tables=discovery.builtin_tables(), entry_points=site.entry_points()
    )
    assert not registry.quarantined
    return registry.resolve("unit_model", "lab.reactor")


def test_one_byte_of_a_listed_file_moves_the_digest(tmp_path: Path) -> None:
    path = _write(tmp_path, BASE)
    first = read_description(path, tmp_path)
    (path.parent / "model.py").write_text("VALUE = 2\n", encoding="utf-8")
    second = read_description(path, tmp_path)
    assert first.files["model.py"] != second.files["model.py"]
    assert (first.sha256, first.files["fit.json"]) == (second.sha256, second.files["fit.json"])


def test_one_byte_of_a_listed_file_moves_the_registered_identity(
    site: FakeSite, tmp_path: Path
) -> None:
    first = _registered(site, tmp_path / "first", "VALUE = 1\n")
    site.close()
    other = FakeSite(tmp_path / "other")
    try:
        second = _registered(other, tmp_path / "second", "VALUE = 2\n")
    finally:
        other.close()
    assert first.self_sha256 != second.self_sha256


@pytest.mark.parametrize("ids", [("a",), ("a", "b")])
def test_an_instance_names_its_constant_set(ids: tuple[str, ...], tmp_path: Path) -> None:
    """Review X27-R1, ruling 4a: no default, also with one set, and only a set there is."""
    manifest = external_descriptor(_write(tmp_path, _edited(lambda d: _sets(d, *ids))), tmp_path)
    given = {"volume": {"value": 1.0, "unit": "m3", "kind": "volume", "dimension": [3, *[0] * 6]}}

    def found(**chosen: str) -> list[tuple[str, str]]:
        instance = {"id": "R1", "parameters": {**given, **chosen}}
        refused = parameter_refusals(manifest["payload"], instance)
        return [(c.code, str(c.params["parameter"])) for c in refused]

    assert found() == [("parameter_missing", "constants")]
    assert found(constants="c") == [("parameter_quantity_invalid", "constants")]
    assert all(found(constants=identifier) == [] for identifier in ids)


def test_the_compiler_judges_an_external_unit_by_its_class(
    tmp_path: Path,
) -> None:
    manifest = external_descriptor(_write(tmp_path, _edited(_membrane)), tmp_path)["payload"]
    manifest["zero_flow_forms"] = [
        {"id": "unit_dormant", "trigger": {"ports": ["retentate"]}, "swap": [], "labels": []}
    ]
    assert manifest_problem(manifest) is None
    assert json.loads(json.dumps(manifest)) == manifest
    empty = {"materials": {"definitions": []}, "connections": []}
    instance = {"id": "R1", "parameters": {}}
    required = [
        p["name"]
        for p in manifest["ports"]
        if p["kind"] == "material" and p["multiplicity"] != "optional"
    ]
    found = _external_refusals(empty, instance, manifest)
    assert [(c.code, c.params["port"]) for c in found] == [
        ("port_unconnected", port) for port in required
    ]
    manifest["execution"]["class"] = "in_process"
    assert _external_refusals(empty, instance, manifest) == []


def test_an_optional_port_takes_one_connection() -> None:
    manifest = {"ports": [{"name": "sweep", "kind": "material", "multiplicity": "optional"}]}

    class Entry:
        document = {"payload": manifest}

    document = {
        "instances": [{"id": "R1", "model": {"id": "lab.reactor", "version": "1.0.0"}}],
        "connections": [
            {"id": c, "kind": "material", "from": {}, "to": {"instance": "R1", "port": "sweep"}}
            for c in ("S1", "S2")
        ],
    }
    found = _multiplicity_refusals(document, {("lab.reactor", "1.0.0"): Entry()})  # type: ignore[dict-item]
    assert [(c.code, c.params["connection"]) for c in found] == [
        ("port_multiplicity_unsupported", "S2")
    ]


def _stream(**members: Any) -> dict[str, Any]:
    substream = {
        "kind": "mixed",
        "components": ["CO"],
        "conserved_basis": {"preset": "true"},
        "attributes": [],
        **members,
    }
    return {
        "materials": {"definitions": [{"id": "m", "substreams": [substream]}]},
        "connections": [
            {"id": "S1", "kind": "material", "definition": "m"}
            | {
                "from": {"instance": "F", "port": "outlet"},
                "to": {"instance": "R1", "port": "feed"},
            }
        ],
    }


def test_a_plain_stream_is_taken() -> None:
    assert external_stream_refusals(_stream(), "R1", {"CO": "mol"}) == []


@pytest.mark.parametrize(
    ("document", "bases"),
    [
        (_stream(kind="solid"), {}),
        (_stream(conserved_basis={"preset": "apparent"}), {}),
        (_stream(attributes=[{"kind": "size"}]), {}),
        (_stream(), {"CO": "kg"}),
    ],
    ids=["solid", "group basis", "attribute", "kg component"],
)
def test_another_stream_is_refused(document: dict[str, Any], bases: dict[str, str]) -> None:
    found = external_stream_refusals(document, "R1", bases)
    assert [(c.code, dict(c.params)) for c in found] == [
        ("external_stream_unsupported", {"unit": "R1", "port": "feed"})
    ]


def test_two_substreams_are_refused() -> None:
    document = _stream()
    substreams = document["materials"]["definitions"][0]["substreams"]
    substreams.append(substreams[0])
    assert len(external_stream_refusals(document, "R1")) == 1


# ---------------------------------------------------------------------------------------------
# external-calls.jsonl

SHA = "a" * 64
UNIT_LINE: dict[str, Any] = {
    "line": "unit",
    "unit": "R1",
    "description": {},
    "sha256": SHA,
    "files": {"model.py": SHA},
    "fingerprint": {"python": "3.13"},
    "platform": "linux-x86_64",
    "settings": {"tubes": 4},
    "constants": {"id": "a", "misfit": {}},
}
CALL: dict[str, Any] = {
    "line": "call",
    "unit": "R1",
    "n": 1,
    "purpose": "trial",
    "u": [1.0, None],
    "status": "ok",
    "y": [0.5, None],
    "J": [[1.0, None]],
    "defect": {"at": "C", "value": 1e-7, "limit": 4e-5},
    "correction": {"at": "CO", "value": 0.0, "limit": 0.1},
    "left_open": None,
    "passed_through": [{"component": "Ar", "outlet": "retentate"}],
    "reports": {"peak_temperature": 600},
    "seconds": 0.1,
}
NO_ANSWER = {**CALL, "y": None, "J": None, "defect": None, "correction": None, "passed_through": []}
REFUSED_CALL = {**NO_ANSWER, "status": "failed", "message": "diverged"}
OUT = {**NO_ANSWER, "status": "out_of_range", "quantity": "feed.T"}


@pytest.mark.parametrize(
    "line", [UNIT_LINE, {**UNIT_LINE, "constants": None}, CALL, REFUSED_CALL, OUT]
)
def test_a_record_line_is_valid(line: dict[str, Any]) -> None:
    assert schema_errors("external-calls.schema.json", line) == []


@pytest.mark.parametrize(
    "line",
    [
        {**UNIT_LINE, "sha256": "abc"},
        {k: v for k, v in UNIT_LINE.items() if k != "platform"},
        {**CALL, "purpose": "guess"},
        {**CALL, "status": "failed"},
        {**CALL, "y": None},
        {**OUT, "quantity": None},
        {**REFUSED_CALL, "y": [1.0]},
        {**CALL, "p": [0.5]},
        # S4: a test without the place and the limit says nothing, nor does one without an answer
        {**CALL, "defect": 1e-7},
        {**CALL, "correction": {"at": "CO", "value": 0.0}},
        {**CALL, "left_open": {"value": 0.0, "limit": 1.0}},
        {k: v for k, v in CALL.items() if k != "passed_through"},
        {**CALL, "passed_through": ["Ar"]},
        {**REFUSED_CALL, "defect": CALL["defect"]},
        {**OUT, "passed_through": CALL["passed_through"]},
        {**CALL, "n": 0},
    ],
)
def test_a_record_line_is_refused(line: dict[str, Any]) -> None:
    assert schema_errors("external-calls.schema.json", line) != []


def test_every_code_of_the_note_has_a_complete_entry() -> None:
    note = (REPO_ROOT / "docs" / "design" / "X27-external-models.md").read_text(encoding="utf-8")
    calls = {"external_descriptor", "external_calls", "external_check", "external_unit"}
    codes = {code for code, _ in re.findall(r"`(external_[a-z_]+)([(<])", note)} - calls
    assert len(codes) > 15
    for code in sorted(
        codes
        | {
            "external_parameter_out_of_range",
            "external_range_limits",
            "external_stream_unsupported",
            "port_unconnected",
        }
    ):
        entry = CATALOGUE.entry(code)
        assert entry is not None and entry.complete, code
