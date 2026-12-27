"""A v2 unit instance against its manifest and the revision's reaction sets (ADR 0065 Amendment
9-1 to 9-3), for the v2-compiled route (`application.v2_compiled_run`) and owned-id discovery
(`units_v2.binding`).

- `referenced_reactions`: an instance's reactions, those of the reaction sets its `references`
  name, in `references` order and then each set's `reactions` order (9-1); a reference naming no
  set adds none.
- `references_refusals`: `references_invalid(<instance>, <reason>)` for an instance whose manifest
  declares `reactions`, at most one per reason, in 9-1's order (`REASONS`).
- `key_admitted`: a component parameter's value (9-2): a string naming a component whose
  coefficient in the instance's one reaction is negative.
- `indexed`: whether an instance parameter value is 9-3's map `{<component id>: Quantity}` (a
  Quantity's members are not all objects, a string is not a mapping).
- `parameter_value`, `parameter_refusals`: a parameter's value as the unit's factory takes it, and
  the instance's parameters against its manifest.
- `carried_refusals`: a carried-indexed parameter's map against the unit's carried index (9-3).
- `unit_ports`: the instance's material connections, by port and as inlets and outlets.
- `bound_reactions`: `UnitBinding.reactions` (9-1) in a given component order.
- `heat_intervals`: `verify.v2_certificate.UnitTerms.heat_ports` (D11), the manifest's `heat_ports`
  on the instance's connections and points;
- `reaction_terms`: `verify.v2_certificate.UnitTerms.reactions` (9-5), ν from the revision.
- `reaction_heat_notices`: 9-6's `reaction_heat_datum(<instance>, <component>)` evidence notices.

A coefficient is ADR 0062 D11's `[p, q]`, the rational p / q (q >= 1, p != 0); its sign is p's.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from dataclasses import fields
from fractions import Fraction
from types import MappingProxyType
from typing import Any, Final

from openflowsheet.application.v2_kinetics import bound_rate, required_rates
from openflowsheet.material.layout import ConnectionLayout
from openflowsheet.material.vid import VariableId
from openflowsheet.methods.convention import ELEMENTAL
from openflowsheet.registry.tokens import Coded
from openflowsheet.revision_v2.validate import FROM_PORT
from openflowsheet.thermo.conventions import is_reaction_consistent
from openflowsheet.units import KINDS, convert_input_value
from openflowsheet.units_v2.manifest import material_sides
from openflowsheet.units_v2.types import BoundRate, BoundReaction, ParameterValue
from openflowsheet.verify.plug_flow_check import PlugPath
from openflowsheet.verify.rate_check import RateTerms
from openflowsheet.verify.reaction_check import Conserved
from openflowsheet.verify.v2_heat import HeatEnd, HeatInterval

__all__ = [
    "REASONS",
    "bound_reactions",
    "carried_refusals",
    "conserved_terms",
    "kinetic_terms",
    "heat_intervals",
    "indexed",
    "key_admitted",
    "parameter_refusals",
    "parameter_value",
    "reaction_heat_notices",
    "node_count",
    "plug_path",
    "reaction_terms",
    "referenced_reactions",
    "references_refusals",
    "referenced_rates",
    "unit_ports",
    "with_defaults",
]

#: `references_invalid`'s reasons in 9-1's order, then ADR 0082 D6's: a unit that computes rates
#: and a set without them.
REASONS: Final = ("unknown", "count", "duplicate", "not_carried", "one_sided", "kinetics")


def _sign(coefficient: Sequence[int]) -> int:
    """The sign of p / q: q >= 1 and p != 0 (the schema's `coefficient`)."""
    return 1 if coefficient[0] > 0 else -1


def _sets(document: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    return {found["id"]: found for found in document.get("reaction_sets", ())}


def referenced_reactions(
    document: Mapping[str, Any], instance: Mapping[str, Any]
) -> list[Mapping[str, Any]]:
    """The instance's reactions (module docstring)."""
    sets = _sets(document)
    return [
        reaction
        for name in instance.get("references", ())
        if name in sets
        for reaction in sets[name]["reactions"]
    ]


def _count_broken(multiplicity: int | str, count: int) -> bool:
    return count == 0 or (multiplicity != "many" and count != multiplicity)


def references_refusals(
    document: Mapping[str, Any],
    instance: Mapping[str, Any],
    manifest: Mapping[str, Any],
    carried: Sequence[Sequence[str]],
) -> list[Coded]:
    """9-1's `references_invalid` of `instance` (none when its manifest declares no `reactions`);
    `carried` is the carried index of each material connection of the unit."""
    declared = manifest.get("reactions")
    if declared is None:
        return []
    sets = _sets(document)
    reactions = referenced_reactions(document, instance)
    ids = [reaction["id"] for reaction in reactions]
    involved = [
        [(c, _sign(coefficient)) for c, coefficient in r["stoichiometry"].items()]
        for r in reactions
    ]
    broken = {
        "unknown": any(name not in sets for name in instance.get("references", ())),
        "count": _count_broken(declared["multiplicity"], len(reactions)),
        "duplicate": len(set(ids)) != len(ids),
        "not_carried": any(
            c not in index for terms in involved for c, _ in terms for index in carried
        ),
        "one_sided": any(not ({-1, 1} <= {sign for _, sign in terms}) for terms in involved),
    }
    refused: list[Coded] = []
    if declared.get("kinetics") == "required":
        used = [sets[name] for name in instance.get("references", ()) if name in sets]
        reasons, refused = required_rates(used, carried)
        broken.update(dict.fromkeys(reasons, True))
    return [
        *(
            Coded("references_invalid", {"instance": instance["id"], "reason": reason})
            for reason in REASONS
            if broken.get(reason)
        ),
        *refused,
    ]


def key_admitted(value: Any, reactions: Sequence[Mapping[str, Any]]) -> bool:
    """9-2: `value` names a component whose coefficient in the one reaction is negative."""
    if not isinstance(value, str) or len(reactions) != 1:
        return False
    coefficient = reactions[0]["stoichiometry"].get(value)
    return coefficient is not None and _sign(coefficient) < 0


def indexed(value: Any) -> bool:
    """9-3's map arm: a non-empty mapping whose members are all mappings (Quantities)."""
    return (
        isinstance(value, Mapping)
        and bool(value)
        and all(isinstance(member, Mapping) for member in value.values())
    )


def _si(name: str, entry: Mapping[str, Any], declared: str | None) -> float:
    kind = entry["kind"]
    required = kind if declared in (None, FROM_PORT) else declared
    value, _ = convert_input_value(
        name, entry["value"], entry["unit"], kind, required, "", None, {}
    )
    return float(value)


def parameter_value(
    name: str, entry: Mapping[str, Any] | str, declared: str | None
) -> ParameterValue:
    """An instance parameter as the unit's factory takes it: a quantity in SI (`_si`), a choice
    or component parameter's string as given (LINE07-X08 ruling 6, ADR 0065 Amendment 9-2;
    `parameter_refusals` admitted it), a carried-indexed parameter's map (Amendment 9-3) as its
    values in SI by component, in the map's order (`_topology` reorders it to carried order).
    `declared` is the manifest's `quantity_kind` (`None` for a name it does not declare); a
    quantity of another kind is not converted."""
    if isinstance(entry, str):
        return entry
    if indexed(entry):
        return {c: _si(f"{name}[{c}]", quantity, declared) for c, quantity in entry.items()}
    return _si(name, entry, declared)


def _choice(declared: Mapping[str, Any]) -> bool:
    """A choice parameter (ADR 0065 D2 as amended by LINE07-X08 ruling 6): structural, not
    manipulable, dimensionless, its `domain.values` all strings."""
    values = (declared.get("domain") or {}).get("values") or ()
    return (
        declared.get("structural") is True
        and declared.get("manipulable") is False
        and declared.get("quantity_kind") == "dimensionless"
        and bool(values)
        and all(isinstance(v, str) for v in values)
    )


def _admitted(
    found: Mapping[str, Any] | None, entry: Any, reactions: Sequence[Mapping[str, Any]]
) -> bool:
    """Whether `entry` is a value of the declared parameter `found` (`parameter_refusals`)."""
    if found is None:
        return not isinstance(entry, str) and not indexed(entry)
    if "values_from" in found["domain"]:
        return key_admitted(entry, reactions)
    if found.get("index") == "carried":
        return indexed(entry)
    if isinstance(entry, str):
        return _choice(found) and entry in found["domain"]["values"]
    return not _choice(found) and not indexed(entry)


def _of_kind(quantity: Mapping[str, Any], declared: str) -> bool:
    """Whether `quantity` is of the manifest's kind `declared`, with that kind's registered
    dimension. A `from_port` parameter's kind is its port's (`controller_refusals`' caller), so
    only its dimension is judged here."""
    kind = quantity.get("kind")
    if not isinstance(kind, str) or declared not in (FROM_PORT, kind) or kind not in KINDS:
        return False
    return quantity.get("dimension") == list(KINDS[kind])


def _mistyped(found: Mapping[str, Any] | None, name: str, entry: Any) -> Iterator[str]:
    """The names of the admitted `entry`'s quantities that are not `_of_kind`: `<name>`, or
    `<name>[<c>]` for a member of a carried-indexed map (map order)."""
    if found is None or isinstance(entry, str):
        return
    members = (
        ((f"{name}[{c}]", quantity) for c, quantity in entry.items())
        if indexed(entry)
        else ((name, entry),)
    )
    yield from (at for at, quantity in members if not _of_kind(quantity, found["quantity_kind"]))


def parameter_refusals(
    manifest: Mapping[str, Any],
    instance: Mapping[str, Any],
    reactions: Sequence[Mapping[str, Any]] = (),
) -> list[Coded]:
    """The instance's parameters against its manifest (LINE07-X08 ruling 6; ADR 0065 Amendment
    9-2, 9-3), `reactions` the instance's (`referenced_reactions`): a string only on a choice
    parameter and only one of its `values`, or on a component parameter naming a component whose
    coefficient in the one reaction is negative; a map only on a carried-indexed parameter, which
    takes nothing else; any other value is `parameter_quantity_invalid` (a name the manifest does
    not declare is `admit`'s `parameter_unsupported`). A quantity, and each member of a map, is of
    the parameter's declared `quantity_kind` and that kind's registered dimension
    (FINDING LINE08-KIND), else the same code (`<name>[<c>]` for a member). Then each manifest
    parameter the instance omits is `parameter_missing` (D2: every parameter is required, but for
    one with a `default_from`, which only a unit without a steady mode has: `with_defaults`). The
    map's members against the unit's carried index are `carried_refusals`'."""
    declared = {p["name"]: p for p in manifest.get("parameters") or ()}
    refusals: list[Coded] = []
    for name, entry in instance["parameters"].items():
        found = declared.get(name)
        wrong = _mistyped(found, name, entry) if _admitted(found, entry, reactions) else (name,)
        refusals.extend(
            Coded("parameter_quantity_invalid", {"instance": instance["id"], "parameter": at})
            for at in wrong
        )
    refusals.extend(
        Coded("parameter_missing", {"instance": instance["id"], "parameter": name})
        for name, parameter in declared.items()
        if name not in instance["parameters"] and "default_from" not in parameter
    )
    return refusals


def with_defaults(manifest: Mapping[str, Any], instance: Mapping[str, Any]) -> dict[str, Any]:
    """`instance`, admitted by `parameter_refusals`, with the value of the parameter that its
    `default_from` names for each one it leaves out (`docs/design/F7-rulings-R3.md` section 7)."""
    given = instance["parameters"]
    taken = {
        p["name"]: given[p["default_from"]]
        for p in manifest["parameters"]
        if "default_from" in p and p["name"] not in given
    }
    return {**instance, "parameters": {**given, **taken}} if taken else dict(instance)


def carried_refusals(
    instance: Mapping[str, Any],
    manifest: Mapping[str, Any],
    carried: tuple[str, ...] | None,
) -> list[Coded]:
    """9-3 against the unit's carried index `carried` (`None` when a connection's carried index is
    not one component per amount): each carried-indexed parameter is
    `construct_unavailable(parameter_index:<instance>.<name>, F6)` then, or else each member
    naming no carried amount `parameter_quantity_invalid(<instance>, <name>[<c>])` (map order)
    and each carried amount without a member `parameter_missing(<instance>, <name>[<c>])`
    (carried order). A parameter the instance omits or gives in another form is not judged
    here (`parameter_refusals`)."""
    found: list[Coded] = []
    values = instance["parameters"]
    for declared in manifest.get("parameters") or ():
        name = declared["name"]
        if declared.get("index") != "carried" or not indexed(values.get(name)):
            continue
        if carried is None:
            construct = f"parameter_index:{instance['id']}.{name}"
            found.append(
                Coded("construct_unavailable", {"construct": construct, "foundation": "F6"})
            )
            continue
        given = values[name]
        found.extend(
            Coded(
                "parameter_quantity_invalid",
                {"instance": instance["id"], "parameter": f"{name}[{c}]"},
            )
            for c in given
            if c not in carried
        )
        found.extend(
            Coded("parameter_missing", {"instance": instance["id"], "parameter": f"{name}[{c}]"})
            for c in carried
            if c not in given
        )
    return found


def referenced_rates(
    document: Mapping[str, Any], instance: Mapping[str, Any], order: Sequence[str]
) -> dict[str, BoundRate | None]:
    """The rate of each reaction of the instance's sets (ADR 0082 D6); `None` without kinetics."""
    sets = _sets(document)
    return {
        reaction["id"]: bound_rate(sets[name].get("kinetics"), reaction["id"], order)
        for name in instance.get("references", ())
        if name in sets
        for reaction in sets[name]["reactions"]
    }


def bound_reactions(
    reactions: Sequence[Mapping[str, Any]],
    order: Sequence[str],
    rates: Mapping[str, BoundRate | None] = MappingProxyType({}),
) -> tuple[BoundReaction, ...]:
    """9-1's `UnitBinding.reactions`: (component, p, q) of each coefficient (none is zero) in
    `order` (a component outside `order` is left out: `references_invalid(not_carried)` refuses
    it on the route)."""
    return tuple(
        BoundReaction(
            reaction["id"],
            tuple(
                (c, *reaction["stoichiometry"][c]) for c in order if c in reaction["stoichiometry"]
            ),
            rates.get(reaction["id"]),
        )
        for reaction in reactions
    )


def reaction_terms(
    instance: str, reactions: Sequence[Mapping[str, Any]], nodes: int = 0
) -> tuple[tuple[str, Mapping[str, float]], ...]:
    """9-5: per reaction of `instance` its extent's id `<instance>~xi[<r>]` (D4) and ν by
    component, the double nearest p / q of each coefficient, in the stoichiometry's order (read
    from the revision, never from the unit's declaration). Of a unit with `nodes` the extents are
    those of the last node, its outlet."""
    last = (str(nodes),) if nodes else ()
    return tuple(
        (
            VariableId(tuple(instance.split("/")), "xi", (reaction["id"], *last)).render(),
            {c: p / q for c, (p, q) in reaction["stoichiometry"].items()},
        )
        for reaction in reactions
    )


def conserved_terms(
    manifest: Mapping[str, Any], reactions: Sequence[Mapping[str, Any]]
) -> Conserved | None:
    """What the verifier is told of a unit whose points declare a `basis` (ADR 0082 D1): the basis
    by point and the exact ν of the revision's reactions; `None` for any other unit."""
    points = {p["id"]: p["basis"] for p in manifest["state_points"] if "basis" in p}
    if not points:
        return None
    nu = [{c: Fraction(p, q) for c, (p, q) in r["stoichiometry"].items()} for r in reactions]
    return Conserved(points, tuple(nu))


def kinetic_terms(
    manifest: Mapping[str, Any],
    instance: str,
    reactions: Sequence[Mapping[str, Any]],
    rates: Mapping[str, BoundRate | None],
    nodes: int = 0,
) -> tuple[RateTerms, ...]:
    """What the verifier is told of the rates of a unit that requires kinetics (ADR 0082 D6): the
    revision's constants in SI, ν and the orders; `()` for any other unit."""
    if (manifest.get("reactions") or {}).get("kinetics") != "required":
        return ()
    found = []
    for reaction, (extent, nu) in zip(
        reactions, reaction_terms(instance, reactions, nodes), strict=True
    ):
        rate = rates[reaction["id"]]
        if rate is None:
            raise ValueError(f"{instance}: reaction {reaction['id']!r} has no rate")
        members = {f.name: getattr(rate, f.name) for f in fields(rate) if f.name != "orders"}
        orders = dict(rate.orders)
        found.append(RateTerms(reaction["id"], extent, nu, orders=orders, **members))
    return tuple(found)


def node_count(manifest: Mapping[str, Any], parameters: Mapping[str, Any]) -> int:
    """The length of the instance's index `node` (ADR 0082 D3); 0 without one."""
    nodes = manifest.get("nodes")
    return 0 if nodes is None else int(nodes["per"] * parameters[nodes["parameter"]])


def plug_path(
    instance: str, reactions: Sequence[Mapping[str, Any]], nodes: int, parameters: Mapping[str, Any]
) -> PlugPath | None:
    """What the verifier is told of a unit with `nodes`: N, the extents by node and T_R."""
    if not nodes:
        return None
    owner = tuple(instance.split("/"))
    extents = tuple(
        tuple(
            VariableId(owner, "xi", (reaction["id"], str(k))).render() for k in range(1, nodes + 1)
        )
        for reaction in reactions
    )
    isothermal = parameters.get("thermal") == "isothermal"
    temperature = VariableId(owner, "x", ("t_reactor",)).render() if isothermal else None
    return PlugPath(int(parameters["elements"]), extents, temperature)


def heat_intervals(
    instance: str, manifest: Mapping[str, Any], ports: Mapping[str, Sequence[Any]]
) -> dict[str, HeatInterval]:
    """D11: per `heat_ports` entry of `manifest`, by its port, the interval's two ends: the side's
    connections (`ports`, by material port) at the inlet or the outlet, or the instance's point."""
    sides = material_sides(manifest)
    directions = {port["name"]: port["direction"] for port in manifest["ports"]}

    def end(named: str, direction: str, side: str) -> HeatEnd:
        if named != direction:
            return HeatEnd(point=f"{instance}#{named}")
        chosen = (p for p, s in sides.items() if s == side and directions[p] == direction)
        return HeatEnd(tuple(c.connection for port in chosen for c in ports.get(port, ())))

    return {
        entry["port"]: HeatInterval(
            end(entry["from"], "inlet", entry["side"]), end(entry["to"], "outlet", entry["side"])
        )
        for entry in manifest["heat_ports"]
    }


def _formation_datum(record: Mapping[str, Any], convention: str) -> bool:
    """9-6: whether a component's enthalpy carries a formation datum on `convention`: on
    `ELEMENTAL-ref-v1` its record has a `formation` entry in its anchor phase (ADR 0063 D4 step
    4's Δf h°, not Q2.R4's datum 0); on a native convention, the convention is in ADR 0011 D2's
    reaction-consistent set."""
    if convention != ELEMENTAL:
        return is_reaction_consistent(convention)
    anchor = record.get("anchor_phase")
    return any(entry["phase"] == anchor for entry in record.get("formation") or ())


def reaction_heat_notices(
    document: Mapping[str, Any], records: Mapping[str, Mapping[str, Any]], convention: str
) -> tuple[Coded, ...]:
    """9-6: `reaction_heat_datum(<instance>, <c>)` for each instance with reactions and each
    component c with a coefficient in one of them, once per pair (instance order, then first
    appearance), unless c's enthalpy carries a formation datum on the run's `convention`;
    `records` are the locked records by component id. Evidence, not verification: the writer
    (`run.evidence.run_evidence`) sorts them with D6's other notices."""
    pairs = dict.fromkeys(
        (instance["id"], c)
        for instance in document["instances"]
        for reaction in referenced_reactions(document, instance)
        for c in reaction["stoichiometry"]
    )
    return tuple(
        Coded("reaction_heat_datum", {"instance": instance, "component": c})
        for instance, c in pairs
        if not _formation_datum(records[c], convention)
    )


def unit_ports(
    document: Mapping[str, Any], instance: str, layouts: Mapping[str, ConnectionLayout]
) -> tuple[dict[str, list[ConnectionLayout]], list[str], list[str]]:
    """The instance's material connections by port (document order), its inlet and its outlet
    connection ids."""
    ports: dict[str, list[ConnectionLayout]] = {}
    inlets: list[str] = []
    outlets: list[str] = []
    for connection in document["connections"]:
        if connection["kind"] != "material":
            continue
        for end in ("from", "to"):
            if connection[end].get("instance") == instance:
                ports.setdefault(connection[end]["port"], []).append(layouts[connection["id"]])
                (outlets if end == "from" else inlets).append(connection["id"])
    return ports, inlets, outlets
