"""F2's context of a v2 revision, from what this build holds (ADR 0062 D12)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, Final

from openflowsheet.application.model_signatures import MODEL_SIGNATURES
from openflowsheet.material.layout import AttributeKind, ComponentFacts
from openflowsheet.models.revision_flowsheet import RevisionError, component_basis, legacy_providers
from openflowsheet.registry import default_registry
from openflowsheet.revision_v2 import ModelFacts, PortFacts, RevisionV2, ValidationContext
from openflowsheet.revision_v2.lower import legacy_records


def revision_context(revision: RevisionV2) -> ValidationContext:
    """The `revision_v2.ValidationContext` of a parsed v2 `revision`, from what this build holds
    (ADR 0062 D12; F2 decision WO6b-4): each component whose record is a legacy component record
    (ADR 0061 D12), with the molar mass its file's basis gives it, a molar amount basis and no
    charge; the attribute kinds the registry holds; each model of the builder table with its
    ports, a material port taking its `state_definition` (`nTP-v1`); the legacy providers and
    their native conventions. No property method confines a component or forms a solid (ADR-F4,
    F5), and no model declares a manipulable parameter (D9, F6)."""
    components = _component_facts(revision.document["component_set"]["components"])
    attribute_kinds = {
        registered.document["id"]: AttributeKind(
            *(registered.document["payload"][key] for key in _ATTRIBUTE_FIELDS)
        )
        for registered in default_registry().descriptors(["attribute_kind"])
    }
    models = {
        model: ModelFacts(
            {
                port.name: PortFacts(
                    port.kind,
                    port.direction,
                    frozenset(() if port.state_definition is None else (port.state_definition,)),
                )
                for port in signature.ports
            }
        )
        for model, signature in MODEL_SIGNATURES.items()
    }
    providers = legacy_providers()
    known = (*providers.registered.values(), providers.otherwise)
    return ValidationContext(
        components,
        attribute_kinds,
        models,
        frozenset(provider.provider for provider in known),
        frozenset(provider.convention for provider in known),
    )


def _component_facts(entries: Sequence[Mapping[str, Any]]) -> dict[str, ComponentFacts]:
    """By its id, each component of `entries` whose record is a legacy component record (ADR 0061
    D12) and has a molar mass in its file's basis; the others are left out."""
    records = legacy_records()
    components: dict[str, ComponentFacts] = {}
    for entry in entries:
        found = records.get(entry["record"])
        if found is None:
            continue
        selection = {
            "component_set": {"record_source": found.file, "components": [found.component]}
        }
        try:
            masses = component_basis(selection).molecular_weights
        except RevisionError:
            continue
        if found.component in masses:
            components[entry["id"]] = ComponentFacts("mol", masses[found.component])
    return components


#: `AttributeKind`'s fields, in order, as an `attribute_kind` descriptor's payload names them.
_ATTRIBUTE_FIELDS: Final = ("scope", "partition", "classed", "quantity_kind")
