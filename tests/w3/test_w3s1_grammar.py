"""W3-WO2a (ADR 0065 Amendment 9 row 1): the reaction path and the parameter grammar.

The test-only unit `x.probe_reactor` (`probe_reactor.py`: `std.valve` plus `reactions:
{multiplicity: 1}`, an extent `xi` indexed by `reaction`, the component parameter `key` and the
carried-indexed parameter `split`) is served to the v2-compiled route by an extension package; a
second descriptor `x.probe_reactor_many` declares `multiplicity: "many"` and no `key` (9-2 allows
`values_from` only at multiplicity 1), so `duplicate` is refused alone. The revision is W3.1a's
pyrolysis: feed 6 (EDC at 515.15 K, 26 atm) -> probe -> sink on the five W3 records with
`cubic.pr-v1`, reaction set `rs` with `r` = EDC -> VC + HCl.

- Each refusal of 9-1 to 9-3 through `run_v2_compiled`, exact code and params: `references_invalid`
  x 5 reasons, `parameter_quantity_invalid` x 4, `parameter_missing` x 2,
  `construct_unavailable(parameter_index:..., F6)` (two substreams; since FIT-1 below admission
  only).
- E-F6-17 (9-4): a coefficient -1 -> -2 moves `configuration_sha256` and `model_version`; a split
  value 1 -> 0.5 moves only `constants_sha256`; a renamed map key and a changed `key` move
  `configuration_sha256`.
- The binding's reactions and parameter ids reach the compiled problem; `_owned_variables` reads
  the reactions; admission admits the referenced set (`units_v2.binding._unbuilt` narrowed).
- E-F2-5's two new shapes, `<U>~p[<name>][<c>]` and `<U>~xi[<r>]`, round-trip in `vid_parse`.
- Every built-in `std.*` manifest is valid under the new rules.
"""

from __future__ import annotations

import copy
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any, Final

import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests" / "f4"))
sys.path.insert(0, str(ROOT / "tests"))

import probe_reactor  # noqa: E402
from compose_support import stack  # type: ignore[import-not-found]  # noqa: E402
from f2.vid_parse import parse_vid  # noqa: E402
from test_w3_pr_states import (  # noqa: E402
    _connection,
    _feed,
    _instance,
    _quantity,
    _sink,
    revision,
)

from openflowsheet.application import v2_compiled_run as route  # noqa: E402
from openflowsheet.application.v2_compiled_run import (  # noqa: E402
    V2RunRefusedError,
    run_v2_compiled,
)
from openflowsheet.canonical import constants_sha256  # noqa: E402
from openflowsheet.compile.structure_v2 import configuration_sha256  # noqa: E402
from openflowsheet.material.vid import VariableId  # noqa: E402
from openflowsheet.messages.catalogue import CATALOGUE  # noqa: E402
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1  # noqa: E402
from openflowsheet.records.lock import data_lock_sha256  # noqa: E402
from openflowsheet.registry import (  # noqa: E402
    Coded,
    ExtensionPackage,
    Registry,
    default_registry,
    discovery,
)
from openflowsheet.revision_v2 import parse  # noqa: E402
from openflowsheet.units_v2 import binding as unit_binding  # noqa: E402
from openflowsheet.units_v2.manifest import manifest_problem  # noqa: E402

MODEL: Final = probe_reactor.MODEL_ID
MANY: Final = f"{MODEL}_many"
COMPONENTS: Final = ("C2H4", "Cl2", "EDC", "VC", "HCl")
#: W3.1a's pyrolysis reaction EDC -> VC + HCl (ADR 0062 D11's `[p, q]`).
PYROLYSIS: Final = {"EDC": [-1, 1], "VC": [1, 1], "HCl": [1, 1]}


def _many() -> dict[str, Any]:
    document = copy.deepcopy(probe_reactor.DESCRIPTOR)
    document["id"] = MANY
    document["implementation"]["factory"]["key"] = MANY
    payload = document["payload"]
    payload["reactions"] = {"multiplicity": "many"}
    payload["parameters"] = [p for p in payload["parameters"] if p["name"] != "key"]
    return document


