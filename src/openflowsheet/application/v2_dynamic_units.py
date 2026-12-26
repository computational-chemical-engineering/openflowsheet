"""What the binder adds to a unit bound in dynamic mode (ADR 0066 A-3, D4; FINDING F7-WO2b-3).

`DynamicUnit` gives each control volume of the unit's contribution the `zero_holdup_form` that its
registered manifest declares. `layout_refusal` holds the volumes against the inlets' layouts: a
unit that does not hold what its inlet carries is refused `differential_map_invalid(holdup_layout)`,
a defect of the unit that `units_v2.holdups` cannot see, as it reads no layout.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from dataclasses import replace
from typing import TYPE_CHECKING, Any

from openflowsheet.material.vid import VariableId
from openflowsheet.registry.tokens import Coded
from openflowsheet.units_v2.manifest import material_sides
from openflowsheet.units_v2.types import (
    ContributionV2,
    HoldupDecl,
    Mode,
    UnitDeclaration,
    WiringV2,
)

if TYPE_CHECKING:
    from openflowsheet.material.layout import ConnectionLayout, SubstreamLayout

__all__ = ["DynamicUnit", "inlets_by_side", "layout_refusal", "with_manifest_forms"]


def with_manifest_forms(
    contribution: ContributionV2, manifest: Mapping[str, Any]
) -> ContributionV2:
    """`contribution` with the `zero_holdup_form` of each of the manifest's `control_volumes` in the
    volume of its id."""
    forms = {volume["id"]: volume["zero_holdup_form"] for volume in manifest["control_volumes"]}
    if not any(forms.values()):
        return contribution
    return replace(
        contribution,
        holdups=tuple(replace(v, zero_holdup_form=forms.get(v.cv)) for v in contribution.holdups),
    )


class DynamicUnit:
    """`unit` bound in dynamic mode by its registered `manifest`: its contribution's volumes carry
    the manifest's zero-holdup forms. Everything else is the unit's own, but for
    `separated_contents`."""

    def __init__(self, unit: Any, manifest: Mapping[str, Any]) -> None:
        self._unit, self._manifest = unit, manifest

    def __getattr__(self, name: str) -> Any:
        return getattr(self._unit, name)

    @property
    def separated_contents(self) -> Mapping[str, Any] | None:
        """The manifest's member, which `application.v2_separation` reads."""
        found: Mapping[str, Any] | None = self._manifest.get("separated_contents")
        return found

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: Mode
    ) -> ContributionV2:
        found = self._unit.contribute(decl, wiring, material, mode)
        return with_manifest_forms(found, self._manifest)


def inlets_by_side(
    manifest: Mapping[str, Any], ports: Mapping[str, Sequence[ConnectionLayout]]
) -> dict[str, list[ConnectionLayout]]:
    """The connections on the unit's material inlet ports, by the side of the port."""
    sides = material_sides(manifest)
    found: dict[str, list[ConnectionLayout]] = {}
    for port in manifest["ports"]:
        if port["kind"] == "material" and port["direction"] == "inlet":
            found.setdefault(sides[port["name"]], []).extend(ports.get(port["name"], ()))
    return found


def layout_refusal(
    instance: str, contribution: ContributionV2, inlets: Mapping[str, Sequence[ConnectionLayout]]
) -> Coded | None:
    """`differential_map_invalid(holdup_layout)` when a control volume does not hold exactly what
    its substream of each inlet on its side carries: one `~N` per carried amount in the carried
    order, one `~A` per attribute amount (Q1.R7: a parent and its classes, or a species and its
    groups, are never both held). `inlets` are the inlet connections by side."""
    held = {p.column for p in contribution.differential_pairs if p.holdup_kind == "attribute"}
    expected: set[str] = set()
    params = {"reason": "holdup_layout", "instance": instance}
    misfit = Coded("differential_map_invalid", params)
    for volume in contribution.holdups:
        for layout, sub in _held_substreams(volume, inlets):
            amounts = _columns(instance, volume.cv, layout, sub.carried, "N")
            if amounts != volume.amounts:
                return misfit
            expected.update(_columns(instance, volume.cv, layout, sub.attributes, "A"))
    return None if held == expected else misfit


def _held_substreams(
    volume: HoldupDecl, inlets: Mapping[str, Sequence[ConnectionLayout]]
) -> Iterator[tuple[ConnectionLayout, SubstreamLayout]]:
    """The volume's substream in each inlet connection on its side."""
    for layout in inlets.get(volume.side, ()):
        for sub in layout.substreams:
            if sub.substream == volume.substream:
                yield layout, sub


def _columns(
    instance: str, cv: str, layout: ConnectionLayout, slots: Sequence[int], field: str
) -> tuple[str, ...]:
    """The column of `field` that holds each of the `slots` of `layout`."""
    owner = tuple(instance.split("/"))
    found = []
    for slot in (layout.slots[i] for i in slots):
        index = tuple(str(part) for part in slot.index)
        found.append(VariableId(owner, field, index, slot.substream, point=cv).render())
    return tuple(found)
