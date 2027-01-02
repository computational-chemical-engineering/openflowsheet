"""A v2 revision's view of the registry's v2 units: the validation context and admission (ADR
0065 D5, D15; LINE07 slice SL-11, D-S5).

`application.v2_findings.validation_context(revision)` is F2's context
(`application.revision_context`) plus,
for every `unit_model` descriptor whose payload is a v2 manifest, its ports and manipulable
parameters from the manifest. `admit(revision)` is the compiler's admission of a revision that
did not lower: the typed refusals of what the slice does not build (I4), the D15 role check and
D5's per-side admission of every v2 unit, sorted and unique; empty means admitted. Both are used
only from tests until SL-18 opens the public route (D-S5).

`with_record_components(context, revision, records)` widens such a context by each component the
v1 bases do not know, from its component record in the project's stack, with the facts the run
reads (`record_component_facts`, DECISION S3-6; X08 design round 5 ruling 1, R-1084). It is read
only on D-S5's compiled branch (`application.validation.v2_admission`).

Refused as `construct_unavailable(<construct>, <work order>)` (I4): `expression:<reaction set>`
for an `expression` kinetics body (F6-WO3; the only place a v2 revision can name an expression
today), `signal_port:<connection>` for a signal connection with a unit port end (F6-WO7b: no
`std` unit has a signal port),
`phase_assertion:<connection>` (F5), `references:<instance>` on an instance whose
manifest declares no `reactions`, `section:<namespace>` and `reaction_set:<reaction set>` for a
non-`expression` one with kinetics or one no such instance references (F6; ADR 0065 Amendment
9-1 admits the rest): the lowering's own codes,
since nothing on the v2 route reads them (ADR 0064 D4's closure check of a v2 assertion is not
built; review F6F8-slice F-2, DECISION F8-FR1-1), `legacy_unit:<model>` for an instance of
a model that is not a v2 unit and the v1 adapter wraps (`design-lane`: a T <-> h port bridge,
F6WO6-S1 ruling 2.4; one it does not wrap, with a phase-selecting point, is refused
`legacy_unit_not_adaptable(<model>)`, and one of a family at parity `legacy_family_closed(<family>,
<std model>)`, ADR 0065 D17), and
`property_methods` when the instance's method set (its override's, F4-BND §4.1, else the
revision's default) is not one registered `property_method` (ADR 0062 D11; F6-WO5), with the
refusals of `revision_v2.validate.method_overrides` (a `side`, an object form, an unknown
instance, an instance overridden twice).

What a definition that a material connection uses holds and the run does not carry (FIT-1,
`docs/roadmap/1.0-format-fit.md` section 5; one that no connection uses is not refused):
`construct_unavailable(substreams:<definition>, X19)` for more than one substream,
`construct_unavailable(attribute:<kind>, X19)` for an attribute, its kind registered or not, and
`construct_unavailable(conserved_basis:<definition>, X18)` for a group basis, with or without
fast reactions, also when every group is exactly its component.

`admit` takes the flattened revision
(`units_v2.templates`): a template instance left in it is `template_unavailable(<hash>)`. An
instance of a model the registry does not hold is F2's to refuse
(`validation_context` has no facts for it).

Coordinates (F6WO6-S1 ruling 2.5, Proposed ADR 0065 Amendment 10 (5)): in a `T` document every v2
unit instance is refused `unit_coordinate_unsupported(<instance>, T)` (no `std.*` unit runs on
`T`), and a definition whose coordinate is not the document's `thermal_coordinate_mismatch(
<definition>)`, before compile.

Per side (D5), the method is the instance's (above) and the definition the template of each
connection on the side's ports (`nTP-v1`, or `mat-v1` for a revision-local definition); a side
whose connections use two templates is admitted once per template.

`specification_rows(revision)` resolves the revision's specifications (ADR 0065 D4, Amendment 6;
ruling R4 of `docs/derivations/F6-S1-rulings.md`): a `fixed` specification with a `value` and a
`{variable: <vid>}` target becomes a `SpecificationRow` with its value in SI by ADR 0016 D5's
reader (`unit-conversion-v2`, no component: a `{variable}` target names none and its id is never
parsed). Every other form is refused, and `admit` carries those refusals: a role other than
`fixed` `specification_role_unsupported(<S>)`; `bounds`
`construct_unavailable(specification_bounds:<S>, F7)`; a `{derived}` target other than C3's
below `construct_unavailable(derived:<derived id>, F6-WO5)`; v1's target form
`construct_unavailable(specification_target:legacy, design-lane)`; a unit the reader refuses (one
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
`quantity_kind_mismatch(<S>)`. Any other derived id (ŝ, v, ...) stays refused so. `admit` holds
such a target to the compiler's rule wherever that rule reads the revision alone
(`derived_targets`; DECISION W3-WO13-3): S not a material connection is
`specification_target_unknown(<S>)`, X without an XP point `construct_unavailable(state_point_spec:
<X>/P, F5-WO1)` (none of `DERIVED` since `vapor_fraction`'s βP point, W3 rulings §17.4, admitted
through `units_v2.compile._XP_SPECS`), the codes `units_v2.compile` gives. What
reads the compiled units (`derived_stream:<S>`, `derived_input:<S>~x[X]`) stays the compile's.
A `{signal: c}` target is the signal's variable `<c>~s` (ADR 0065 D10, `units_v2.signals`), an
`{energy: c}` one the connection's `<c>~Q` or `<c>~W` (`units_v2.energy`; L07-SPEC1 S1-R5).

`energy_connections(document, registry)` resolves the energy connections (ADR 0065 D10,
`units_v2.energy`): each end's port with its sigma, from the port's direction in the unit's
manifest. `admit` refuses a port of multiplicity 1 or `optional` in the manifest, of any kind,
and every energy port, with more than one end
`port_multiplicity_unsupported(<c>, <instance>.<port>)`, once per connection after the first (or
for the one that joins the port to itself).

An external unit (ADR 0084): its streams are plain and carry the same components, else
`external_stream_unsupported(<instance>, <port>)`, and its model knows each of them, else
`external_component_unknown(<instance>, <component>)`; a required port has a stream, else
`port_unconnected(<instance>, <port>)`; each number of the instance is in the range in which the
model may be called, else `external_parameter_out_of_range`; and no external units feed each other
in a closed ring of direct connections, else `external_ring(<instance>, <connections>)`, once per
ring.

`signal_rows(revision)` resolves the signal connections from a probe into a parameter or a
specification (ADR 0065 D10, `units_v2.signals`): the probe target as a specification's
(`{variable}`, `{signal}`, a C3 `{derived}` one with the same refusals, the derived kind's
mismatch `signal_kind_mismatch(<c>)`; v1's form as above), the sink a unit's `<U>~p[<name>]` or a
specification's `<S>~p`; two sinks into one id are `parameter_binding_conflict` (F2's target
names), a specification sink of another kind `signal_kind_mismatch(<c>)`. `admit` carries those
refusals and refuses a sink into a v2 unit's parameter its manifest does not declare `manipulable`
`parameter_not_manipulable(<instance>, <parameter>)`, or of another kind
`signal_kind_mismatch(<c>)`, F2's codes.

A parameter of a v2 unit instance that its manifest does not declare is
`parameter_unsupported(<instance>, <parameter>)`, the code a template instance's unexposed one has
(DECISION F6-INTEG2-1).
"""