def _registry() -> Registry:
    package = ExtensionPackage(
        distribution="x-dist",
        distribution_version="1.0.0",
        entry_point="x",
        import_root=probe_reactor.HERE,
        document={
            "package_format": "openflowsheet-extension-package-v1",
            "namespace": "x",
            "descriptors": [copy.deepcopy(probe_reactor.DESCRIPTOR), _many()],
        },
    )
    registry = Registry.build(builtin_tables=discovery.builtin_tables(), packages=[package])
    assert registry.quarantined == (), registry.quarantined
    return registry


@pytest.fixture(scope="module")
def registry() -> Registry:
    return _registry()


@pytest.fixture
def served(registry: Registry, monkeypatch: pytest.MonkeyPatch) -> Registry:
    """The probe's registry, served to the route and to admission."""
    monkeypatch.setattr(route, "default_registry", lambda: registry)
    monkeypatch.setattr(unit_binding, "_registry", lambda _=None: registry)
    return registry


def _fraction(value: float) -> dict[str, Any]:
    return _quantity("dimensionless", "1", value, [0] * 7, "split fraction")


def _document(
    model: str = MODEL,
    references: list[str] | None = None,
    reaction_sets: list[dict[str, Any]] | None = None,
    components: tuple[str, ...] = COMPONENTS,
    **parameters: Any,
) -> dict[str, Any]:
    """Feed 6 -> the probe `R` -> sink, `R` referencing `references` (default `["rs"]`)."""
    feed, amounts = _feed(6, components)
    values: dict[str, Any] = {
        "p_spec": _quantity("pressure", "Pa", 2634450.0, [-1, 1, -2, 0, 0, 0, 0], "26 atm"),
        "split": {c: _fraction(1.0) for c in components},
    }
    if model == MODEL:
        values["key"] = "EDC"
    values.update(parameters)
    reactor = _instance("R", model, "reactor", {k: v for k, v in values.items() if v is not None})
    reactor["references"] = ["rs"] if references is None else references
    document = revision(
        "w3-wo2a",
        [feed, reactor, _sink(7)],
        [
            _connection("S6", ("f6", "outlet"), ("R", "inlet")),
            _connection("S7", ("R", "outlet"), ("k7", "inlet")),
        ],
        amounts,
        components,
    )
    document["reaction_sets"] = [_set("rs", PYROLYSIS)] if reaction_sets is None else reaction_sets
    return document


def _set(ident: str, *stoichiometries: dict[str, list[int]], ids: tuple[str, ...] = ()) -> dict:
    return {
        "id": ident,
        "reactions": [
            {
                "id": (ids or tuple(f"r{j}" if j else "r" for j in range(len(stoichiometries))))[j],
                "stoichiometry": dict(s),
                "scope": ["mixed"],
            }
            for j, s in enumerate(stoichiometries)
        ],
    }


def _refusals(document: dict[str, Any]) -> list[Coded]:
    with pytest.raises(V2RunRefusedError) as refused:
        run_v2_compiled(document, stack(), F6_COMPILED_V1)
    return list(refused.value.refusals)


def _invalid(reason: str) -> Coded:
    return Coded("references_invalid", {"instance": "R", "reason": reason})


def _quantity_invalid(parameter: str) -> Coded:
    return Coded("parameter_quantity_invalid", {"instance": "R", "parameter": parameter})


def _missing(parameter: str) -> Coded:
    return Coded("parameter_missing", {"instance": "R", "parameter": parameter})


# -- the manifests ----------------------------------------------------------------------------


def test_every_std_manifest_and_both_probes_are_valid(registry: Registry) -> None:
    units = unit_binding.v2_units(registry)
    std = [entry for (ident, _), entry in units.items() if ident.startswith("std.")]
    # W3-WO2b: `std.conversion_reactor`; W3-WO3b: the separator; F6-WO7b1: `std.pid`;
    # X13-UNITS: the four reactors; TX-WO4: the two dynamic units
    assert len(std) == 20
    for entry in [*std, units[(MODEL, "1.0.0")], units[(MANY, "1.0.0")]]:
        assert manifest_problem(entry.document["payload"]) is None, entry.id


def test_references_invalid_is_catalogued() -> None:
    entry = CATALOGUE.entry("references_invalid")
    assert (entry.family, entry.kind, tuple(entry.args)) == (
        "refusal",
        "input",
        ("instance", "reason"),
    )


