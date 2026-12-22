"""E-F6-11: templates flatten to stable ids and are refused typed (ADR 0065 D13).

Pure flattening here; `test_template_run.py` holds binding, the store and the run."""

from __future__ import annotations

import copy
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any, Final

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from template_support import (  # type: ignore[import-not-found]  # noqa: E402
    STAGE_PORTS,
    Library,
    element,
    fb04,
    flat,
    instance,
    plant,
    stage,
    train,
)

from openflowsheet.revision_v2 import RevisionV2Error, content_hash, parse  # noqa: E402
from openflowsheet.units_v2.templates import (  # noqa: E402
    MAX_DEPTH,
    Flattened,
    TemplateRefusedError,
    flatten,
)

MEMBERS: Final = ("instances", "connections", "specifications")


def _flatten(document: dict[str, Any], library: Library) -> Flattened:
    return flatten(document, library.read, content_hash(document))


def _refusals(document: dict[str, Any], library: Library) -> list[tuple[str, dict[str, str]]]:
    with pytest.raises(TemplateRefusedError) as refused:
        _flatten(document, library)
    return [(coded.code, dict(coded.params)) for coded in refused.value.refusals]


def _ids(document: Any) -> dict[str, list[str]]:
    return {member: sorted(e["id"] for e in document[member]) for member in MEMBERS}


def _elements(document: Any) -> dict[str, dict[str, Any]]:
    return {member: {e["id"]: e for e in document[member]} for member in MEMBERS}


# -- (1) ids ---------------------------------------------------------------------------------------


def test_a_two_level_template_flattens_to_the_hand_written_document() -> None:
    library = Library()
    document = plant(library)
    before = copy.deepcopy(document)
    found = _flatten(document, library)
    assert _elements(found.document) == _elements(flat())
    assert found.document["instances"] == flat()["instances"]
    assert found.document["connections"] == flat()["connections"]
    assert document == before  # the authored document is not written
    assert found.sources == (
        ("train", content_hash(train(library))),
        ("train/stage", content_hash(stage())),
    )


def test_flattening_again_changes_nothing() -> None:
    library = Library()
    document = plant(library)
    first, second = _flatten(document, library), _flatten(document, library)
    assert first == second
    again = flatten(first.document, library.read, content_hash(document))
    assert again.document is first.document and again.sources == ()


def test_permuted_inner_arrays_change_no_id() -> None:
    plain, permuted = Library(), Library()
    turned = train(permuted)
    extra = element(fb04(), "connections", "S1") | {"id": "S9"}
    twice = train(plain)
    twice["connections"].append(extra)
    turned["connections"].insert(0, extra)
    turned["instances"].reverse()
    documents = []
    for library, body in ((plain, twice), (permuted, turned)):
        document = plant(library)
        document["instances"][0]["template"]["revision"] = library.add(body)
        documents.append(_flatten(document, library).document)
    assert documents[0]["instances"] != documents[1]["instances"]
    assert _elements(documents[0]) == _elements(documents[1])


def test_renaming_the_outer_instance_changes_only_prefixes() -> None:
    library = Library()
    one, two = (_flatten(plant(library, name), library) for name in ("train", "B-2"))

    def renamed(value: str) -> str:
        return "B-2/" + value.removeprefix("train/") if value.startswith("train/") else value

    assert _ids(two.document) == {
        member: sorted(map(renamed, ids)) for member, ids in _ids(one.document).items()
    }
    assert [sha for _, sha in one.sources] == [sha for _, sha in two.sources]


def test_a_document_without_templates_is_returned_as_it_is() -> None:
    document = fb04()
    found = flatten(document, Library().read, content_hash(document))
    assert found.document is document and found.sources == ()


# -- parameters, ports and targets -----------------------------------------------------------------