from __future__ import annotations

import itertools
from collections.abc import Collection, Iterable, Iterator, Mapping, Sequence
from dataclasses import replace
from types import MappingProxyType
from typing import TYPE_CHECKING, Any, Final

from openflowsheet.material.layout import ComponentFacts
from openflowsheet.material.vid import VariableId
from openflowsheet.records.store import RecordStoreError
from openflowsheet.registry.tokens import Coded
from openflowsheet.revision_v2.definitions import used_definitions
from openflowsheet.units import KINDS, UnitConversionError, convert_input_value
from openflowsheet.units_v2 import energy, parity
from openflowsheet.units_v2.admission import admit_sides, role_refusal, side_ids
from openflowsheet.units_v2.controller import MODELS as CONTROLLERS
from openflowsheet.units_v2.cosimulation import exchanges
from openflowsheet.units_v2.energy import EnergyConnection, EnergyPort, energy_variable_id
from openflowsheet.units_v2.external_order import closed_rings
from openflowsheet.units_v2.legacy_adaptable import NOT_ADAPTABLE
from openflowsheet.units_v2.manifest import MANIFEST_FORMAT, material_sides
from openflowsheet.units_v2.signals import SignalRow, signal_variable_id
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
    "energy_connections",
    "owner_of",
    "signal_rows",
    "specification_rows",
    "steady_refusals",
    "unit_facts",
    "v2_units",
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
#: The execution class of an external unit's model (ADR 0084).
EXTERNAL_PROCESS: Final = "external_process"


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
    return ModelFacts(ports, manipulable, h_mass=True)


def unit_facts(registry: Registry | None = None) -> dict[str, ModelFacts]:
    """What F2 reads of each of the registry's v2 units, by id."""
    found = sorted(v2_units(registry).items())
    return {identifier: _facts(entry.document["payload"]) for (identifier, _), entry in found}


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


#: The legacy constructs' foundation (F6WO6-S1 ruling 2.5): no T <-> h port bridge is planned.
LEGACY_FOUNDATION: Final = "design-lane"