# -- 9-1: references_invalid, one reason each ------------------------------------------------


REFERENCES: Final[dict[str, Callable[[], dict[str, Any]]]] = {
    "unknown": lambda: _document(references=["rs", "absent"]),
    "count": lambda: _document(model=MANY, references=[], reaction_sets=[]),
    "duplicate": lambda: _document(
        model=MANY,
        references=["rs", "rs2"],
        reaction_sets=[_set("rs", PYROLYSIS), _set("rs2", PYROLYSIS)],
    ),
    "not_carried": lambda: _document(
        components=("C2H4", "Cl2", "EDC", "HCl"),
    ),
    "one_sided": lambda: _document(
        reaction_sets=[_set("rs", {"EDC": [-1, 1], "Cl2": [-1, 1]})],
    ),
}


@pytest.mark.parametrize("reason", list(REFERENCES))
def test_references_invalid(served: Registry, reason: str) -> None:
    assert _refusals(REFERENCES[reason]()) == [_invalid(reason)]


# -- 9-2 and 9-3: the parameters -------------------------------------------------------------


QUANTITY_INVALID: Final[dict[str, tuple[dict[str, Any], str]]] = {
    "key a product": ({"key": "VC"}, "key"),
    "key no component": ({"key": "N2"}, "key"),
    "key a quantity": ({"key": _fraction(1.0)}, "key"),
    "a member naming no carried amount": (
        {"split": {**{c: _fraction(1.0) for c in COMPONENTS}, "N2": _fraction(1.0)}},
        "split[N2]",
    ),
}


@pytest.mark.parametrize("case", list(QUANTITY_INVALID))
def test_parameter_quantity_invalid(served: Registry, case: str) -> None:
    parameters, name = QUANTITY_INVALID[case]
    assert _refusals(_document(**parameters)) == [_quantity_invalid(name)]


def test_parameter_missing_a_carried_member(served: Registry) -> None:
    split = {c: _fraction(1.0) for c in COMPONENTS if c != "VC"}
    assert _refusals(_document(split=split)) == [_missing("split[VC]")]


def test_parameter_missing_a_scalar(served: Registry) -> None:
    assert _refusals(_document(p_spec=None)) == [_missing("p_spec")]


def test_two_substreams_are_construct_unavailable(served: Registry) -> None:
    """The reactor's outlet S7 (to the sink) on a second definition with two substreams; the
    feed's S6 keeps the one-substream definition (`std.feed` reads one substream)."""
    document = _document()
    (definition,) = document["materials"]["definitions"]
    (mixed,) = definition["substreams"]
    split = copy.deepcopy(definition)
    split["id"] = "vcm2"
    split["substreams"] = [
        {**copy.deepcopy(mixed), "id": "mixed", "components": ["C2H4", "Cl2", "EDC"]},
        {**copy.deepcopy(mixed), "id": "other", "components": ["VC", "HCl"]},
    ]
    document["materials"]["definitions"].append(split)
    (s7,) = [c for c in document["connections"] if c["id"] == "S7"]
    s7["definition"] = "vcm2"
    refused = Coded("construct_unavailable", {"construct": "substreams:vcm2", "foundation": "X19"})
    assert _refusals(document) == [refused]  # FIT-1 F1: admission, before the compiler
    parsed = parse(document)
    material = route._material(parsed, stack(), route.energy_scales(F6_COMPILED_V1.as_document()))
    expected = Coded(
        "construct_unavailable", {"construct": "parameter_index:R.split", "foundation": "F6"}
    )
    with pytest.raises(V2RunRefusedError) as below:  # the compiler's own refusal, still there
        topology = route._topology(parsed, material)
        lock = data_lock_sha256(material.lock.document)
        route._compile(parsed, topology, material.fresh(), lock)
    assert list(below.value.refusals) == [expected]