def test_the_outermost_parameter_overrides_the_inner_value() -> None:
    library = Library()
    document = plant(library)
    value = element(fb04(), "instances", "turbine")["parameters"]["p_spec"] | {"value": 5.0e4}
    document["instances"][0]["parameters"] = {"p_out": value}
    found = _flatten(document, library).document
    turbine = element(found, "instances", "train/stage/turbine")
    assert turbine["parameters"]["p_spec"]["value"] == 5.0e4
    assert turbine["parameters"]["eta"] == stage()["instances"][0]["parameters"]["eta"]


def test_every_target_and_signal_end_is_prefixed() -> None:
    """The five target forms (ADR 0062 D10), a probe, a parameter and a specification sink."""
    library, body = Library(), stage()
    targets = {
        "a": {"variable": "S1@mixed~n[H2O]"},
        "b": {"derived": "T", "version": "1.0.0", "stream": "S1"},
        "c": {"energy": "W1"},
        "d": {"signal": "C1"},
        "e": {"object_type": "instance", "object_id": "turbine", "path": "parameters.eta"},
    }
    spec = fb04()["specifications"][0]
    body["specifications"] = [{**spec, "id": k, "target": t} for k, t in targets.items()]
    signal = {"kind": "signal", "definition": "signal-v1", "quantity_kind": "dimensionless"}
    body["connections"] = [
        {**signal, "id": "C1", "from": {"probe": targets["b"]}, "to": {"specification": "a"}},
        {
            **signal,
            "id": "C2",
            "from": {"instance": "turbine", "port": "x"},
            "to": {"instance": "turbine", "parameter": "eta"},
        },
    ]
    outer = plant(library)
    outer["instances"][0] = instance("U", library.add(body), STAGE_PORTS, {"eta": "turbine.eta"})
    outer["connections"] = [
        {
            **signal,
            "id": "C9",
            "from": {"probe": {"variable": "S9.T"}},
            "to": {"instance": "U", "parameter": "eta"},
        }
    ]
    found = _elements(_flatten(outer, library).document)
    assert {k: s["target"] for k, s in found["specifications"].items()} == {
        "U/a": {"variable": "U/S1@mixed~n[H2O]"},
        "U/b": {"derived": "T", "version": "1.0.0", "stream": "U/S1"},
        "U/c": {"energy": "U/W1"},
        "U/d": {"signal": "U/C1"},
        "U/e": {"object_type": "instance", "object_id": "U/turbine", "path": "parameters.eta"},
    }
    ends = {k: (c["from"], c["to"]) for k, c in found["connections"].items()}
    assert ends == {
        "C9": ({"probe": {"variable": "S9.T"}}, {"instance": "U/turbine", "parameter": "eta"}),
        "U/C1": (
            {"probe": {"derived": "T", "version": "1.0.0", "stream": "U/S1"}},
            {"specification": "U/a"},
        ),
        "U/C2": (
            {"instance": "U/turbine", "port": "x"},
            {"instance": "U/turbine", "parameter": "eta"},
        ),
    }


def test_the_longest_inner_id_that_fits_is_the_exposed_one() -> None:
    library, body = Library(), stage()
    first = body["instances"][0]
    body["instances"] = [first | {"id": "T"}, first | {"id": "T.1"}]
    document = plant(library)
    ports = {"outlet": "T.1.outlet", "other": "T.2.outlet"}
    document["instances"][0] = instance("train", library.add(body), ports, {})
    (s2,) = _flatten(document, library).document["connections"]
    assert s2["from"] == {"instance": "train/T.1", "port": "outlet"}
    s2 = document["connections"][0]
    s2["from"]["port"] = "other"
    (s2,) = _flatten(document, library).document["connections"]
    assert s2["from"] == {"instance": "train/T", "port": "2.outlet"}


# -- (2) refusals ----------------------------------------------------------------------------------


def test_a_missing_revision_is_template_unavailable() -> None:
    library = Library()
    document = plant(library)
    sha = document["instances"][0]["template"]["revision"]
    del library[sha]
    assert _refusals(document, library) == [("template_unavailable", {"revision": sha})]


