"""The structure document v2 and the v2-compiled `model_version` (ADR 0065 D3).

v1's five members with `structure_schema: "compiled-problem-structure-v2"`, plus `sources`: a list
of `[role, id, sha256]` sorted by (role, id) in UTF-8 bytes. The roles:

- `compiler` (id `openflowsheet.units_v2`): ADR 0060 D3's self-hash over `COMPILER_MODULES`, the
  declared module set of the v2 compiler. `tests/f6/test_structure_v2.py` holds it equal to the
  intra-package import closure of `units_v2/compile.py` (D3's completeness check, by F0's AST
  import scan) and asserts it holds `material/{model,point_solve,scales}.py` (F4 review F-5).
- `configuration` (id `""`): `configuration_sha256`, v1's constants rule applied to v2.
- `data_lock` (id `""`): the run's `data_lock_sha256` (ADR 0061 D10).
- `definition`: each connection-definition id and its `definition_sha256`.
- `expression`, `template`: each expression document's and each flattened instance's SHA (D12,
  D13; F6-WO3 and F6-WO8 build them, the compiler refuses them until then).
- `unit`: each instance path and its `declaration_sha256`.

A dynamic problem's document has one member more, `differential_map` (ADR 0066 D4): the pairs of
differential row and column in `equation_ids` order. A steady problem's has none.

`model_version = FSR2-<configuration_sha256[:12]>@sha256(structure document v2)`. `canonical.py`
is not edited: v1's structure document and its digest stay where they are.

**The configuration source.** v1's rule (`models/revision_flowsheet.py` `configuration_sha256`) is
"the revision minus every pinned value": what selects expressions or ids, never what is pinned in
`constants_sha256`. Applied to a v2 revision (DECISION F6-S1-2): the document without its identity
and prose members (`revision_id`, `parent_revision`, `content_hash`, `title`, `description`,
`provenance`), each instance parameter reduced to its quantity kind (the value and its unit are
the pin; a structural parameter's value re-enters through the unit's declaration; a choice
parameter's string, LINE07-X08 ruling 6, and a component parameter's, ADR 0065 Amendment 9-2, stay
as given: they select rows, they pin nothing; a carried-indexed parameter's map, Amendment 9-4, is
reduced to its keys, each value to its kind: which amounts are split selects rows), and each
specification without `value`, `bounds`, `unit`, `tolerance`, `provenance` and `notes` (its target
and kind stay: a target kind or quantity selects a row). An instance and a connection keep only
the members that select rows or ids (`_INSTANCE_MEMBERS`, `_CONNECTION_MEMBERS`), and a `sections`
entry only its `schema` (ADR 0065 D3, Amended SL-20 F-6): an instance's role, notes and description,
a connection's notes and description, and a section's body are descriptive (ADR 0054 D2). The
lists are written as what stays, so the role's name is not written here (V03.A31 (a) as restated:
no file under `compile/` names it); `tests/test_f8_fr2.py` holds them, with the descriptive
members, equal to the v2 schema's member sets, so a new schema member fails until it is classed.
A stoichiometric coefficient, a `phase_order_keys` entry and the wiring of energy and signal
connections stay, so each moves it.
"""

from __future__ import annotations

import copy
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Any, Final

from openflowsheet.canonical import document_sha256, model_version
from openflowsheet.registry.selfhash import self_sha256
from openflowsheet.serialize import differential_map_document

if TYPE_CHECKING:
    from openflowsheet.compile.spec import ProblemSpec

__all__ = [
    "COMPILER_ID",
    "COMPILER_MODULES",
    "LABEL_SCHEME",
    "ROLES",
    "STRUCTURE_SCHEMA_V2",
    "check_structure_sources",
    "compiler_sha256",
    "configuration_document",
    "configuration_sha256",
    "spec_model_version",
    "spec_structure",
    "structure_document_v2",
    "v2_model_version",
]