def _coordinate_refusals(document: Mapping[str, Any], units: Mapping[Any, Any]) -> list[Coded]:
    """F6WO6-S1 ruling 2.5 (assertion 18), before compile: in a `T` document each v2 unit
    instance is refused `unit_coordinate_unsupported(<instance>, T)` (no `std.*` unit runs on
    `T`); a definition off the document's coordinate `thermal_coordinate_mismatch(<definition>)`."""
    materials = document["materials"]
    coordinate = materials["thermal_coordinate"]
    found = [
        Coded("thermal_coordinate_mismatch", {"definition": d["id"]})
        for d in materials["definitions"]
        if d["thermal_coordinate"] != coordinate
    ]
    if coordinate == "T":
        found.extend(
            Coded("unit_coordinate_unsupported", {"instance": i["id"], "coordinate": "T"})
            for i in document["instances"]
            if (i["model"]["id"], i["model"]["version"]) in units
        )
    return found


def _unavailable(construct: str, foundation: str) -> Coded:
    return Coded("construct_unavailable", {"construct": construct, "foundation": foundation})


def _legacy_refusal(model: str) -> Coded:
    """ADR 0065 D17: a unit of a family at parity is refused `legacy_family_closed(<family>,
    <std model>)` (E-F6-20, the generated `parity.CLOSED_MODELS`); one with a phase-selecting
    point `legacy_unit_not_adaptable(<model>)` (E-F6-21, the generated `NOT_ADAPTABLE`); any
    other legacy unit is one the v1 adapter wraps, and mixing it with v2 units waits on a T <-> h
    port bridge (F6WO6-S1 ruling 2.4)."""
    closed = parity.CLOSED_MODELS.get(model)
    if closed is not None:
        family, std_model = closed
        return Coded("legacy_family_closed", {"family": family, "std_model": std_model})
    if model in NOT_ADAPTABLE:
        return Coded("legacy_unit_not_adaptable", {"model": model})
    return _unavailable(f"legacy_unit:{model}", LEGACY_FOUNDATION)


def _reacting(
    document: Mapping[str, Any], units: Mapping[tuple[str, str], Registered]
) -> dict[str, bool]:
    """The instances of a v2 unit whose manifest declares `reactions` (Amendment 9-1), and whether
    it requires their kinetics (ADR 0082 D6)."""
    found = {}
    for instance in document["instances"]:
        unit = units.get((instance["model"]["id"], instance["model"]["version"]))
        if unit is not None and "reactions" in unit.document["payload"]:
            declared = unit.document["payload"]["reactions"]
            found[instance["id"]] = declared.get("kinetics") == "required"
    return found


def _set_unbuilt(
    reaction_set: Mapping[str, Any], referenced: Mapping[str, set[bool]]
) -> Coded | None:
    """A reaction set's refusal: `expression:<id>` for an `expression` kinetics body; the
    lowering's code (DECISION F8-FR1-1) for a set no reacting unit references, for kinetics of an
    unregistered kind or version, and for kinetics that a unit without rates references (never
    silently ignored, ADR 0082 D6). `referenced` holds, per set, whether each unit that references
    it requires kinetics; a set without them on such a unit is `references_refusals`'."""
    from openflowsheet.revision_v2 import is_power_law

    kinetics = reaction_set.get("kinetics")
    if isinstance(kinetics, Mapping) and kinetics.get("kind") == "expression":
        return _unavailable(f"expression:{reaction_set['id']}", "F6-WO3")
    used = referenced.get(reaction_set["id"], set())
    ignored = kinetics is not None and (False in used or not is_power_law(kinetics))
    if not used or ignored:
        return _unavailable(f"reaction_set:{reaction_set['id']}", "F6")
    return None


def _sets_unbuilt(document: Mapping[str, Any], reacting: Mapping[str, bool]) -> list[Coded]:
    """`_set_unbuilt` of every reaction set, with the instances of `reacting` that refer to it."""
    referenced: dict[str, set[bool]] = {}
    for instance in document["instances"]:
        if instance["id"] in reacting:
            for name in instance.get("references", ()):
                referenced.setdefault(name, set()).add(reacting[instance["id"]])
    return [
        refused
        for reaction_set in document.get("reaction_sets", [])
        if (refused := _set_unbuilt(reaction_set, referenced)) is not None
    ]


def _definition_unbuilt(definition: Mapping[str, Any]) -> list[Coded]:
    """What one material definition holds that the run does not carry (module docstring)."""
    name, substreams = definition["id"], definition["substreams"]
    found = []
    if len(substreams) > 1:
        found.append(_unavailable(f"substreams:{name}", "X19"))
    for substream in substreams:
        found += [_unavailable(f"attribute:{a['kind']}", "X19") for a in substream["attributes"]]
        if "groups" in substream["conserved_basis"]:
            found.append(_unavailable(f"conserved_basis:{name}", "X18"))
    return found


