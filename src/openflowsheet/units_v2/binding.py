"""A v2 revision's view of the registry's v2 units: the validation context and admission (ADR
0065 D5, D15; LINE07 slice SL-11, D-S5).

`validation_context(revision)` is F2's context (`application.validation.revision_context`) plus,
for every `unit_model` descriptor whose payload is a v2 manifest, its ports and manipulable
parameters from the manifest. `admit(revision)` is the compiler's admission of a revision that
did not lower: the typed refusals of what the slice does not build (I4), the D15 role check and
D5's per-side admission of every v2 unit, sorted and unique; empty means admitted. Both are used
only from tests until SL-18 opens the public route (D-S5).

`with_record_components(context, revision, records)` widens such a context by each component the
v1 bases do not know, from its component record in the project's stack, with the facts the run
reads (`record_component_facts`, DECISION S3-6; X08 design round 5 ruling 1, R-1084). It is read
only on D-S5's compiled branch (`application.validation.v2_admission`), as is
`with_confined(context, revision, records)`, which confines the sorbents of the revision's isotherm
sets (PrISMa registration 14.6).

Refused as `construct_unavailable(<construct>, <work order>)` (I4): `expression:<reaction set>`
for an `expression` kinetics body (F6-WO3; the only place a v2 revision can name an expression
today), `template:<instance>` (F6-WO8), `energy:<connection>` and `signal:<connection>`
(F6-WO7), `phase_assertion:<connection>` (F5), `references:<instance>`, `section:<namespace>`
and `reaction_set:<reaction set>` for a non-`expression` one (F6): the lowering's own codes,
since nothing on the v2 route reads them (ADR 0064 D4's closure check of a v2 assertion is not
built; review F6F8-slice F-2, DECISION F8-FR1-1), `legacy_unit:<model>` for an instance of
a model that is not a v2 unit (F6-WO6), and `property_methods` when the revision's default
method set is not one registered `property_method` or an override is given (ADR 0062 D11's
preview; F6-WO5). An instance of a model the registry does not hold is F2's to refuse
(`validation_context` has no facts for it).

Per side (D5), the method is the revision's default and the definition the template of each
connection on the side's ports (`nTP-v1`, or `mat-v1` for a revision-local definition); a side
whose connections use two templates is admitted once per template.

`specification_rows(revision)` resolves the revision's specifications (ADR 0065 D4, Amendment 6;
ruling R4 of `docs/derivations/F6-S1-rulings.md`): a `fixed` specification with a `value` and a
`{variable: <vid>}` target becomes a `SpecificationRow` with its value in SI by ADR 0016 D5's
reader (`unit-conversion-v2`, no component: a `{variable}` target names none and its id is never
parsed). Every other form is refused, and `admit` carries those refusals: a role other than
`fixed` `specification_role_unsupported(<S>)`; `bounds`
`construct_unavailable(specification_bounds:<S>, F7)`; a `{derived}` target other than C3's
below `construct_unavailable(derived:<derived id>, F6-WO5)`; `{energy}`, `{signal}`
`construct_unavailable(energy:<c> | signal:<c>, F6-WO7)`; v1's target form
`construct_unavailable(specification_target:legacy, F6-WO6)`; a unit the reader refuses (one
needing a molecular weight, or a component, included) `specification_unit_unsupported(<S>)`, a
value it refuses (an overflow) `specification_value_unsupported(<S>)`. The compiler checks the
target against the problem (`units_v2.compile`). A `{variable}` target that names an instance of
a v2 unit is also judged by `admit` (`unit_field_targets`; DECISION LINE07-X08-WO3a-ii): a
variable the instance does not own is the compiler's `specification_target_unknown(<S>)`, at
admission rather than at the solve.

A `{derived: X, stream: S}` target (sheet C3) with X one of `DERIVED` (`T`, the temperature,
kind `temperature`; `vapor_fraction`, β, the molar vapour fraction, kind `dimensionless` as the
legacy heater's `outlet_vapor_fraction`; DECISION F6-W5b2b-1) and no `component` or `phase`
becomes a `SpecificationRow` whose `derived` is (X, S) and whose target is the X input
`<S>~x[X]` (`units_v2.compile` adds it with the X-form row); a `kind` other than X's is
`quantity_kind_mismatch(<S>)`. Any other derived id (ŝ, v, ...) stays refused so.
"""

from __future__ import annotations