STRUCTURE_SCHEMA_V2: Final = "compiled-problem-structure-v2"
COMPILER_ID: Final = "openflowsheet.units_v2"
#: D3's label: `FSR2-<configuration_sha256[:12]>`.
LABEL_SCHEME: Final = "FSR2"
ROLES: Final = (
    "compiler",
    "configuration",
    "data_lock",
    "definition",
    "expression",
    "template",
    "unit",
)

#: The v2 compiler's declared module set (import-root-relative POSIX paths): the intra-package
#: import closure of `openflowsheet/units_v2/compile.py`. An edit to any of these moves every v2
#: `model_version` (ADR 0065 risk 4, by design; LINE07 slice I6).
COMPILER_MODULES: Final[tuple[str, ...]] = (
    "openflowsheet/canonical.py",
    "openflowsheet/compile/spec.py",
    "openflowsheet/compile/structure_v2.py",
    "openflowsheet/compiled.py",
    "openflowsheet/material/basis.py",
    "openflowsheet/material/definitions.py",
    "openflowsheet/material/layout.py",
    "openflowsheet/material/model.py",
    "openflowsheet/material/opening.py",
    "openflowsheet/material/phase_id.py",
    "openflowsheet/material/point_eval.py",
    "openflowsheet/material/point_solve.py",
    "openflowsheet/material/reacted.py",
    "openflowsheet/material/scales.py",
    "openflowsheet/material/state.py",
    "openflowsheet/material/vid.py",
    "openflowsheet/messages/catalogue.py",
    "openflowsheet/messages/template.py",
    "openflowsheet/messages/yaml_io.py",
    "openflowsheet/methods/compose.py",
    "openflowsheet/methods/convention.py",
    "openflowsheet/methods/cubic_pr.py",
    "openflowsheet/methods/delegated_face.py",
    "openflowsheet/methods/description.py",
    "openflowsheet/methods/isotherm.py",
    "openflowsheet/methods/legacy_adapters/__init__.py",
    "openflowsheet/methods/lock_view.py",
    "openflowsheet/methods/native.py",
    "openflowsheet/methods/phase_model.py",
    "openflowsheet/methods/vocabulary.py",
    "openflowsheet/methods/wilson_k.py",
    "openflowsheet/phase/entering.py",
    "openflowsheet/phase/exclusion.py",
    "openflowsheet/phase/fixed_set.py",
    "openflowsheet/phase/flash.py",
    "openflowsheet/phase/indicators.py",
    "openflowsheet/phase/labels.py",
    "openflowsheet/phase/lockstep.py",
    "openflowsheet/phase/multiphase.py",
    "openflowsheet/phase/order.py",
    "openflowsheet/phase/pure_saturation.py",
    "openflowsheet/phase/rachford_rice.py",
    "openflowsheet/phase/reactive.py",
    "openflowsheet/phase/reuse.py",
    "openflowsheet/phase/stability.py",
    "openflowsheet/phase/trials.py",
    "openflowsheet/phase/types.py",
    "openflowsheet/reaction/__init__.py",
    "openflowsheet/reaction/conserved.py",
    "openflowsheet/reaction/controls.py",
    "openflowsheet/reaction/descent.py",
    "openflowsheet/reaction/enthalpy.py",
    "openflowsheet/reaction/equilibrium.py",
    "openflowsheet/reaction/fixed.py",
    "openflowsheet/reaction/response.py",
    "openflowsheet/reaction/slots.py",
    "openflowsheet/reaction/state.py",
    "openflowsheet/reaction/steps.py",
    "openflowsheet/reaction/structure.py",
    "openflowsheet/registry/__init__.py",
    "openflowsheet/registry/capability.py",
    "openflowsheet/registry/descriptor.py",
    "openflowsheet/registry/discovery.py",
    "openflowsheet/registry/legacy.py",
    "openflowsheet/registry/selfhash.py",
    "openflowsheet/registry/snapshot.py",
    "openflowsheet/registry/tokens.py",
    "openflowsheet/resources.py",
    "openflowsheet/schema_check.py",
    "openflowsheet/serialize.py",
    "openflowsheet/thermo/__init__.py",
    "openflowsheet/units/__init__.py",
    "openflowsheet/units_v2/compile.py",
    "openflowsheet/units_v2/cosimulation.py",
    "openflowsheet/units_v2/energy.py",
    "openflowsheet/units_v2/forms.py",
    "openflowsheet/units_v2/holdups.py",
    "openflowsheet/units_v2/manifest.py",
    "openflowsheet/units_v2/manifest_holdups.py",
    "openflowsheet/units_v2/nodes.py",
    "openflowsheet/units_v2/points.py",
    "openflowsheet/units_v2/rates.py",
    "openflowsheet/units_v2/reacting.py",
    "openflowsheet/units_v2/routing.py",
    "openflowsheet/units_v2/signals.py",
    "openflowsheet/units_v2/types.py",
    "openflowsheet/units_v2/unit_blocks.py",
)