def _materials_unbuilt(document: Mapping[str, Any]) -> list[Coded]:
    """`_definition_unbuilt` of every used definition, and what the used definitions may not say
    together: the run has one `mixed` substream, with one id over all of them, and a reaction's
    scope names substreams that they hold."""
    definitions = used_definitions(document)
    found = [refused for d in definitions for refused in _definition_unbuilt(d)]
    found += [
        _unavailable(f"substream_kind:{d['id']}:{d['substreams'][0]['kind']}", "X19")
        for d in definitions
        if len(d["substreams"]) == 1 and d["substreams"][0]["kind"] != "mixed"
    ]
    ids = {s["id"] for d in definitions for s in d["substreams"]}
    if len(ids) > 1 and all(len(d["substreams"]) == 1 for d in definitions):
        found.append(_unavailable(f"substream_ids:{'+'.join(sorted(ids))}", "X19"))
    found += [
        _unavailable(f"reaction_scope:{reaction_set['id']}", "X19")
        for reaction_set in document.get("reaction_sets", [])
        if any(not ids.issuperset(r["scope"]) for r in reaction_set["reactions"])
    ]
    return found


def _unbuilt(
    document: Mapping[str, Any],
    reacting: Mapping[str, bool] = MappingProxyType({}),
    built: Collection[str] = CONTROLLERS,
) -> list[Coded]:
    """The constructs the route does not build (module docstring); `reacting` is `_reacting`'s:
    the `references` of its instances are admitted, and the reaction sets `_set_unbuilt` does not
    refuse."""
    found = [*_sets_unbuilt(document, reacting), *_materials_unbuilt(document)]
    for instance in document["instances"]:
        if "template" in instance:
            sha = instance["template"]["revision"]
            found.append(Coded("template_unavailable", {"revision": sha}))
        if "references" in instance and instance["id"] not in reacting:
            found.append(_unavailable(f"references:{instance['id']}", "F6"))
    for namespace in document.get("sections", {}):
        found.append(_unavailable(f"section:{namespace}", "F6"))
    models = _models(document)
    for connection in document["connections"]:
        refused = _connection_unbuilt(connection, models, built)
        if refused is not None:
            found.append(refused)
        if "phase_assertion" in connection:
            found.append(_unavailable(f"phase_assertion:{connection['id']}", "F5"))
    return found


def _specification(
    spec: Mapping[str, Any], energies: Mapping[str, str]
) -> SpecificationRow | list[Coded]:
    """One specification resolved, or its refusals (module docstring); `energies` is
    `_energy_variables`'."""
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
    elif not target.keys() & {"variable", "signal", "energy"}:
        found.append(_unavailable("specification_target:legacy", LEGACY_FOUNDATION))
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
        x_input = VariableId(tuple(sid.split("/")), "x", (derived,)).render()
        dims = tuple(KINDS[kind])
        return SpecificationRow(sid, x_input, kind, float(value), dims, (derived, target["stream"]))
    variable = _target_variable(target, energies)
    return SpecificationRow(sid, variable, kind, float(value), tuple(KINDS[kind]))


def specification_rows(
    revision: RevisionV2,
) -> tuple[tuple[SpecificationRow, ...], tuple[Coded, ...]]:
    """The revision's specifications as `SpecificationRow`s, in `specifications` order, and the
    refusals of those that are not lowered yet (module docstring)."""
    rows: list[SpecificationRow] = []
    refusals: list[Coded] = []
    energies = _energy_variables(revision.document)
    for spec in revision.document["specifications"]:
        found = _specification(spec, energies)
        if isinstance(found, SpecificationRow):
            rows.append(found)
        else:
            refusals.extend(found)
    return tuple(rows), tuple(refusals)


def _energy_variables(document: Mapping[str, Any]) -> dict[str, str]:
    """Each energy connection's variable id by connection id."""
    return {
        c["id"]: energy_variable_id(c["id"], c["definition"])
        for c in document["connections"]
        if c["kind"] == "energy"
    }


def _target_variable(target: Mapping[str, Any], energies: Mapping[str, str]) -> str:
    """The variable of a `{variable}`, `{signal}` or `{energy}` target (module docstring); one
    that names no energy connection is no variable (F2's `specification_target_unknown`)."""
    if "signal" in target:
        return signal_variable_id(target["signal"])
    if "energy" in target:
        return energies.get(target["energy"], str(target["energy"]))
    return str(target["variable"])


def energy_connections(
    document: Mapping[str, Any], registry: Registry
) -> tuple[EnergyConnection, ...]:
    """The document's energy connections resolved, in `connections` order (module docstring). An
    end on no instance or no energy port of its unit is F2's refusal, and left out here."""
    models = {i["id"]: (i["model"]["id"], i["model"]["version"]) for i in document["instances"]}

    def ports(connection: Mapping[str, Any]) -> Iterator[EnergyPort]:
        for end in ("from", "to"):
            instance, name = connection[end]["instance"], connection[end]["port"]
            if instance not in models:
                continue
            payload = registry.resolve("unit_model", *models[instance]).document["payload"]
            for port in payload["ports"]:
                if (port["name"], port["kind"]) == (name, "energy"):
                    yield EnergyPort(instance, name, energy.sigma(end, port["direction"]))

    return tuple(
        EnergyConnection(c["id"], c["definition"], tuple(ports(c)))
        for c in document["connections"]
        if c["kind"] == "energy"
    )