def test_a_scope_of_an_unused_substream_is_construct_unavailable(served: Registry) -> None:
    """FIT-2: the validator takes a scope from a definition that no connection uses; the run reads
    no scope, so a reaction would act in `mixed` without a word."""
    document = _document()
    (definition,) = document["materials"]["definitions"]
    unused = copy.deepcopy(definition)
    unused["id"] = "unused"
    unused["substreams"][0]["id"] = "elsewhere"
    document["materials"]["definitions"].append(unused)
    (reaction_set,) = document["reaction_sets"]
    for reaction in reaction_set["reactions"]:
        reaction["scope"] = ["elsewhere"]
    refused = Coded(
        "construct_unavailable",
        {"construct": f"reaction_scope:{reaction_set['id']}", "foundation": "X19"},
    )
    assert _refusals(document) == [refused]


# -- the admitted path ------------------------------------------------------------------------


def _compiled(document: dict[str, Any]) -> Any:
    parsed = parse(document)
    assert unit_binding.admit(parsed) == ()
    material = route._material(parsed, stack(), route.energy_scales(F6_COMPILED_V1.as_document()))
    topology = route._topology(parsed, material)
    lock = data_lock_sha256(material.lock.document)
    return route._compile(parsed, topology, material.fresh(), lock)


def test_the_binding_carries_the_reaction_and_the_compiled_ids(served: Registry) -> None:
    compiled = _compiled(_document())
    assert "R~xi[r]" in compiled.spec.variable_ids
    assert [p for p in compiled.spec.parameter_ids if p.startswith("R~p[split]")] == [
        f"R~p[split][{c}]" for c in COMPONENTS
    ]
    assert "R~p[p_spec]" in compiled.spec.parameter_ids
    assert {f"R.mole[{c}]" for c in COMPONENTS} <= set(compiled.spec.equation_ids)
    owned = unit_binding._owned_variables(
        _document()["instances"][1],
        served.resolve("unit_model", MODEL, "1.0.0").document["payload"],
        _document(),
        served,
    )
    assert owned == frozenset({"R~xi[r]"})


def test_e_f6_17_the_reaction_path(served: Registry) -> None:
    base = _document()
    compiled = _compiled(base)

    def constants(c: Any) -> str:
        return constants_sha256(c.spec.parameters, c.spec.parameter_ids)

    coefficient = _document(reaction_sets=[_set("rs", {**PYROLYSIS, "EDC": [-2, 1]})])
    moved = _compiled(coefficient)
    assert configuration_sha256(coefficient) != configuration_sha256(base)
    assert moved.model_version != compiled.model_version
    half = _document(split={**{c: _fraction(1.0) for c in COMPONENTS}, "EDC": _fraction(0.5)})
    other = _compiled(half)
    assert configuration_sha256(half) == configuration_sha256(base)
    assert other.model_version == compiled.model_version
    assert constants(other) != constants(compiled)
    renamed = copy.deepcopy(base)
    split = renamed["instances"][1]["parameters"]["split"]
    split["N2"] = split.pop("VC")
    assert configuration_sha256(renamed) != configuration_sha256(base)
    # a changed `key`, both admitted: W3.1a's chlorination C2H4 + Cl2 -> EDC
    chlorination = [_set("rs", {"C2H4": [-1, 1], "Cl2": [-1, 1], "EDC": [1, 1]})]
    on_c2h4 = _document(key="C2H4", reaction_sets=chlorination)
    on_cl2 = _document(key="Cl2", reaction_sets=copy.deepcopy(chlorination))
    assert configuration_sha256(on_c2h4) != configuration_sha256(on_cl2)
    assert _compiled(on_c2h4).model_version != _compiled(on_cl2).model_version


# -- E-F2-5 ------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("vid", "text"),
    [
        (VariableId(("R",), "p", ("split_top", "VC")), "R~p[split_top][VC]"),
        (VariableId(("R",), "xi", ("r",)), "R~xi[r]"),
    ],
)
def test_the_two_new_id_shapes_round_trip(vid: VariableId, text: str) -> None:
    assert vid.render() == text
    assert parse_vid(text) == vid


def test_admission_admits_the_referenced_set_only(served: Registry) -> None:
    document = _document()
    document["reaction_sets"].append(_set("spare", PYROLYSIS))
    assert unit_binding.admit(parse(document)) == (
        Coded("construct_unavailable", {"construct": "reaction_set:spare", "foundation": "F6"}),
    )
    assert default_registry() is not served