def test_a_template_that_holds_itself_is_a_cycle() -> None:
    """A hash cannot be inside its own preimage, so the store here answers for it."""
    library, sha = Library(), "a" * 64
    document = plant(library)
    document["instances"][0]["template"]["revision"] = sha
    library[sha] = document
    assert _refusals(document, library) == [("template_cycle", {"revision": sha})]
    root = content_hash(document)
    document["instances"][0]["template"]["revision"] = root
    with pytest.raises(TemplateRefusedError) as refused:
        flatten(document, library.read, root)
    assert [str(c.params["revision"]) for c in refused.value.refusals] == [root]


def test_a_cycle_through_a_second_template() -> None:
    library, one, two = Library(), "a" * 64, "b" * 64
    document = plant(library)
    for sha, other in ((one, two), (two, one)):
        library[sha] = plant(library)
        library[sha]["instances"][0]["template"]["revision"] = other
    document["instances"][0]["template"]["revision"] = one
    assert _refusals(document, library) == [("template_cycle", {"revision": one})]


def _nested(library: Library, depth: int) -> dict[str, Any]:
    """A flowsheet whose template instances nest `depth` deep, each named `t`."""
    body, ports = stage(), {"outlet": "turbine.outlet"}
    for _ in range(depth):
        outer = stage()
        outer["instances"] = [instance("t", library.add(body), ports, {})]
        body, ports = outer, {"outlet": "t.outlet"}
    return body


def test_depth_8_flattens_and_9_is_refused() -> None:
    library = Library()
    found = _flatten(_nested(library, MAX_DEPTH), library)
    assert _ids(found.document)["instances"] == ["t/" * 8 + "turbine"]
    assert [path for path, _ in found.sources] == ["/".join("t" * n) for n in range(1, 9)]
    construct = "template_depth:" + "/".join("t" * 9)
    assert _refusals(_nested(library, MAX_DEPTH + 1), library) == [
        ("construct_unavailable", {"construct": construct, "foundation": "design-lane"})
    ]


def _outer_port(document: dict[str, Any], library: Library) -> None:
    document["connections"][0]["from"]["port"] = "stage.outlet"


def _exposed_port(document: dict[str, Any], library: Library) -> None:
    document["instances"][0]["template"]["ports"]["outlet"] = "turbine.outlet"


def _nested_port(document: dict[str, Any], library: Library) -> None:
    document["instances"][0]["template"]["ports"]["outlet"] = "stage.drain"


def _outer_parameter(document: dict[str, Any], library: Library) -> None:
    turbine = element(fb04(), "instances", "turbine")
    document["instances"][0]["parameters"] = {"eta": turbine["parameters"]["eta"]}


def _exposed_parameter(document: dict[str, Any], library: Library) -> None:
    document["instances"][0]["template"]["parameters"]["q"] = "nobody.eta"


def _specification(document: dict[str, Any], library: Library) -> None:
    (spec,) = fb04()["specifications"]
    target = {"variable": "train/S1@mixed~n[H2O]"}
    document["specifications"] = [{**spec, "id": "outer", "target": target}]


def _probe(document: dict[str, Any], library: Library) -> None:
    document["connections"].append(
        {
            "id": "C1",
            "kind": "signal",
            "from": {"probe": {"variable": "train/stage/turbine~W[work]"}},
            "to": {"instance": "train", "parameter": "p_out"},
            "definition": "signal-v1",
            "quantity_kind": "pressure",
        }
    )


def _model(document: dict[str, Any], library: Library) -> None:
    document["instances"][0]["model"]["id"] = "std.turbine"


def _references(document: dict[str, Any], library: Library) -> None:
    document["instances"][0]["references"] = ["r"]


def _unavailable(construct: str, foundation: str = "design-lane") -> tuple[str, dict[str, str]]:
    return "construct_unavailable", {"construct": construct, "foundation": foundation}