def _single_ports(
    document: Mapping[str, Any], units: Mapping[tuple[str, str], Registered]
) -> set[tuple[str, str]]:
    """The (instance, port) of each registered instance's ports of at most one connection."""
    return {
        (instance["id"], port["name"])
        for instance in document["instances"]
        if (entry := units.get((instance["model"]["id"], instance["model"]["version"]))) is not None
        for port in entry.document["payload"]["ports"]
        if port["multiplicity"] in (1, "optional")
    }


def _multiplicity_refusals(
    document: Mapping[str, Any], units: Mapping[tuple[str, str], Registered]
) -> list[Coded]:
    """The energy ports and the ports of at most one connection with more than one end (module
    docstring)."""
    found: list[Coded] = []
    single, taken = _single_ports(document, units), set[tuple[str, str]]()
    for connection in document["connections"]:
        for end in ("from", "to"):
            if "port" not in connection[end]:
                continue  # a signal's probe or its sink
            at = (connection[end]["instance"], connection[end]["port"])
            if at in taken and (connection["kind"] == "energy" or at in single):
                params = {"connection": connection["id"], "port": ".".join(at)}
                found.append(Coded("port_multiplicity_unsupported", params))
            taken.add(at)
    return found


def _plain_stream(definition: Mapping[str, Any], amount_bases: Mapping[str, str]) -> bool:
    """Whether version 1 of an external unit takes the material `definition`: one `mixed`
    substream, the true basis, no attribute and no component on another basis than `mol` (a
    component absent from `amount_bases` is judged on `mol`)."""
    substreams = definition.get("substreams", ())
    if len(substreams) != 1:
        return False
    (only,) = substreams
    checks = (
        only["kind"] == "mixed",
        only["conserved_basis"].get("preset") == "true",
        not only["attributes"],
        all(amount_bases.get(name, "mol") == "mol" for name in only["components"]),
    )
    return all(checks)


def external_stream_refusals(
    document: Mapping[str, Any],
    instance: str,
    amount_bases: Mapping[str, str] = MappingProxyType({}),
) -> list[Coded]:
    """`external_stream_unsupported(<instance>, <port>)` for each material port of the external
    unit `instance` whose stream is not plain (`_plain_stream`)."""
    definitions = {d["id"]: d for d in document["materials"]["definitions"]}
    found = []
    for connection in document["connections"]:
        if connection["kind"] != "material":
            continue
        for end in ("from", "to"):
            endpoint = connection[end]
            if endpoint.get("instance") != instance:
                continue
            definition = definitions.get(connection["definition"])
            if definition is not None and not _plain_stream(definition, amount_bases):
                params = {"unit": instance, "port": endpoint["port"]}
                found.append(Coded("external_stream_unsupported", params))
    return found


def _carried_by_port(document: Mapping[str, Any], instance: str) -> dict[str, tuple[str, ...]]:
    """The components of the stream on each connected material port of `instance`."""
    components = {
        d["id"]: tuple(c for part in d.get("substreams", ()) for c in part["components"])
        for d in document["materials"]["definitions"]
    }
    return {
        connection[end]["port"]: components.get(connection["definition"], ())
        for connection in document["connections"]
        if connection["kind"] == "material"
        for end in ("from", "to")
        if connection[end].get("instance") == instance
    }


def _unconnected(
    instance: str, manifest: Mapping[str, Any], connected: Collection[str]
) -> list[Coded]:
    """`port_unconnected(<instance>, <port>)` for each required material port without a stream."""
    return [
        Coded("port_unconnected", {"instance": instance, "port": port["name"]})
        for port in manifest["ports"]
        if port["kind"] == "material"
        and port["multiplicity"] != "optional"
        and port["name"] not in connected
    ]


def _unknown_components(
    instance: str, manifest: Mapping[str, Any], carried: Mapping[str, tuple[str, ...]]
) -> list[Coded]:
    """The components of the streams that the model does not know, and the ports whose stream
    carries others than the first one's (DECISION X27-WO5-1: a component is the model's by its
    name)."""
    known = manifest["validity"]["domain"].get("components")
    streams = list(carried.values())
    every = dict.fromkeys(c for components in streams for c in components)
    found = [
        Coded("external_component_unknown", {"unit": instance, "c": c})
        for c in every
        if known is not None and c not in known
    ]
    return found + [
        Coded("external_stream_unsupported", {"unit": instance, "port": port})
        for port, components in carried.items()
        if set(components) != set(streams[0])
    ]