import itertools
from collections.abc import Mapping, Sequence
from dataclasses import replace
from typing import TYPE_CHECKING, Any, Final

from openflowsheet.material.layout import ComponentFacts
from openflowsheet.material.vid import VariableId
from openflowsheet.records.isotherm_rules import isotherm_sorbents
from openflowsheet.records.lock import matches
from openflowsheet.records.store import RecordStoreError
from openflowsheet.registry.tokens import Coded
from openflowsheet.units import KINDS, UnitConversionError, convert_input_value
from openflowsheet.units_v2.admission import admit_sides, role_refusal, side_ids
from openflowsheet.units_v2.manifest import MANIFEST_FORMAT, material_sides
from openflowsheet.units_v2.types import SpecificationRow

if TYPE_CHECKING:
    from openflowsheet.records.stack import StoreStack
    from openflowsheet.registry import Registry
    from openflowsheet.registry.descriptor import Registered
    from openflowsheet.revision_v2 import ModelFacts, RevisionV2, ValidationContext

__all__ = [
    "DERIVED",
    "admit",
    "record_component_facts",
    "specification_rows",
    "v2_units",
    "validation_context",
    "with_confined",
    "with_record_components",
]

#: Sheet C3's derived targets lowered to an X-form row: derived id -> its quantity kind.
DERIVED: Final[Mapping[str, str]] = {"T": "temperature", "vapor_fraction": "dimensionless"}

#: The definition templates a non-material port accepts (ADR 0062 D3).
_NON_MATERIAL: Final[Mapping[str, frozenset[str]]] = {
    "energy": frozenset({"heat-v1", "work-v1"}),
    "signal": frozenset({"signal-v1"}),
}
_LEGACY_TEMPLATE: Final = "nTP-v1"


def _registry(registry: Registry | None) -> Registry:
    if registry is not None:
        return registry
    from openflowsheet.registry import default_registry

    return default_registry()


def v2_units(registry: Registry | None = None) -> dict[tuple[str, str], Registered]:
    """The registered `unit_model` descriptors whose payload is a v2 manifest, by (id, version)."""
    return {
        (entry.id, entry.version): entry
        for entry in _registry(registry).descriptors(["unit_model"])
        if entry.document["payload"].get("manifest_format") == MANIFEST_FORMAT
    }


def _facts(manifest: Mapping[str, Any]) -> ModelFacts:
    from openflowsheet.revision_v2 import ModelFacts, PortFacts

    ports = {
        port["name"]: PortFacts(
            port["kind"],
            port["direction"],
            frozenset(port.get("accepts", ()))
            if port["kind"] == "material"
            else _NON_MATERIAL[port["kind"]],
            port.get("quantity_kind"),
        )
        for port in manifest["ports"]
    }
    manipulable = {
        p["name"]: p["quantity_kind"] for p in manifest["parameters"] if p["manipulable"]
    }
    return ModelFacts(ports, manipulable)


def validation_context(revision: RevisionV2, registry: Registry | None = None) -> ValidationContext:
    """F2's context of `revision` plus the registry's v2 units (D-S5 step 1). A v2 unit's id
    shadows a v1 builder of the same id."""
    from openflowsheet.application.validation import revision_context

    base = revision_context(revision)
    models = dict(base.models)
    for (identifier, _), entry in sorted(v2_units(registry).items()):
        models[identifier] = _facts(entry.document["payload"])
    return replace(base, models=models)


def record_component_facts(component_id: str, record: Mapping[str, Any]) -> ComponentFacts:
    """The facts the run reads of component `component_id` from its component `record`
    (DECISION S3-6): its amount basis, its molar mass in SI (`None` when the record has none)
    and its charge."""
    mass = record.get("molar_mass")
    return ComponentFacts(
        record["amount_basis"],
        None
        if mass is None
        else float(
            convert_input_value(
                component_id, mass["value"], mass["unit"], "molar_mass", "molar_mass", "", None, {}
            )[0]
        ),
        int(record.get("charge", 0)),
    )


