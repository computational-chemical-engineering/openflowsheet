"""ADR 0065 D17's v1 adapter (E-F6-21): a legacy unit wrapped as a `UnitModelV2`.

`declare` reads the unit's registered `unit_model` descriptor (model id, version and digests) and
its v1 contribution's ids: one side, the binding's `nTP-v1` ports, no state points, and its ADR
0012 D12 dormancy forms (`orchestrator.splits.DORMANCY_RULES`) as D7 form names
`<outlet port>_dormant`. `contribute` delegates to the v1 `contribute` with today's ids (ADR 0062
D7 keeps them on `nTP-v1`): every v1 row's `EquationSpec` is carried unchanged in a `RowSpecV2`,
and its parameters keep their v1 ids and values in the v1 order.

The declaration names the v1 parameters and owned variables in D4's grammar (DECISION F6WO6-9):
`<instance>~p[<local>]` and `<instance>~x[<local>]`, `<local>` the v1 id without its
`<unit id>.` prefix, one to one with the v1 ids the contribution carries.

Admitted only for a legacy unit with no phase-selecting point (the generated
`units_v2.legacy_adaptable.NOT_ADAPTABLE`); `binding.admit` refuses the others
`legacy_unit_not_adaptable(<model>)`. No revision joins an adapted unit and a `std.*` unit yet: the
coordinates differ (`T` against `h_mass`) and the bridge is design-lane (F6WO6-S1 ruling 2.4), so
nothing compiles an adapted unit today; the adapter is built to its contract and tested row for row
against v1 (assertions 14, 15).

E-F6-1: this is the one `units_v2` module that imports `openflowsheet.models`.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, Final

from openflowsheet.material.definitions import LEGACY_TEMPLATE
from openflowsheet.material.layout import ConnectionLayout
from openflowsheet.material.vid import VariableId
from openflowsheet.models import Contribution, UnitModel, Wiring
from openflowsheet.orchestrator.splits import dormancy_forms
from openflowsheet.units_v2.legacy_adaptable import NOT_ADAPTABLE
from openflowsheet.units_v2.types import (
    ContributionV2,
    Mode,
    OwnedVariable,
    RowSpecV2,
    UnitBinding,
    UnitDeclaration,
    WiringV2,
)

__all__ = ["LegacyAdapter", "LegacyNotAdaptableError"]

#: ADR 0001 D1.2's exponent vector is not declared by a v1 row; a v1 row's kind is (K03 §4.3).
_NO_DIMENSION: Final[tuple[int, ...]] = ()


class LegacyNotAdaptableError(ValueError):
    """The wrapped model has a phase-selecting point (D17): `legacy_unit_not_adaptable`."""


class LegacyAdapter:
    """One legacy unit instance as a `UnitModelV2`. `unit` is the built v1 instance; `descriptor`
    its registered `unit_model` (a `registry.Registered`)."""

    def __init__(self, unit: UnitModel, descriptor: Any) -> None:
        if descriptor.id != unit.model_id:
            raise ValueError(f"descriptor {descriptor.id} is not the unit's {unit.model_id}")
        if unit.model_id in NOT_ADAPTABLE:
            raise LegacyNotAdaptableError(f"legacy_unit_not_adaptable({unit.model_id})")
        self.unit = unit
        self.model_id: str = descriptor.id
        self.version: str = descriptor.document["version"]
        self.descriptor_sha256: str = descriptor.descriptor_sha256
        self.self_sha256: str = descriptor.self_sha256

    def _v1(self, ports: Mapping[str, Sequence[str]], components: Sequence[str]) -> Contribution:
        wiring = Wiring({port: tuple(found) for port, found in ports.items()})
        return self.unit.contribute(wiring, components)

    def _local(self, vid: str) -> str:
        prefix = f"{self.unit.unit_id}."
        if not vid.startswith(prefix):
            raise ValueError(f"{vid}: not a v1 id of {self.unit.unit_id}")
        return vid[len(prefix) :]

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        """Pure: the v1 contribution is built, not evaluated."""
        instance = binding.instance
        if instance != self.unit.unit_id:
            raise ValueError(f"instance {instance} is not the v1 unit's id {self.unit.unit_id}")
        if len(binding.method_sets) != 1:
            raise ValueError(
                f"{instance}: a legacy unit has one side, got {len(binding.method_sets)}"
            )
        material = [
            found
            for port in self.unit.ports()
            if port.kind == "material"
            for found in binding.ports.get(port.name, ())
        ]
        components = material[0].carried if material else ()
        connections = {
            port: tuple(c.connection for c in found) for port, found in binding.ports.items()
        }
        v1 = self._v1(connections, components)
        owner = tuple(instance.split("/"))
        return UnitDeclaration(
            instance=instance,
            model=(self.model_id, self.version, self.descriptor_sha256, self.self_sha256),
            mode=binding.mode,
            ports=tuple(
                (port, connections[port], found[0].definition_sha256)
                for port, found in sorted(binding.ports.items())
            ),
            sides=tuple(sorted(binding.method_sets.items())),
            structural_parameters={},
            state_points=(),
            control_volumes=(),
            rows=tuple(equation.equation_id for equation in v1.equations),
            owned_variables=tuple(
                VariableId(owner, "x", (self._local(vid),)).render() for vid in v1.variable_ids
            ),
            parameters=tuple(
                VariableId(owner, "p", (self._local(pid),)).render() for pid in v1.parameter_ids
            ),
            forms=self._forms(connections, components),
            routing=(),
        )

    def _forms(
        self, connections: Mapping[str, tuple[str, ...]], components: Sequence[str]
    ) -> tuple[str, ...]:
        wiring = Wiring(dict(connections))
        found = dormancy_forms(
            ((self.unit.unit_id, self.model_id, wiring),), (self.unit,), components
        )
        return tuple(f"{form.outlet_port}_dormant" for form in found)

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: Mode
    ) -> ContributionV2:
        """The v1 contribution over `wiring`'s `nTP-v1` connections, ids and rows unchanged."""
        if mode != "steady":
            raise ValueError(f"{decl.instance}: a legacy unit is steady only")
        layouts = [layout for found in wiring.material.values() for layout in found]
        refused = [layout.connection for layout in layouts if layout.template != LEGACY_TEMPLATE]
        if refused:
            raise ValueError(f"{decl.instance}: connections {refused} are not {LEGACY_TEMPLATE}")
        connections = {
            port: tuple(layout.connection for layout in found)
            for port, found in wiring.material.items()
        }
        v1 = self._v1(connections, _components(layouts))
        if v1.blocks:
            # `ContributionV2` carries no block inputs (D14's opaque blocks only): a v1 unit with
            # property blocks is not delegated until a v2 home for them exists.
            raise ValueError(f"{decl.instance}: property blocks are not carried by the adapter")
        kinds = {**v1.variable_kinds}
        return ContributionV2(
            rows=tuple(
                RowSpecV2(equation, v1.row_kinds[equation.equation_id], _NO_DIMENSION)
                for equation in v1.equations
            ),
            owned_variables=tuple(
                OwnedVariable(vid, kinds[vid], "legacy") for vid in v1.variable_ids
            ),
            parameters=tuple((pid, v1.parameters[pid]) for pid in v1.parameter_ids),
        )


def _components(layouts: Sequence[ConnectionLayout]) -> tuple[str, ...]:
    """The component order of the first `nTP-v1` connection's one substream (ADR 0062 D8)."""
    if not layouts:
        return ()
    return tuple(str(slot.index[0]) for slot in layouts[0].slots if slot.substream is not None)