#: The v2 revision's members that are identity or prose, not configuration.
_DROPPED_MEMBERS: Final = (
    "revision_id",
    "parent_revision",
    "content_hash",
    "title",
    "description",
    "provenance",
)
#: What an instance, a connection and a `sections` entry keep (ADR 0065 D3, Amended SL-20 F-6):
#: every v2 schema member but the descriptive ones, which no solver or verifier code reads (ADR
#: 0054 D2) and which so select no row or id.
_INSTANCE_MEMBERS: Final = ("id", "model", "parameters", "references", "template", "policy")
_CONNECTION_MEMBERS: Final = (
    "id",
    "kind",
    "from",
    "to",
    "definition",
    "quantity_kind",
    "phase_assertion",
    "phase_capability",
    "initialization_hint",
)
_SECTION_MEMBERS: Final = ("schema",)
#: A specification's pinned members (its value, bounds, the unit they are written in, and the
#: check tolerance) and its prose.
_DROPPED_SPECIFICATION: Final = ("value", "bounds", "unit", "tolerance", "provenance", "notes")


def _import_root() -> Path:
    return Path(__file__).resolve().parents[2]


def compiler_sha256(modules: Iterable[str] = COMPILER_MODULES, root: Path | None = None) -> str:
    """ADR 0060 D3's self-hash of the v2 compiler's module set (below the import root)."""
    return self_sha256(root or _import_root(), modules)


def configuration_document(revision: Mapping[str, Any]) -> dict[str, Any]:
    """The v2 revision document minus every pinned value (module docstring)."""
    document = {
        key: copy.deepcopy(value) for key, value in revision.items() if key not in _DROPPED_MEMBERS
    }
    for instance in document.get("instances", []):
        instance["parameters"] = {
            name: _configuration_value(quantity)
            for name, quantity in instance.get("parameters", {}).items()
        }
    for key, kept in (("instances", _INSTANCE_MEMBERS), ("connections", _CONNECTION_MEMBERS)):
        if key in document:
            document[key] = [_kept(element, kept) for element in document[key]]
    if "sections" in document:
        document["sections"] = {
            namespace: _kept(section, _SECTION_MEMBERS)
            for namespace, section in document["sections"].items()
        }
    document["specifications"] = [
        {key: value for key, value in specification.items() if key not in _DROPPED_SPECIFICATION}
        for specification in document.get("specifications", [])
    ]
    return document