def with_record_components(
    context: ValidationContext, revision: RevisionV2, records: StoreStack
) -> ValidationContext:
    """`context` widened by each `component_set` entry, in revision order, whose id it does not
    know, from its record in `records` (`record_component_facts`; X08 design round 5 ruling 1,
    R-1084). A record no layer holds (`data_unavailable`) or one that is not a component record
    adds nothing, so F2 still refuses it `component_unknown`; any other store error propagates, as
    in `records.lock`. Reads only (nothing is adopted). `context` itself when nothing is added."""
    added: dict[str, ComponentFacts] = {}
    for entry in revision.document["component_set"]["components"]:
        if entry["id"] in context.components:
            continue
        try:
            record = records.record(entry["record"])
        except RecordStoreError as error:
            if error.coded is not None and error.coded.code == "data_unavailable":
                continue
            raise
        if record["record_type"] != "component":
            continue
        added[entry["id"]] = record_component_facts(entry["id"], record)
    if not added:
        return context
    return replace(context, components={**context.components, **added})


def with_confined(
    context: ValidationContext, revision: RevisionV2, records: StoreStack
) -> ValidationContext:
    """`context` with the sorbents of the revision's isotherm sets confined (PrISMa registration
    14.6): each `component_set` parameter set with an `isotherm_*` entry names its sorbent by the
    key of its `isotherm_t_ref`, and the revision's components that key matches (ADR 0061 D5,
    `records.lock.matches`) are confined. A record no layer holds (`data_unavailable`) adds
    nothing, as in `with_record_components`; any other store error propagates. `context` itself
    when nothing is added."""
    document = revision.document["component_set"]
    keys = [
        (entry["id"], entry["record"], _inchikey(records, entry["record"]))
        for entry in document["components"]
    ]
    confined = {
        ident
        for sha in document["parameter_sets"]
        for match in _sorbent_matches(records, sha)
        for ident, record_sha, inchikey in keys
        if matches(match, record_sha, inchikey)
    }
    if confined <= context.confined:
        return context
    return replace(context, confined=context.confined | frozenset(confined))


def _read(records: StoreStack, sha: str) -> Mapping[str, Any] | None:
    """The record `sha`, `None` when no layer holds it (`data_unavailable`)."""
    try:
        found: Mapping[str, Any] = records.record(sha)
    except RecordStoreError as error:
        if error.coded is not None and error.coded.code == "data_unavailable":
            return None
        raise
    return found


def _inchikey(records: StoreStack, sha: str) -> str | None:
    record = _read(records, sha)
    return None if record is None else record.get("identifiers", {}).get("inchikey")


def _sorbent_matches(records: StoreStack, sha: str) -> list[Mapping[str, Any]]:
    """The `match` of each component of parameter set `sha` that is the sorbent of its isotherm
    entries (none for a record that is no isotherm set)."""
    record = _read(records, sha)
    if record is None or record["record_type"] != "parameter_set":
        return []
    named = isotherm_sorbents(record)
    return [item["match"] for item in record["components"] if item["key"] in named]


def _unavailable(construct: str, foundation: str) -> Coded:
    return Coded("construct_unavailable", {"construct": construct, "foundation": foundation})


def _unbuilt(document: Mapping[str, Any]) -> list[Coded]:
    found = []
    for reaction_set in document.get("reaction_sets", []):
        kinetics = reaction_set.get("kinetics")
        if isinstance(kinetics, Mapping) and kinetics.get("kind") == "expression":
            found.append(_unavailable(f"expression:{reaction_set['id']}", "F6-WO3"))
        else:
            # No `std.*` unit reads a reaction set (DECISION F8-FR1-1): the lowering's code.
            found.append(_unavailable(f"reaction_set:{reaction_set['id']}", "F6"))
    for instance in document["instances"]:
        if "template" in instance:
            found.append(_unavailable(f"template:{instance['id']}", "F6-WO8"))
        if "references" in instance:
            found.append(_unavailable(f"references:{instance['id']}", "F6"))
    for namespace in document.get("sections", {}):
        found.append(_unavailable(f"section:{namespace}", "F6"))
    for connection in document["connections"]:
        if connection["kind"] in ("energy", "signal"):
            found.append(_unavailable(f"{connection['kind']}:{connection['id']}", "F6-WO7"))
        if "phase_assertion" in connection:
            found.append(_unavailable(f"phase_assertion:{connection['id']}", "F5"))
    return found


