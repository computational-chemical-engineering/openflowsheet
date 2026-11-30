"""A v2 revision's view of the registry's v2 units: the validation context and admission (ADR
0065 D5, D15; LINE07 slice SL-11, D-S5).

`validation_context(revision)` is F2's context (`application.validation.revision_context`) plus,
for every `unit_model` descriptor whose payload is a v2 manifest, its ports and manipulable
parameters from the manifest. `admit(revision)` is the compiler's admission of a revision that
did not lower: the typed refusals of what the slice does not build (I4), the D15 role check and
D5's per-side admission of every v2 unit, sorted and unique; empty means admitted. Both are used
only from tests until SL-18 opens the public route (D-S5).

Refused as `construct_unavailable(<construct>, <work order>)` (I4): `expression:<reaction set>`
for an `expression` kinetics body (F6-WO3; the only place a v2 revision can name an expression
today), `template:<instance>` (F6-WO8), `energy:<connection>` and `signal:<connection>` (F6-WO7),
`legacy_unit:<model>` for an instance of a model that is not a v2 unit (F6-WO6), and
`property_methods` when the revision's default method set is not one registered
`property_method` or an override is given (ADR 0062 D11's preview; F6-WO5). An instance of a model
the registry does not hold is F2's to refuse (`validation_context` has no facts for it).

Per side (D5), the method is the revision's default and the definition the template of each
connection on the side's ports (`nTP-v1`, or `mat-v1` for a revision-local definition); a side
whose connections use two templates is admitted once per template.
"""

from __future__ import annotations

import itertools
from collections.abc import Mapping, Sequence
from dataclasses import replace
from typing import TYPE_CHECKING, Any, Final

from openflowsheet.registry.tokens import Coded
from openflowsheet.units_v2.admission import admit_sides, role_refusal, side_ids
from openflowsheet.units_v2.manifest import MANIFEST_FORMAT, material_sides

if TYPE_CHECKING:
    from openflowsheet.registry import Registry
    from openflowsheet.registry.descriptor import Registered
    from openflowsheet.revision_v2 import ModelFacts, RevisionV2, ValidationContext

__all__ = ["admit", "v2_units", "validation_context"]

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


def _unavailable(construct: str, foundation: str) -> Coded:
    return Coded("construct_unavailable", {"construct": construct, "foundation": foundation})


def _unbuilt(document: Mapping[str, Any]) -> list[Coded]:
    found = []
    for reaction_set in document.get("reaction_sets", []):
        kinetics = reaction_set.get("kinetics")
        if isinstance(kinetics, Mapping) and kinetics.get("kind") == "expression":
            found.append(_unavailable(f"expression:{reaction_set['id']}", "F6-WO3"))
    for instance in document["instances"]:
        if "template" in instance:
            found.append(_unavailable(f"template:{instance['id']}", "F6-WO8"))
    for connection in document["connections"]:
        if connection["kind"] in ("energy", "signal"):
            found.append(_unavailable(f"{connection['kind']}:{connection['id']}", "F6-WO7"))
    return found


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
    method = _method(document, found_registry)
    for instance in document["instances"]:
        model = instance["model"]
        unit = units.get((model["id"], model["version"]))
        if unit is None:
            try:
                found_registry.resolve("unit_model", model["id"], model["version"])
            except KeyError:
                continue  # unknown to the registry: F2's `validation_context` refuses it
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
