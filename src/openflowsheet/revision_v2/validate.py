"""The rules of a v2 revision a schema cannot state (ADR 0062 D3, D4, D9 to D11), as typed codes.

`validate(revision, context)` returns `(errors, notices)`, each sorted by code and then params
(UTF-8), duplicates dropped. The codes are ADR 0062's catalogue table and, for a structural
fault it names no code for, the existing catalogue's: `id_duplicate(id)`, `component_unknown
(component)`, `instance_missing(instance)`, `model_unsupported(instance, model)`,
`port_unsupported(instance, port)`, `connection_kind_unsupported(connection, port)`,
`port_direction_conflict(connection, port)` (a material or signal connection's; an energy port's
direction is its sign convention, L07-SPEC1 S1-R3), `specification_target_unknown(specification)`,
and `schema_invalid(pointer)` for a rule of D3 or D11 the catalogue has no code for (a reference
that resolves to nothing, a reduced coefficient, one `mixed` substream, increasing grid edges; F2
decision WO4-4). A port is named `<instance>.<port>`.

`context` holds what the document refers to and does not contain: each component's facts (from
its record, ADR 0061), each attribute kind's payload (D5), each model's ports and manipulable
parameters (its manifest), the legacy providers and native conventions known, the components a
property method confines to a phase model (Q8.R7) and those it can form an equilibrium solid of
(Q8.R1). F2-WO6 builds it from the stores; tests build it by hand.

Notices are recorded limitations, not refusals: `species_basis_not_monotone(definition,
substream)` (Q3.R1 (iii)) and `molar_mass_inconsistent(definition, substream, species)` (Q3.R7,
the validation class, as the record service reports it).

`state_refusals` checks one material state of a laid-out connection (D4, Q3.R1 (iii), Q3.R4):
`attribute_on_zero_parent`, `group_amount_negative` and, for a feed, `feed_not_electroneutral`.
Energy and signal connections, probes and parameter sinks are validated here and refused at
binding (`construct_unavailable(<construct>, F6)`, D9), which is F2-WO6's.
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any, Final

from openflowsheet.material.basis import SpeciesBasis, check_basis, group_molar_masses
from openflowsheet.material.definitions import LEGACY_TEMPLATE, normalise_instance, species_basis
from openflowsheet.material.layout import (
    AttributeKind,
    ComponentFacts,
    ConnectionLayout,
    MaterialFacts,
    MaterialLayout,
    Slot,
    Vector,
    draft_connection,
)
from openflowsheet.registry.tokens import Coded
from openflowsheet.revision_v2.confined import confined_reaction_errors, sorbent_basis_errors
from openflowsheet.revision_v2.kinetics import body_refusals
from openflowsheet.revision_v2.parse import RevisionV2

__all__ = [
    "CONVENTION_ELEMENTAL",
    "ELECTRONEUTRALITY_TOLERANCE",
    "ModelFacts",
    "PortFacts",
    "ValidationContext",
    "mixed_solid_candidates",
    "state_refusals",
    "validate",
]

#: D11: the convention every revision may name; a provider's native one comes from the context.
CONVENTION_ELEMENTAL: Final = "ELEMENTAL-ref-v1"
#: Q3.A4: a feed's charge residual |Σ ζ_g b_g| may be at most this times Σ |ζ_g| b_g.
ELECTRONEUTRALITY_TOLERANCE: Final = 1e-12
#: Amount kinds a `kg`-basis component refuses (Q7.R5: a molar input, `amount_basis_mismatch`).
_MOLAR_KINDS: Final = frozenset({"molar_flow", "segment_molar_flow"})
#: The kinds whose port direction is a sign convention, not a rule (L07-SPEC1 S1-R3).
_UNDIRECTED: Final = frozenset({"energy"})
_ENERGY_KINDS: Final = {"heat-v1": "heat_rate", "work-v1": "power"}
_SOLID_KINDS: Final = frozenset({"solid", "nonconventional"})


#: The manifest kind of a signal port or parameter that takes its connection's kind (`std.pid`):
#: nothing to compare here; the compiler's admission checks the loop's kinds against each other.
FROM_PORT: Final = "from_port"


@dataclass(frozen=True, slots=True)
class PortFacts:
    """One port of a model's manifest: its connection kind, direction, the definition templates
    it accepts (`nTP-v1`, `mat-v1`, `heat-v1`, `work-v1`, `signal-v1`) and, for a signal port,
    its quantity kind."""

    kind: str
    direction: str
    definitions: frozenset[str]
    quantity_kind: str | None = None


@dataclass(frozen=True, slots=True)
class ModelFacts:
    """What the validator reads of a model's manifest: its ports, its manipulable parameters
    (name -> quantity kind, D9), whether it is a generic transport unit taking one definition
    on all its material ports (D11), and whether it runs on `h_mass` (a v2 manifest's unit does,
    whatever its namespace; DECISION X01-SEL-1)."""

    ports: Mapping[str, PortFacts]
    manipulable: Mapping[str, str] = field(default_factory=dict)
    one_definition: bool = False
    h_mass: bool = False


@dataclass(frozen=True, slots=True)
class ValidationContext:
    """What a v2 document refers to (see the module docstring), each by id."""

    components: Mapping[str, ComponentFacts]
    attribute_kinds: Mapping[str, AttributeKind]
    models: Mapping[str, ModelFacts]
    providers: frozenset[str] = frozenset()
    conventions: frozenset[str] = frozenset()
    confined: frozenset[str] = frozenset()
    solid_candidates: frozenset[str] = frozenset()


def mixed_solid_candidates(
    instance: Mapping[str, Any], candidates: Sequence[str]
) -> tuple[str, ...]:
    """Q8.R2 at the definition level (E-F2-8's Q8.A2): of a method's equilibrium-solid
    candidates (component ids, in its order), those `mixed` may form in a `mat-v1` instance: the
    `mixed` substream's components that no `solid` or `nonconventional` substream holds."""
    substreams = instance["substreams"]
    mixed = {c for s in substreams if s["kind"] == "mixed" for c in s["components"]}
    solid = {c for s in substreams if s["kind"] in _SOLID_KINDS for c in s["components"]}
    return tuple(c for c in candidates if c in mixed and c not in solid)


# -- helpers ------------------------------------------------------------------------------------


def _coded(code: str, **params: str) -> Coded:
    return Coded(code, params)


def _schema(pointer: str) -> Coded:
    return _coded("schema_invalid", pointer=pointer)


def _duplicates(ids: Sequence[str]) -> Iterator[Coded]:
    for ident, count in Counter(ids).items():
        if count > 1:
            yield _coded("id_duplicate", id=ident)


def method_overrides(document: Mapping[str, Any]) -> tuple[dict[str, str], tuple[Coded, ...]]:
    """`property_methods.overrides` of a v2 document (F4-BND §4.1, ADR 0063 D5 per instance):
    the admitted `{instance: method id}` and the refusals, in document order, each entry's first
    that applies: a `side` (still preview) `construct_unavailable(property_methods:side, F4)`, a
    `method_set` that is not a method id (the MethodSet object form)
    `construct_unavailable(property_methods, F4)`, an instance the document does not hold
    `instance_missing(<instance>)`; then `id_duplicate(<instance>)` per instance overridden twice.
    Whether the id is a registered method is the caller's (`_Checker.methods`, `admit`)."""
    overrides = document["property_methods"]["overrides"]
    instances = {i["id"] for i in document["instances"]}
    admitted: dict[str, str] = {}
    refusals: list[Coded] = []
    for entry in overrides:
        if "side" in entry:
            refusals.append(
                _coded("construct_unavailable", construct="property_methods:side", foundation="F4")
            )
        elif not isinstance(entry["method_set"], str):
            refusals.append(
                _coded("construct_unavailable", construct="property_methods", foundation="F4")
            )
        elif entry["instance"] not in instances:
            refusals.append(_coded("instance_missing", instance=entry["instance"]))
        else:
            admitted[entry["instance"]] = entry["method_set"]
    refusals += _duplicates([entry["instance"] for entry in overrides])
    return admitted, tuple(refusals)


def _stoichiometries(reaction_set: Mapping[str, Any]) -> list[dict[str, Fraction]]:
    """Each reaction of a set as its exact coefficients by component."""
    return [
        {c: Fraction(p, q) for c, (p, q) in reaction["stoichiometry"].items()}
        for reaction in reaction_set["reactions"]
    ]


def _port_name(endpoint: Mapping[str, Any]) -> str:
    return f"{endpoint['instance']}.{endpoint['port']}"


class _Checker:
    """One validation pass; `errors` and `notices` collect as it goes."""

    def __init__(self, revision: RevisionV2, context: ValidationContext) -> None:
        self.document = revision.document
        self.revision = revision
        self.context = context
        self.errors: list[Coded] = []
        self.notices: list[Coded] = []
        self.components = revision.components
        self.definitions: dict[str, Mapping[str, Any]] = {
            d["id"]: d for d in self.document["materials"]["definitions"]
        }
        self.instances = {i["id"]: i for i in self.document["instances"]}
        self.connections = {c["id"]: c for c in self.document["connections"]}
        self.specifications = {s["id"]: s for s in self.document["specifications"]}
        self.reaction_sets = {r["id"]: r for r in self.document["reaction_sets"]}
        self.undrafted = False

    # -- ids, components, methods, conventions ---------------------------------------------

    def ids(self) -> None:
        d = self.document
        for listed in (
            self.components,
            [i["id"] for i in d["instances"]],
            [c["id"] for c in d["connections"]],
            [s["id"] for s in d["specifications"]],
            [m["id"] for m in d["materials"]["definitions"]],
            [r["id"] for r in d["reaction_sets"]],
        ):
            self.errors += _duplicates(listed)
        for reaction_set in d["reaction_sets"]:
            self.errors += _duplicates([r["id"] for r in reaction_set["reactions"]])
        for component in self.components:
            if component not in self.context.components:
                self.errors.append(_coded("component_unknown", component=component))
        for key in d["materials"].get("phase_order_keys", ()):
            if key not in self.components:
                self.errors.append(_coded("component_unknown", component=key))
        self.errors += sorbent_basis_errors(
            self.components, self.context.components, self.context.confined
        )

    def methods(self) -> None:
        convention = self.document["convention"]
        if convention != CONVENTION_ELEMENTAL and convention not in self.context.conventions:
            self.errors.append(
                _coded(
                    "construct_unavailable", construct=f"convention:{convention}", foundation="F4"
                )
            )
        default = self.document["property_methods"]["default"]
        admitted, refused = method_overrides(self.document)
        self.errors += refused
        if not (isinstance(default, str) and default in self.context.providers) or any(
            method not in self.context.providers for method in admitted.values()
        ):
            self.errors.append(
                _coded("construct_unavailable", construct="property_methods", foundation="F4")
            )

    # -- reaction sets ------------------------------------------------------------------------

    def substream_components(self, substream: str) -> set[str]:
        return {
            c
            for d in self.definitions.values()
            for s in d["substreams"]
            if s["id"] == substream
            for c in s["components"]
        }

    def reactions(self) -> None:
        self.errors += body_refusals(self.document)
        for i, reaction_set in enumerate(self.document["reaction_sets"]):
            for j, reaction in enumerate(reaction_set["reactions"]):
                at = f"/reaction_sets/{i}/reactions/{j}"
                self.errors += self.reaction_rules(at, reaction_set["id"], reaction)

    def reaction_rules(self, at: str, name: str, reaction: Mapping[str, Any]) -> Iterator[Coded]:
        """A reaction of the set `name`: each substream of its scope holds a component of some
        definition, `confined_reaction_errors`, and each coefficient is reduced and of a component
        of the document and of the scope."""
        scope: set[str] = set()
        for k, substream in enumerate(reaction["scope"]):
            found = self.substream_components(substream)
            if not found:
                yield _schema(f"{at}/scope/{k}")
            scope |= found
        yield from confined_reaction_errors(name, reaction, self.context.confined)
        for component, (p, q) in reaction["stoichiometry"].items():
            if component not in self.components:
                yield _coded("component_unknown", component=component)
            elif math.gcd(p, q) != 1 or (scope and component not in scope):
                yield _schema(f"{at}/stoichiometry/{component}")

    def fast_reactions(self, name: str | None) -> list[dict[str, Fraction]] | None:
        if name is None:
            return []
        if name not in self.reaction_sets:
            return None
        return _stoichiometries(self.reaction_sets[name])

    # -- definitions (D3, D11) -----------------------------------------------------------------

    def definition_rules(self) -> None:
        for i, (name, definition) in enumerate(self.definitions.items()):
            at = f"/materials/definitions/{i}"
            if definition["thermal_coordinate"] != self.document["materials"]["thermal_coordinate"]:
                self.errors.append(_coded("thermal_coordinate_mismatch", definition=name))
            substreams = definition["substreams"]
            self.errors += _duplicates([s["id"] for s in substreams])
            if sum(s["kind"] == "mixed" for s in substreams) > 1:
                self.errors.append(_schema(f"{at}/substreams"))
            for k, substream in enumerate(substreams):
                self.substream_rules(name, f"{at}/substreams/{k}", substream)
        self.errors += self.solid_role_conflicts()

    def solid_role_conflicts(self) -> Iterator[Coded]:
        """A component placed twice in one definition other than as `mixed` and `solid`, and a
        confined one placed as a solid."""
        placed: dict[tuple[str, str], list[str]] = {}
        for name, definition in self.definitions.items():
            for substream in definition["substreams"]:
                for component in substream["components"]:
                    placed.setdefault((name, component), []).append(substream["kind"])
        for (_, component), kinds in placed.items():
            if len(kinds) > 1 and sorted(kinds) != ["mixed", "solid"]:
                yield _coded("solid_role_conflict", component=component)
            if any(kind in _SOLID_KINDS for kind in kinds) and component in self.context.confined:
                yield _coded("solid_role_conflict", component=component)

    def substream_rules(self, name: str, at: str, substream: Mapping[str, Any]) -> None:
        self.errors += self.substream_component_errors(at, substream)
        self.errors += _grid_errors(at, substream["grids"])
        self.errors += self.attribute_rules(name, at, substream)
        known = all(c in self.context.components for c in substream["components"])
        if "groups" in substream["conserved_basis"] and known:
            self.basis_rules(name, at, substream)

    def substream_component_errors(self, at: str, substream: Mapping[str, Any]) -> Iterator[Coded]:
        """A substream's components are the document's, in its order; a nonconventional
        substream's have a `kg` amount basis."""
        components: list[str] = substream["components"]
        for component in components:
            if component not in self.components:
                yield _coded("component_unknown", component=component)
        positions = [self.components.index(c) for c in components if c in self.components]
        if positions != sorted(positions):
            yield _schema(f"{at}/components")
        if substream["kind"] != "nonconventional":
            return
        for component in components:
            facts = self.context.components.get(component)
            if facts is not None and facts.amount_basis != "kg":
                yield _coded("amount_basis_mismatch", component=component)

    def attribute_rules(self, name: str, at: str, substream: Mapping[str, Any]) -> Iterator[Coded]:
        """The refusals of a substream's attributes, in their order: each named once, of a known
        kind, placed on components it may be (`attribute_placement`), on a grid of the substream
        exactly when its kind is classed, and a partition of a component at most once and never
        under a group basis."""
        grids = {grid["id"] for grid in substream["grids"]}
        seen: set[tuple[str, tuple[str, ...] | None]] = set()
        partitioned: set[str] = set()
        for a, attribute in enumerate(substream["attributes"]):
            where = f"{at}/attributes/{a}"
            kind_id: str = attribute["kind"]
            named = attribute["components"]
            params = {"definition": name, "substream": substream["id"], "kind": kind_id}
            key = (kind_id, None if named is None else tuple(named))
            if key in seen:
                yield Coded("attribute_redundant", params)
            seen.add(key)
            kind = self.context.attribute_kinds.get(kind_id)
            if kind is None:
                yield _coded("capability_unknown", kind=kind_id)
                continue
            yield from self.attribute_placement(where, substream, attribute, kind)
            if kind.classed != (attribute["grid"] is not None) or (
                kind.classed and attribute["grid"] not in grids
            ):
                yield Coded("attribute_grid_mismatch", params)
            if not kind.partition:
                continue
            if "groups" in substream["conserved_basis"]:
                yield _schema(f"{where}/kind")
            for component in named or ():
                if component in partitioned:
                    yield Coded("attribute_redundant", params)
                partitioned.add(component)

    def attribute_placement(
        self,
        where: str,
        substream: Mapping[str, Any],
        attribute: Mapping[str, Any],
        kind: AttributeKind,
    ) -> Iterator[Coded]:
        """An attribute names components exactly when its kind is component-scoped, each one of the
        substream's and, in a `mixed` one, none that is confined or an equilibrium solid."""
        named = attribute["components"]
        if (kind.scope == "component") != (named is not None):
            yield _schema(f"{where}/components")
        mixed = substream["kind"] == "mixed"
        equilibrium = self.context.confined | self.context.solid_candidates
        for component in named or ():
            if component not in substream["components"]:
                yield _coded("component_unknown", component=component)
            elif mixed and component in equilibrium:
                yield _coded("solid_role_conflict", component=component)

    def basis_rules(self, name: str, at: str, substream: Mapping[str, Any]) -> None:
        sid = substream["id"]
        basis = substream["conserved_basis"]
        species = basis["species"]
        if set(species) != set(substream["components"]) or any(
            set(group["content"]) - set(species) for group in basis["groups"]
        ):
            self.errors.append(_schema(f"{at}/conserved_basis/species"))
            return
        reactions = self.fast_reactions(basis["fast_reactions"])
        if reactions is None:
            self.errors.append(_schema(f"{at}/conserved_basis/fast_reactions"))
            return
        params = {"definition": name, "substream": sid}
        charges = {c: self.context.components[c].charge for c in species}
        normal = normalise_instance({"substreams": [substream]})["substreams"][0]
        try:
            built = species_basis(normal, charges, reactions)
        except ValueError:
            self.errors.append(Coded("species_basis_incompatible", params))
            return
        check = check_basis(built)
        if not check.full_row_rank:
            self.errors.append(Coded("species_basis_redundant", params))
            return
        if not (check.reactions_conserve_groups and check.invariants_fixed):
            self.errors.append(Coded("species_basis_incompatible", params))
            return
        if not check.monotone:
            self.notices.append(Coded("species_basis_not_monotone", params))
        self.notices += self.mass_notices(built, params)

    def mass_notices(self, built: SpeciesBasis, params: Mapping[str, str]) -> Iterator[Coded]:
        """Q3.R7: each species whose molar mass is not its groups'; none is checked where a
        species has no molar mass."""
        masses = [self.context.components[s].molar_mass for s in built.species]
        if any(mass is None for mass in masses):
            return
        known = [m or 0.0 for m in masses]
        for species_id in group_molar_masses(built, known).inconsistent:
            yield Coded("molar_mass_inconsistent", {**params, "species": species_id})

    # -- connections (D9, D11) -------------------------------------------------------------------

    def template(self, connection: Mapping[str, Any]) -> str | None:
        name = connection["definition"]
        if connection["kind"] != "material" or name == LEGACY_TEMPLATE:
            return str(name)
        return "mat-v1" if name in self.definitions else None

    def port(self, connection: Mapping[str, Any], end: str) -> tuple[str, PortFacts] | None:
        """The port at `end` (`from`, `to`) of `connection`, its structural refusals reported."""
        endpoint = connection[end]
        instance = self.instances.get(endpoint["instance"])
        if instance is None:
            self.errors.append(_coded("instance_missing", instance=endpoint["instance"]))
            return None
        model = self.context.models.get(instance["model"]["id"])
        if model is None:
            return None
        port = model.ports.get(endpoint["port"])
        name = _port_name(endpoint)
        if port is None:
            self.errors.append(
                _coded("port_unsupported", instance=instance["id"], port=endpoint["port"])
            )
            return None
        if port.kind != connection["kind"]:
            self.errors.append(
                _coded("connection_kind_unsupported", connection=connection["id"], port=name)
            )
            return None
        directed = connection["kind"] not in _UNDIRECTED
        if directed and port.direction != ("outlet" if end == "from" else "inlet"):
            self.errors.append(
                _coded("port_direction_conflict", connection=connection["id"], port=name)
            )
        return name, port

    def connection_rules(self) -> None:
        for instance in self.instances.values():
            if instance["model"]["id"] not in self.context.models:
                self.errors.append(
                    _coded(
                        "model_unsupported", instance=instance["id"], model=instance["model"]["id"]
                    )
                )
        for c, connection in enumerate(self.document["connections"]):
            template = self.template(connection)
            if template is None:
                self.errors.append(_schema(f"/connections/{c}/definition"))
                continue
            for end in ("from", "to"):
                if "port" in connection[end]:
                    self.port_rules(connection, end, template)
        self.one_definition_rules()

    def port_rules(self, connection: Mapping[str, Any], end: str, template: str) -> None:
        """The port at `end` of `connection` (`port`): it accepts the connection's definition
        `template` and, a signal port, has the signal's quantity kind."""
        found = self.port(connection, end)
        if found is None:
            return
        name, port = found
        cid = connection["id"]
        if template not in port.definitions:
            self.errors.append(_coded("definition_incompatible", connection=cid, port=name))
        if connection["kind"] == "signal" and port.quantity_kind not in (
            connection["quantity_kind"],
            FROM_PORT,
        ):
            self.errors.append(_coded("signal_kind_mismatch", connection=cid))

    def coordinate_rules(self) -> None:
        """D11, revision-wide (F2 review ruling 2): in an `h_mass` revision every instance is a
        standard (`std.*`) unit or another unit of the v2 framework (`ModelFacts.h_mass`: an
        installed plugin's; DECISION X01-SEL-1), whatever it connects to, and no material
        connection is `nTP-v1`, whose coordinate is `T` (D3)."""
        if self.document["materials"]["thermal_coordinate"] != "h_mass":
            return
        for instance in self.document["instances"]:
            identifier = str(instance["model"]["id"])
            facts = self.context.models.get(identifier)
            if not identifier.startswith("std.") and not (facts is not None and facts.h_mass):
                self.errors.append(
                    _coded(
                        "unit_coordinate_unsupported", instance=instance["id"], coordinate="h_mass"
                    )
                )
        for connection in self.document["connections"]:
            if connection["kind"] == "material" and connection.get("definition") == "nTP-v1":
                self.errors.append(_coded("thermal_coordinate_mismatch", definition="nTP-v1"))

    def one_definition_rules(self) -> None:
        """D11: a generic transport unit takes one definition on all its material ports; two that
        differ only in grid edges are `attribute_grid_mismatch`, any other difference
        `definition_incompatible` (subset fill and declared maps are ADR-F6's). Definitions are
        compared by normalised body, not id: D3 makes the body (its SHA) the identity, so two ids
        with equal bodies are one definition (F2 review S2)."""
        for instance in self.instances.values():
            model = self.context.models.get(instance["model"]["id"])
            if model is not None and model.one_definition:
                self.errors += self.definition_differences(instance["id"])

    def definition_differences(self, instance: str) -> Iterator[Coded]:
        """The refusal of each of the instance's material connections whose definition differs from
        its first's (`one_definition_rules`)."""
        ends = [
            (connection, end)
            for connection in self.document["connections"]
            if connection["kind"] == "material"
            for end in ("from", "to")
            if connection[end].get("instance") == instance
        ]
        if not ends:
            return
        first = ends[0][0]["definition"]
        body = _body(self.definitions.get(first))
        for connection, end in ends[1:]:
            if connection["definition"] == first:
                continue
            other = self.definitions.get(connection["definition"])
            if body is not None and _body(other) == body:
                continue
            same_but_grids = _without_edges(self.definitions.get(first)) == _without_edges(other)
            code = "attribute_grid_mismatch" if same_but_grids else "definition_incompatible"
            yield _coded(code, connection=connection["id"], port=_port_name(connection[end]))

    # -- targets, specifications, signal sinks (D9, D10) ------------------------------------

    def variables(self) -> dict[str, tuple[ConnectionLayout, Slot]]:
        """Every connection's variable ids, rendered from the layout's draft (never parsed)."""
        facts = MaterialFacts(
            self.components,
            {
                c: self.context.components[c]
                for c in self.components
                if c in self.context.components
            },
            self.context.attribute_kinds,
        )
        found: dict[str, tuple[ConnectionLayout, Slot]] = {}
        for given in self.revision.connection_inputs():
            try:
                draft = draft_connection(given, facts)
            except (KeyError, ValueError):
                # Its definition's refusal is reported by `definition_rules`; its ids are not
                # known, so an unresolved variable target is not reported on top (WO4-6).
                self.undrafted = True
                continue
            for slot in draft.slots:
                found[draft.variable_id(slot)] = (draft, slot)
        return found

    def target_kind(
        self, target: Mapping[str, Any], subject: Coded, variables: Mapping[str, Any]
    ) -> tuple[str | None, Slot | None]:
        """The quantity kind of a D10 target (`None` for v1's form, whose kinds v1 decides), and
        the slot of a variable target; `subject` is the refusal for a target that resolves to
        nothing."""
        if "variable" in target:
            if target["variable"] not in variables:
                if not self.undrafted:
                    self.errors.append(subject)
                return None, None
            slot = variables[target["variable"]][1]
            return slot.quantity_kind, slot
        if "derived" in target:
            construct = f"derived:{target['derived']}"
            self.errors.append(
                _coded("construct_unavailable", construct=construct, foundation="F4")
            )
            return None, None
        for form in ("energy", "signal"):
            if form in target:
                return self.connection_kind(form, target[form], subject), None
        self.object_rules(target, subject)
        return None, None

    def connection_kind(self, form: str, name: str, subject: Coded) -> str | None:
        """The quantity kind of the energy or signal (`form`) connection `name`; `None`, with
        `subject` reported, where the document holds none."""
        connection = self.connections.get(name)
        if connection is None or connection["kind"] != form:
            self.errors.append(subject)
            return None
        if form == "signal":
            return str(connection["quantity_kind"])
        return _ENERGY_KINDS[connection["definition"]]

    def object_rules(self, target: Mapping[str, Any], subject: Coded) -> None:
        """A target of v1's form: an instance, or a connection of the legacy definition, that
        exists, and a component of the document's."""
        object_id = target["object_id"]
        if target["object_type"] == "instance":
            known = object_id in self.instances
        else:
            connection = self.connections.get(object_id)
            known = connection is not None and connection["definition"] == LEGACY_TEMPLATE
        if not known:
            self.errors.append(subject)
        component = target.get("component")
        if component is not None and component not in self.components:
            self.errors.append(_coded("component_unknown", component=component))

    def specification_rules(self, variables: Mapping[str, Any]) -> None:
        for spec in self.document["specifications"]:
            sid = spec["id"]
            subject = _coded("specification_target_unknown", specification=sid)
            kind, slot = self.target_kind(spec["target"], subject, variables)
            if kind is None or kind == spec["kind"]:
                continue
            if (
                slot is not None
                and slot.quantity_kind == "mass_flow"
                and spec["kind"] in _MOLAR_KINDS
            ):
                # A `kg`-basis component's amount (D3, WO3-4: `n` of kind `mass_flow`), Q7.R5.
                self.errors.append(_coded("amount_basis_mismatch", component=str(slot.index[0])))
            else:
                self.errors.append(_coded("quantity_kind_mismatch", specification=sid))

    def signal_rules(self, variables: Mapping[str, Any]) -> None:
        bindings = Counter(self.specified_parameters())
        for connection in self.document["connections"]:
            if connection["kind"] != "signal":
                continue
            if "probe" in connection["from"]:
                self.probe_rules(connection, variables)
            if "parameter" in connection["to"]:
                bindings.update(self.parameter_sink(connection))
            if "specification" in connection["to"]:
                bindings.update(self.specification_sink(connection))
        for target, count in bindings.items():
            if count > 1:
                self.errors.append(_coded("parameter_binding_conflict", target=target))

    def specified_parameters(self) -> Iterator[str]:
        """The parameter of each specification on one, as `<instance>.<parameter>`."""
        for spec in self.document["specifications"]:
            target = spec["target"]
            path = target.get("path", "")
            if target.get("object_type") == "instance" and path.startswith("parameters."):
                yield f"{target['object_id']}.{path.removeprefix('parameters.')}"

    def probe_rules(self, connection: Mapping[str, Any], variables: Mapping[str, Any]) -> None:
        """A signal's probe: a target that resolves, of the signal's quantity kind."""
        cid = connection["id"]
        subject = _coded("specification_target_unknown", specification=cid)
        found, _ = self.target_kind(connection["from"]["probe"], subject, variables)
        if found is not None and found != connection["quantity_kind"]:
            self.errors.append(_coded("signal_kind_mismatch", connection=cid))

    def parameter_sink(self, connection: Mapping[str, Any]) -> tuple[str, ...]:
        """The parameter a signal's sink binds, as `<instance>.<parameter>`, its refusals reported;
        empty for an instance the document does not hold."""
        name, parameter = connection["to"]["instance"], connection["to"]["parameter"]
        instance = self.instances.get(name)
        if instance is None:
            self.errors.append(_coded("instance_missing", instance=name))
            return ()
        model = self.context.models.get(instance["model"]["id"])
        if model is not None:
            manipulable = model.manipulable.get(parameter)
            if manipulable is None:
                self.errors.append(
                    _coded("parameter_not_manipulable", instance=name, parameter=parameter)
                )
            elif manipulable not in (connection["quantity_kind"], FROM_PORT):
                self.errors.append(_coded("signal_kind_mismatch", connection=connection["id"]))
        return (f"{name}.{parameter}",)

    def specification_sink(self, connection: Mapping[str, Any]) -> tuple[str, ...]:
        """The specification a signal's sink binds, as `specification:<id>`, its refusals reported;
        empty for one the document does not hold."""
        name = connection["to"]["specification"]
        spec = self.specifications.get(name)
        if spec is None:
            self.errors.append(_coded("specification_target_unknown", specification=name))
            return ()
        if spec["kind"] != connection["quantity_kind"]:
            self.errors.append(_coded("signal_kind_mismatch", connection=connection["id"]))
        return (f"specification:{name}",)


def _grid_errors(at: str, grids: Sequence[Mapping[str, Any]]) -> Iterator[Coded]:
    """A grid's edges increase; its id is its own in the substream."""
    for g, grid in enumerate(grids):
        edges = grid["edges"]
        if any(not left < right for left, right in zip(edges, edges[1:], strict=False)):
            yield _schema(f"{at}/grids/{g}/edges")
    yield from _duplicates([grid["id"] for grid in grids])


def _body(definition: Mapping[str, Any] | None) -> dict[str, Any] | None:
    """A declared definition's normal form without its `id` (D3); `None` for none declared."""
    if definition is None:
        return None
    return normalise_instance({k: v for k, v in definition.items() if k != "id"})


def _without_edges(definition: Mapping[str, Any] | None) -> Any:
    normal = _body(definition)
    if normal is None:
        return None
    for substream in normal["substreams"]:
        for grid in substream["grids"]:
            grid["edges"] = None
    return normal


def _sorted(found: list[Coded]) -> tuple[Coded, ...]:
    unique = {(c.code, tuple(sorted(c.params.items()))): c for c in found}
    return tuple(sorted(unique.values(), key=Coded.sort_key))


def validate(
    revision: RevisionV2, context: ValidationContext
) -> tuple[tuple[Coded, ...], tuple[Coded, ...]]:
    """`(errors, notices)` of a parsed v2 revision against `context` (module docstring)."""
    checker = _Checker(revision, context)
    checker.ids()
    checker.methods()
    checker.reactions()
    checker.definition_rules()
    checker.coordinate_rules()
    checker.connection_rules()
    variables = checker.variables()
    checker.specification_rules(variables)
    checker.signal_rules(variables)
    return _sorted(checker.errors), _sorted(checker.notices)


def state_refusals(
    revision: RevisionV2,
    context: ValidationContext,
    layout: MaterialLayout,
    x: Vector,
    connection: str,
    *,
    feed: bool = False,
) -> tuple[Coded, ...]:
    """The typed refusals of `connection`'s material state in `x` (`layout` built from
    `revision`): a non-zero attribute on a dormant parent (D4, Q6.R3: a component-scoped
    attribute's parent is its component's carried amounts, a substream-scoped one's the
    substream), a negative group amount (Q3.R1 (iii)), and for a feed a charge residual above
    `ELECTRONEUTRALITY_TOLERANCE` relative (Q3.R4, Q3.A4) where a charge row ζ exists."""
    placed = layout.connection(connection)
    given = next(g for g in revision.connection_inputs() if g.connection == connection)
    instance = normalise_instance(given.instance)
    definitions = {s["id"]: s for s in instance.get("substreams", ())}
    found: list[Coded] = []
    for substream in placed.substreams:
        where = {"connection": connection, "substream": substream.substream}
        carried = _values(placed, substream.carried, x)
        for kind in _on_zero_parent(context, _values(placed, substream.attributes, x), carried):
            found.append(Coded("attribute_on_zero_parent", {**where, "kind": kind}))
        definition = definitions.get(substream.substream)
        if definition is None:
            continue
        if "groups" in definition["conserved_basis"]:
            negative = [str(slot.index[0]) for slot, value in carried if value < 0.0]
            found += [Coded("group_amount_negative", {**where, "group": g}) for g in negative]
        if feed and not _electroneutral(revision, context, definition, carried):
            found.append(Coded("feed_not_electroneutral", where))
    return _sorted(found)


def _values(placed: ConnectionLayout, slots: Iterable[int], x: Vector) -> list[tuple[Slot, float]]:
    """The slots of `placed` at the indices `slots`, each with its value in `x`."""
    return [(placed.slots[p], float(x[placed.slots[p].variable_index])) for p in slots]


def _on_zero_parent(
    context: ValidationContext,
    attributes: Sequence[tuple[Slot, float]],
    carried: Sequence[tuple[Slot, float]],
) -> Iterator[str]:
    """The kind of each non-zero attribute whose parent is dormant: its component's carried
    amounts for a component-scoped one, else the substream's."""
    for slot, value in attributes:
        if value == 0.0:
            continue
        kind = str(slot.index[0])
        scoped = context.attribute_kinds[kind].scope == "component"
        parent = [v for s, v in carried if not scoped or s.index[0] == slot.index[1]]
        if all(v == 0.0 for v in parent):
            yield kind


def _electroneutral(
    revision: RevisionV2,
    context: ValidationContext,
    definition: Mapping[str, Any],
    carried: Sequence[tuple[Slot, float]],
) -> bool:
    """Whether the charge residual of a feed's substream is within
    `ELECTRONEUTRALITY_TOLERANCE` relative (Q3.A4); true where no charge row ζ exists."""
    basis = definition["conserved_basis"]
    grouped = "groups" in basis
    charges = {
        c: context.components[c].charge
        for c in (basis["species"] if grouped else definition["components"])
    }
    reactions = []
    if grouped and basis["fast_reactions"] is not None:
        sets = {r["id"]: r for r in revision.document["reaction_sets"]}
        reactions = _stoichiometries(sets[basis["fast_reactions"]])
    built = species_basis(definition, charges, reactions)
    row = check_basis(built).charge_row
    if row is None:
        return True
    zeta = dict(zip(built.groups, (float(z) for z in row), strict=True))
    residual = math.fsum(zeta[str(s.index[0])] * v for s, v in carried)
    scale = math.fsum(abs(zeta[str(s.index[0])]) * v for s, v in carried)
    return not abs(residual) > ELECTRONEUTRALITY_TOLERANCE * scale