def _outside_domain(instance: Mapping[str, Any], manifest: Mapping[str, Any]) -> list[Coded]:
    """`external_parameter_out_of_range` for each number outside the range in which the model may
    be called: before a child starts, and for a setting the only place where it is judged."""
    found = []
    for parameter in manifest["parameters"]:
        name, entry = parameter["name"], instance["parameters"].get(parameter["name"])
        if not isinstance(entry, Mapping) or "value" not in entry:
            continue  # `parameter_refusals` judges its form
        try:
            value, _ = convert_input_value(
                name, entry["value"], entry["unit"], entry["kind"], entry["kind"], name, None, {}
            )
        except (KeyError, TypeError, ValueError):
            continue
        low, high = (parameter["domain"].get(end, value) for end in ("min", "max"))
        if not low <= value <= high:
            limit = low if value < low else high
            params = {"unit": instance["id"], "parameter": name}
            params |= {"value": f"{value:.6g}", "limit": f"{limit:.6g}"}
            found.append(Coded("external_parameter_out_of_range", params))
    return found


def _external_refusals(
    document: Mapping[str, Any], instance: Mapping[str, Any], manifest: Mapping[str, Any]
) -> list[Coded]:
    """What an external unit does not take of the revision (module docstring)."""
    if manifest["execution"]["class"] != EXTERNAL_PROCESS:
        return []
    name = instance["id"]
    carried = _carried_by_port(document, name)
    return [
        *external_stream_refusals(document, name),
        *_unconnected(name, manifest, carried),
        *_unknown_components(name, manifest, carried),
        *_outside_domain(instance, manifest),
    ]


def _ring_refusals(
    document: Mapping[str, Any], units: Mapping[tuple[str, str], Registered]
) -> list[Coded]:
    """`external_ring` for each closed ring of direct connections between external units: no start
    can set their outlets one after another (`units_v2.external_order`)."""
    ends: dict[str, tuple[list[str], list[str]]] = {
        instance["id"]: ([], [])
        for instance in document["instances"]
        if _is_external(units.get((instance["model"]["id"], instance["model"]["version"])))
    }
    for connection in document["connections"]:
        if connection["kind"] != "material":
            continue
        for end, side in (("to", 0), ("from", 1)):
            name = connection[end].get("instance")
            if name in ends:
                ends[name][side].append(connection["id"])
    return [
        Coded("external_ring", {"unit": unit, "connections": ", ".join(ring)})
        for unit, ring in closed_rings(ends)
    ]


def _is_external(unit: Registered | None) -> bool:
    return unit is not None and unit.document["payload"]["execution"]["class"] == EXTERNAL_PROCESS


def signal_models(units: Mapping[tuple[str, str], Registered]) -> frozenset[str]:
    """The models whose signal ports are built: the controllers, and the co-simulated units that
    say what they exchange (`units_v2.cosimulation`)."""
    return frozenset(CONTROLLERS) | {model for (model, _), u in units.items() if exchanges(u)}


def _connection_unbuilt(
    connection: Mapping[str, Any], models: Mapping[str, str], built: Collection[str]
) -> Coded | None:
    """A signal connection with a port end on a unit that is not of the `built` models."""
    if connection["kind"] == "signal" and _foreign_port(connection, models, built):
        return _unavailable(f"signal_port:{connection['id']}", "F6-WO7b")
    return None


def _models(document: Mapping[str, Any]) -> dict[str, str]:
    """Each instance's model id."""
    return {i["id"]: i["model"]["id"] for i in document["instances"]}


def _foreign_port(
    connection: Mapping[str, Any], models: Mapping[str, str], built: Collection[str]
) -> bool:
    """A signal connection with a port end on a unit that is not of the `built` models."""
    ends = (connection["from"], connection["to"])
    return any("port" in e and models.get(e.get("instance")) not in built for e in ends)


def _probe(
    cid: str, target: Mapping[str, Any], kind: str, energies: Mapping[str, str]
) -> SpecificationRow | Coded:
    """A probe target as a specification's (module docstring), or its refusal."""
    dims = tuple(KINDS[kind])
    derived = target.get("derived")
    if derived is not None:
        if derived not in DERIVED or "component" in target or "phase" in target:
            return _unavailable(f"derived:{derived}", "F6-WO5")
        if kind != DERIVED[derived]:
            return Coded("signal_kind_mismatch", {"connection": cid})
        x_input = VariableId(tuple(cid.split("/")), "x", (derived,)).render()
        return SpecificationRow(cid, x_input, kind, 0.0, dims, (derived, target["stream"]))
    if not target.keys() & {"variable", "signal", "energy"}:
        return _unavailable("specification_target:legacy", LEGACY_FOUNDATION)
    return SpecificationRow(cid, _target_variable(target, energies), kind, 0.0, dims)


def _sink(sink: Mapping[str, Any]) -> tuple[str, str]:
    """A sink's parameter id and F2's `parameter_binding_conflict` target name."""
    if "specification" in sink:
        name = sink["specification"]
        return VariableId(tuple(name.split("/")), "p").render(), f"specification:{name}"
    instance, parameter = sink["instance"], sink["parameter"]
    owner = tuple(instance.split("/"))
    return VariableId(owner, "p", (parameter,)).render(), f"{instance}.{parameter}"