def _specification(spec: Mapping[str, Any]) -> SpecificationRow | list[Coded]:
    """One specification resolved, or its refusals (module docstring)."""
    sid = spec["id"]
    target = spec["target"]
    found = []
    if spec["role"] != "fixed":
        found.append(Coded("specification_role_unsupported", {"specification": sid}))
    if "bounds" in spec:
        found.append(_unavailable(f"specification_bounds:{sid}", "F7"))
    derived = target.get("derived")
    if derived is not None:
        if derived not in DERIVED or "component" in target or "phase" in target:
            found.append(_unavailable(f"derived:{derived}", "F6-WO5"))
        elif spec["kind"] != DERIVED[derived]:
            found.append(Coded("quantity_kind_mismatch", {"specification": sid}))
    elif "energy" in target or "signal" in target:
        form = "energy" if "energy" in target else "signal"
        found.append(_unavailable(f"{form}:{target[form]}", "F6-WO7"))
    elif "variable" not in target:
        found.append(_unavailable("specification_target:legacy", "F6-WO6"))
    if found:
        return found  # the schema gives every other specification a `value` (value xor bounds)
    kind = spec["kind"]  # a registered kind (the schema): it has an SI unit and a dimension
    try:
        value, _ = convert_input_value(
            sid,
            spec["value"],
            spec["unit"],
            kind,
            kind,
            "",
            None,
            {},
        )
    except UnitConversionError as error:
        code = "value" if error.reason == "value" else "unit"
        return [Coded(f"specification_{code}_unsupported", {"specification": sid})]
    if derived is not None:
        x_input = VariableId((sid,), "x", (derived,)).render()
        dims = tuple(KINDS[kind])
        return SpecificationRow(sid, x_input, kind, float(value), dims, (derived, target["stream"]))
    return SpecificationRow(sid, target["variable"], kind, float(value), tuple(KINDS[kind]))


def specification_rows(
    revision: RevisionV2,
) -> tuple[tuple[SpecificationRow, ...], tuple[Coded, ...]]:
    """The revision's specifications as `SpecificationRow`s, in `specifications` order, and the
    refusals of those that are not lowered yet (module docstring)."""
    rows: list[SpecificationRow] = []
    refusals: list[Coded] = []
    for spec in revision.document["specifications"]:
        found = _specification(spec)
        if isinstance(found, SpecificationRow):
            rows.append(found)
        else:
            refusals.extend(found)
    return tuple(rows), tuple(refusals)


def _owner(vid: str) -> str:
    """The owner of a rendered variable id: the instance path or connection before any `@`, `#`
    or `~` (`material.vid`'s grammar; none of the three is in an id)."""
    return vid.split("~", 1)[0].split("@", 1)[0].split("#", 1)[0]


def _owned_variables(
    instance: Mapping[str, Any],
    manifest: Mapping[str, Any],
    document: Mapping[str, Any],
    registry: Registry,
) -> frozenset[str] | None:
    """The variable ids `instance` owns on the compiled route, or `None` when the run does not
    build its unit: `declare`'s `owned_variables` on the unit the run builds (its `_builder` from
    the instance's parameters as `_parameter` gives them, after `_parameter_refusals`), bound on
    its material ports as the run binds them. `compile_units` adds exactly these to its kinds
    (`_checked` holds the contribution's owned variables to them). The binding carries no
    definition SHA and no method set: the owned ids (D4) read neither."""
    from openflowsheet.application.v2_compiled_run import (
        _builder,
        _parameter,
        _parameter_refusals,
    )
    from openflowsheet.units_v2.types import BoundConnection, UnitBinding

    model = instance["model"]
    builder = _builder(registry, model["id"], model["version"])
    if isinstance(builder, Coded) or _parameter_refusals(manifest, instance):
        return None
    ports: dict[str, list[BoundConnection]] = {}
    for connection in document["connections"]:
        if connection["kind"] != "material":
            continue
        for end in ("from", "to"):
            if connection[end].get("instance") == instance["id"]:
                found = BoundConnection(connection["id"], None, ())
                ports.setdefault(connection[end]["port"], []).append(found)
    try:
        unit = builder({n: _parameter(n, e) for n, e in instance["parameters"].items()})
        binding = UnitBinding(
            instance["id"], {}, {p: tuple(found) for p, found in ports.items()}, {}, "steady"
        )
        return frozenset(unit.declare(binding).owned_variables)
    except (KeyError, ValueError, UnitConversionError):
        return None