REFUSED: Final[dict[str, tuple[Callable[..., None], tuple[str, dict[str, str]]]]] = {
    "outer-port": (
        _outer_port,
        ("template_port_unknown", {"instance": "train", "port": "stage.outlet"}),
    ),
    "exposed-port": (
        _exposed_port,
        ("template_port_unknown", {"instance": "train", "port": "outlet"}),
    ),
    "nested-port": (
        _nested_port,
        ("template_port_unknown", {"instance": "train", "port": "outlet"}),
    ),
    "outer-parameter": (
        _outer_parameter,
        ("parameter_unsupported", {"instance": "train", "parameter": "eta"}),
    ),
    "exposed-parameter": (
        _exposed_parameter,
        ("parameter_unsupported", {"instance": "train", "parameter": "q"}),
    ),
    "specification-target": (
        _specification,
        ("specification_target_unknown", {"specification": "outer"}),
    ),
    "probe-target": (_probe, ("specification_target_unknown", {"specification": "C1"})),
    "model": (_model, ("model_unsupported", {"instance": "train", "model": "std.turbine"})),
    "references": (_references, _unavailable("references:train", "F6")),
}


@pytest.mark.parametrize("name", sorted(REFUSED))
def test_a_name_the_template_does_not_expose_is_refused(name: str) -> None:
    change, refusal = REFUSED[name]
    library = Library()
    document = plant(library)
    change(document, library)
    codes = _refusals(document, library)
    assert refusal in codes
    # an exposure that does not resolve also leaves the outer connection on it without a port
    assert set(code for code, _ in codes) == {refusal[0]}


def test_a_connection_to_an_inner_id_is_the_schema_s_refusal() -> None:
    """No authored id holds `/`, so a flattened instance cannot be named at a connection's end."""
    document = plant(Library())
    document["connections"][0]["from"]["instance"] = "train/stage"
    with pytest.raises(RevisionV2Error) as refused:
        parse(document)
    assert refused.value.coded.code == "schema_invalid"
    assert refused.value.coded.params["pointer"].startswith("/connections/0")


FOREIGN: Final[dict[str, tuple[str, Any]]] = {
    "convention": ("convention", "native"),
    "component_set": ("component_set", {"components": [], "parameter_sets": []}),
    "materials": ("materials", {"thermal_coordinate": "T", "definitions": []}),
    "reaction_sets": ("reaction_sets", [{"id": "r", "reactions": []}]),
    "property_methods": ("property_methods", {"default": "other", "overrides": []}),
}


@pytest.mark.parametrize("member", sorted(FOREIGN))
def test_a_template_of_another_document_wide_member_is_refused(member: str) -> None:
    key, value = FOREIGN[member]
    library, body = Library(), stage()
    body[key] = value
    document = plant(library)
    document["instances"][0] = instance("train", library.add(body), STAGE_PORTS, {})
    assert _refusals(document, library) == [_unavailable(f"template_{member}:train")]


def test_a_template_s_section_is_refused() -> None:
    library, body = Library(), stage()
    body["sections"] = {"ext.notes": {"schema": "ext.notes-v1", "body": {}}}
    document = plant(library)
    document["instances"][0] = instance("train", library.add(body), STAGE_PORTS, {})
    assert _refusals(document, library) == [_unavailable("section:ext.notes", "F6")]


# -- the schema's closed shape ---------------------------------------------------------------------


def _slots(sha: str) -> dict[str, Any]:
    full = {"revision": sha, "ports": {"a": "b.c"}, "parameters": {}}
    return {
        "empty": {},
        "no-ports": {k: v for k, v in full.items() if k != "ports"},
        "extra": {**full, "version": "1"},
        "not-a-hash": {**full, "revision": "stage"},
        "no-dot": {**full, "ports": {"a": "b"}},
        "path-name": {**full, "ports": {"a/b": "b.c"}},
    }


@pytest.mark.parametrize("name", sorted(_slots("a" * 64)))
def test_the_schema_closes_the_template_slot(name: str) -> None:
    document = plant(Library())
    parse(document)
    document["instances"][0]["template"] = _slots("a" * 64)[name]
    with pytest.raises(RevisionV2Error) as refused:
        parse(document)
    assert refused.value.coded.params["pointer"].startswith("/instances/0/template")