def _sunk_into(to: Mapping[str, Any], sinks: set[str], refusals: list[Coded]) -> str | None:
    """The parameter id a signal sinks into, added to `sinks` (a second sink into one id is F2's
    `parameter_binding_conflict`, appended to `refusals`); `None` into a unit port."""
    if "port" in to:
        return None
    sink, name = _sink(to)
    if sink in sinks:
        refusals.append(Coded("parameter_binding_conflict", {"target": name}))
    sinks.add(sink)
    return sink


def signal_rows(
    revision: RevisionV2, built: Collection[str] = CONTROLLERS
) -> tuple[tuple[SignalRow, ...], tuple[Coded, ...]]:
    """The revision's signal connections from a probe as `SignalRow`s, in `connections` order,
    and the refusals of those not lowered (module docstring); a unit port end is `_unbuilt`'s, but
    for the `built` models (`signal_models`)."""
    rows: list[SignalRow] = []
    refusals: list[Coded] = []
    sinks: set[str] = set()
    kinds = {s["id"]: s["kind"] for s in revision.document["specifications"]}
    models = _models(revision.document)
    energies = _energy_variables(revision.document)
    for connection in revision.document["connections"]:
        if connection["kind"] != "signal" or _foreign_port(connection, models, built):
            continue
        cid, kind, to = connection["id"], connection["quantity_kind"], connection["to"]
        source = connection["from"]
        probe = _probe(cid, source["probe"], kind, energies) if "probe" in source else None
        sink = _sunk_into(to, sinks, refusals)
        if kinds.get(to.get("specification"), kind) != kind:
            refusals.append(Coded("signal_kind_mismatch", {"connection": cid}))
        if isinstance(probe, Coded):
            refusals.append(probe)
        else:
            rows.append(SignalRow(cid, kind, tuple(KINDS[kind]), probe, sink))
    return tuple(rows), tuple(refusals)


#: The manifest kind of a port or parameter whose kind is its connection's (`std.pid.FROM_PORT`).
_FROM_PORT: Final = "from_port"


def _manipulable_refusals(
    document: Mapping[str, Any], units: Mapping[tuple[str, str], Registered]
) -> list[Coded]:
    """A signal sink into a v2 unit's parameter its manifest does not declare `manipulable`, or
    declares of another kind than the signal's (F2's codes); a `from_port` kind is the loop's,
    `application.v2_controllers.loop_refusals`' check."""
    models = {i["id"]: (i["model"]["id"], i["model"]["version"]) for i in document["instances"]}
    found: list[Coded] = []
    for connection in document["connections"]:
        sink = connection["to"]
        if connection["kind"] != "signal" or "parameter" not in sink:
            continue
        unit = units.get(models.get(sink["instance"], ("", "")))
        if unit is None:  # F2's `instance_missing`, or the instance's own refusal
            continue
        parameters = unit.document["payload"]["parameters"]
        kinds = {p["name"]: p["quantity_kind"] for p in parameters if p["manipulable"]}
        if sink["parameter"] not in kinds:
            params = {"instance": sink["instance"], "parameter": sink["parameter"]}
            found.append(Coded("parameter_not_manipulable", params))
        elif kinds[sink["parameter"]] not in (connection["quantity_kind"], _FROM_PORT):
            found.append(Coded("signal_kind_mismatch", {"connection": connection["id"]}))
    return found


def _undeclared_parameters(
    instance: Mapping[str, Any], manifest: Mapping[str, Any]
) -> Iterator[Coded]:
    """A parameter of `instance` its unit's manifest does not declare: nothing would read it."""
    declared = {p["name"] for p in manifest.get("parameters") or ()}
    for name in instance["parameters"]:
        if name not in declared:
            yield Coded("parameter_unsupported", {"instance": instance["id"], "parameter": name})


def derived_targets(document: Mapping[str, Any], rows: Sequence[SpecificationRow]) -> list[Coded]:
    """The compiler's refusals of `rows`' derived targets that read the revision alone (module
    docstring; DECISION W3-WO13-3), in `units_v2.compile._derived`'s order: an unknown stream
    first, then an X without an XP point."""
    from openflowsheet.units_v2.compile import _XP_SPECS

    material = {c["id"] for c in document["connections"] if c["kind"] == "material"}
    found: list[Coded] = []
    for row in rows:
        if row.derived is None:
            continue
        quantity, stream = row.derived
        if stream not in material:
            found.append(Coded("specification_target_unknown", {"specification": row.id}))
        elif quantity not in _XP_SPECS:
            found.append(_unavailable(f"state_point_spec:{quantity}/P", "F5-WO1"))
    return found