def _kind(quantity: Mapping[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in quantity.items() if key == "kind"}


def _configuration_value(value: Any) -> Any:
    """An instance parameter's value in the configuration source: a string as given, a quantity
    reduced to its kind, a carried-indexed map (Amendment 9-3's arm: every member a quantity) to
    its keys, each with its quantity's kind (Amendment 9-4)."""
    if isinstance(value, str):
        return value
    if value and all(isinstance(member, Mapping) for member in value.values()):
        return {key: _kind(member) for key, member in value.items()}
    return _kind(value)


def _kept(element: Mapping[str, Any], members: Sequence[str]) -> dict[str, Any]:
    return {key: value for key, value in element.items() if key in members}


def configuration_sha256(revision: Mapping[str, Any]) -> str:
    """D3's `configuration` source: `document_sha256` of `configuration_document(revision)`."""
    return document_sha256(configuration_document(revision))


def _utf8(text: str) -> bytes:
    return text.encode("utf-8")


def structure_document_v2(
    variable_ids: Sequence[str],
    equation_ids: Sequence[str],
    parameter_ids: Sequence[str],
    row_accumulation: Mapping[str, str],
    sources: Iterable[tuple[str, str, str]],
) -> dict[str, object]:
    """D3's structure document v2: v1's five members (schema tag v2) and `sources`, sorted by
    (role, id) in UTF-8 bytes. A role outside `ROLES` or a repeated (role, id) is refused."""
    found = sorted(sources, key=lambda source: (_utf8(source[0]), _utf8(source[1])))
    for role, _, _ in found:
        if role not in ROLES:
            raise ValueError(f"{role!r} is not a structure source role (ADR 0065 D3)")
    keys = [(role, identifier) for role, identifier, _ in found]
    if len(set(keys)) != len(keys):
        raise ValueError("a structure source (role, id) appears twice")
    return {
        "structure_schema": STRUCTURE_SCHEMA_V2,
        "variable_ids": list(variable_ids),
        "equation_ids": list(equation_ids),
        "parameter_ids": list(parameter_ids),
        "row_accumulation": dict(row_accumulation),
        "sources": [list(source) for source in found],
    }


def v2_model_version(configuration_sha: str, structure: Mapping[str, object]) -> str:
    """`FSR2-<configuration_sha256[:12]>@sha256(structure document v2)` (D3)."""
    return model_version(f"{LABEL_SCHEME}-{configuration_sha[:12]}", document_sha256(structure))


#: Ruling F6-S1 R2: the roles a v2-compiled spec's sources hold exactly once.
SINGLE_ROLES: Final = ("compiler", "configuration", "data_lock")


def check_structure_sources(label: str, sources: Sequence[tuple[str, str, str]]) -> None:
    """R2's `ProblemSpec.validate` refusals (ValueError): exactly one `compiler`, one
    `configuration` and one `data_lock` source, and `label` = `FSR2-` + the configuration
    source's sha[:12]."""
    for role in SINGLE_ROLES:
        count = sum(1 for source in sources if source[0] == role)
        if count != 1:
            raise ValueError(
                f"structure_sources holds {count} {role!r} sources; a v2-compiled spec holds "
                "exactly one (ADR 0065 D3, ruling F6-S1 R2)"
            )
    (configuration,) = [sha for role, _, sha in sources if role == "configuration"]
    expected = f"{LABEL_SCHEME}-{configuration[:12]}"
    if label != expected:
        raise ValueError(
            f"a spec with structure_sources is labelled {expected!r} (FSR2- and its configuration "
            f"source), not {label!r} (ADR 0065 D3, ruling F6-S1 R2)"
        )


def spec_structure(spec: ProblemSpec) -> dict[str, object]:
    """The structure document v2 of a spec with `structure_sources`, from its own ids, with its
    `differential_map` when it is dynamic."""
    if spec.structure_sources is None:
        raise ValueError("spec_structure: a v1 spec has no structure sources")
    document = structure_document_v2(
        spec.variable_ids,
        spec.equation_ids,
        spec.parameter_ids,
        spec.row_accumulation,
        spec.structure_sources,
    )
    if spec.differential_map is not None:
        document["differential_map"] = differential_map_document(spec.differential_map)
    return document


def spec_model_version(spec: ProblemSpec) -> str:
    """R2: the v2 `model_version` of a spec with `structure_sources`, from its own ids: the one
    helper `CasadiCompiledProblem` and the parametric twin both call."""
    return model_version(spec.label, document_sha256(spec_structure(spec)))