def unit_field_targets(
    revision: RevisionV2, registry: Registry | None = None
) -> dict[str, Coded | None]:
    """Each `{variable}` specification whose target names an instance of a v2 unit, by id: the
    compiler's `specification_target_unknown(<S>)` when the target is not a variable the
    instance owns (`_owned_variables`), else `None` (DECISION LINE07-X08-WO3a-ii). F2 renders
    connection variables only, so on the compiled branch these targets are judged here, with
    the declaration the compiler's kinds are built from. An instance the run does not build is
    not judged (its target stays F2's); a judged target's kind is the compiler's to check."""
    found_registry = _registry(registry)
    document = revision.document
    units = v2_units(found_registry)
    instances = {
        i["id"]: i
        for i in document["instances"]
        if (i["model"]["id"], i["model"]["version"]) in units
    }
    owned: dict[str, frozenset[str] | None] = {}
    judged: dict[str, Coded | None] = {}
    for spec in document["specifications"]:
        vid = spec["target"].get("variable")
        instance = instances.get(_owner(vid)) if isinstance(vid, str) else None
        if instance is None:
            continue
        if instance["id"] not in owned:
            manifest = units[(instance["model"]["id"], instance["model"]["version"])]
            owned[instance["id"]] = _owned_variables(
                instance, manifest.document["payload"], document, found_registry
            )
        fields = owned[instance["id"]]
        if fields is not None:
            unknown = Coded("specification_target_unknown", {"specification": spec["id"]})
            judged[spec["id"]] = None if vid in fields else unknown
    return judged


def _method(document: Mapping[str, Any], registry: Registry) -> Registered | None:
    methods = document["property_methods"]
    if methods["overrides"] or not isinstance(methods["default"], str):
        return None
    try:
        return registry.resolve("property_method", methods["default"])
    except KeyError:
        return None


def _side_templates(
    instance: str, manifest: Mapping[str, Any], document: Mapping[str, Any]
) -> dict[str, list[str]]:
    """Per side, the templates of the connections on its material ports, in revision order."""
    sides = material_sides(manifest)
    found: dict[str, list[str]] = {}
    for connection in document["connections"]:
        if connection["kind"] != "material":
            continue
        for end in ("from", "to"):
            endpoint = connection[end]
            if endpoint.get("instance") != instance or endpoint.get("port") not in sides:
                continue
            template = (
                _LEGACY_TEMPLATE if connection["definition"] == _LEGACY_TEMPLATE else "mat-v1"
            )
            listed = found.setdefault(sides[endpoint["port"]], [])
            if template not in listed:
                listed.append(template)
    return found


def _sides(
    unit: Registered,
    method: Registered,
    templates: Mapping[str, Sequence[str]],
    registry: Registry,
) -> Coded | None:
    sides = side_ids(unit)
    choices = [templates.get(side) or ["mat-v1"] for side in sides]
    for chosen in itertools.product(*choices):
        bindings = {
            side: (method, registry.resolve("connection_definition", template))
            for side, template in zip(sides, chosen, strict=True)
        }
        verdict = admit_sides(unit, bindings)
        if verdict.refusal is not None:
            return verdict.refusal
    return None


def admit(revision: RevisionV2, registry: Registry | None = None) -> tuple[Coded, ...]:
    """The compiler's admission of `revision` (module docstring): its refusals, sorted and
    unique; `()` admits it."""
    found_registry = _registry(registry)
    document = revision.document
    units = v2_units(found_registry)
    refusals = _unbuilt(document)
    refusals.extend(specification_rows(revision)[1])
    targets = unit_field_targets(revision, found_registry).values()
    refusals.extend(coded for coded in targets if coded is not None)
    method = _method(document, found_registry)
    for instance in document["instances"]:
        model = instance["model"]
        unit = units.get((model["id"], model["version"]))
        if unit is None:
            try:
                found_registry.resolve("unit_model", model["id"], model["version"])
            except (KeyError, ValueError):
                # Unknown to the registry, or a version it cannot read (not semantic): F2's
                # `validation_context` refuses it (DECISION F8-SL18b-6).
                continue
            refusals.append(_unavailable(f"legacy_unit:{model['id']}", "F6-WO6"))
            continue
        manifest = unit.document["payload"]
        role = role_refusal(instance["id"], instance["semantic_role"], manifest)
        if role is not None:
            refusals.append(role)
        if method is None:
            refusals.append(_unavailable("property_methods", "F6-WO5"))
            continue
        side = _sides(
            unit, method, _side_templates(instance["id"], manifest, document), found_registry
        )
        if side is not None:
            refusals.append(side)
    unique = {coded.sort_key(): coded for coded in refusals}
    return tuple(unique[key] for key in sorted(unique))