def owner_of(vid: str) -> str:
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
    the instance's parameters as `parameter_value` gives them, after `parameter_refusals` and the
    instance-level `references_refusals`), bound on its material ports as the run binds them,
    and its energy ports (a connected one owns no variable, L07-SPEC1 S1-R6),
    with its reactions (Amendment 9-1; the stoichiometry in component-set order: the owned ids
    `xi[<r>]` read the reaction ids only). `compile_units` adds exactly these to its kinds
    (`_checked` holds the contribution's owned variables to them). The binding carries no
    definition SHA and no method set: the owned ids (D4) read neither."""
    from openflowsheet.application.v2_compiled_run import (
        _builder,
        bound_reactions,
        parameter_refusals,
        parameter_value,
        referenced_reactions,
        references_refusals,
    )
    from openflowsheet.units_v2.types import BoundConnection, UnitBinding

    model = instance["model"]
    builder = _builder(registry, model["id"], model["version"])
    reactions = referenced_reactions(document, instance)
    if (
        isinstance(builder, Coded)
        or parameter_refusals(manifest, instance, reactions)
        or references_refusals(document, instance, manifest, ())
    ):
        return None
    ports: dict[str, list[BoundConnection]] = {}
    for connection in document["connections"]:
        if connection["kind"] == "signal":
            continue
        for end in ("from", "to"):
            if connection[end].get("instance") == instance["id"]:
                found = BoundConnection(connection["id"], None, ())
                ports.setdefault(connection[end]["port"], []).append(found)
    try:
        declared = {p["name"]: p["quantity_kind"] for p in manifest.get("parameters") or ()}
        unit = builder(
            {n: parameter_value(n, e, declared.get(n)) for n, e in instance["parameters"].items()}
        )
        components = [entry["id"] for entry in document["component_set"]["components"]]
        binding = UnitBinding(
            instance["id"],
            {},
            {p: tuple(found) for p, found in ports.items()},
            {},
            "steady",
            bound_reactions(reactions, components),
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
        instance = instances.get(owner_of(vid)) if isinstance(vid, str) else None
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


def steady_refusals(document: Mapping[str, Any], registry: Registry | None = None) -> list[Coded]:
    """`mode_unsupported(steady, <instance>)` for each instance of a v2 unit without a steady mode
    (ADR 0066 A-3b; `docs/design/F7-refresh.md` 3.7), in document order."""
    units = v2_units(_registry(registry))
    found = []
    for instance in document["instances"]:
        unit = units.get((instance["model"]["id"], instance["model"]["version"]))
        if unit is not None and "steady" not in unit.document["payload"]["modes"]:
            params = {"mode": "steady", "instance": instance["id"]}
            found.append(Coded("mode_unsupported", params))
    return found


def _method(method: Any, registry: Registry) -> Registered | None:
    """The registered `property_method` `method` names, `None` where it names none (the
    MethodSet object form, an unknown id or a version the registry cannot read)."""
    if not isinstance(method, str):
        return None
    try:
        return registry.resolve("property_method", method)
    except (KeyError, ValueError):
        return None


def _method_refusals(methods: Iterable[Any], registry: Registry) -> list[Coded]:
    """The refusals of the sets of `methods` (the default, the overrides') that `_method` names
    no registered method for: an unregistered method by its id."""
    return [
        _unavailable(f"property_method:{method}", "F4")
        if isinstance(method, str)
        else _unavailable("property_methods", "F6-WO5")
        for method in methods
        if _method(method, registry) is None
    ]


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
    from openflowsheet.revision_v2 import body_refusals, method_overrides

    found_registry = _registry(registry)
    document = revision.document
    units = v2_units(found_registry)
    built = signal_models(units)
    refusals = [*body_refusals(document), *_unbuilt(document, _reacting(document, units), built)]
    refusals.extend(_multiplicity_refusals(document, units))
    refusals.extend(_ring_refusals(document, units))
    refusals.extend(_coordinate_refusals(document, units))
    rows, refused = specification_rows(revision)
    refusals.extend(refused)
    refusals.extend(derived_targets(document, rows))
    refusals.extend(signal_rows(revision, built)[1])
    refusals.extend(_manipulable_refusals(document, units))
    targets = unit_field_targets(revision, found_registry).values()
    refusals.extend(coded for coded in targets if coded is not None)
    overrides, refused_overrides = method_overrides(document)
    refusals.extend(refused_overrides)
    default = document["property_methods"]["default"]
    refusals.extend(_method_refusals((default, *overrides.values()), found_registry))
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
            refusals.append(_legacy_refusal(model["id"]))
            continue
        manifest = unit.document["payload"]
        refusals.extend(_external_refusals(document, instance, manifest))
        role = role_refusal(instance["id"], instance["semantic_role"], manifest)
        if role is not None:
            refusals.append(role)
        refusals.extend(_undeclared_parameters(instance, manifest))
        # F4-BND §4.1: the instance's own method set, the override's else the default's
        method = _method(overrides.get(instance["id"], default), found_registry)
        if method is None:
            continue
        side = _sides(
            unit, method, _side_templates(instance["id"], manifest, document), found_registry
        )
        if side is not None:
            refusals.append(side)
    unique = {coded.sort_key(): coded for coded in refusals}
    return tuple(unique[key] for key in sorted(unique))
