"""The co-simulated unit of a dynamic document (ADR 0083 D8; TX-design section 6), a part of the
binder `v2_dynamic`.

`check_units` judges the revision's own part, which a validation needs too, `exchanged` makes the
`Exchange` of a run from the unit's manifest and the scenario's `exchanges`. Refused:

- `construct_unavailable(cosimulation, one_unit_per_run)`: a second co-simulated instance;
- `construct_unavailable(cosimulation, exchange_not_declared)`: a unit whose manifest has no
  `exchange`;
- `exchange_step_missing(<instance>)`: no entry in `exchanges`;
- `schema_invalid`: an entry of another instance, and a step that does not fit the horizon or the
  breakpoints of the inputs.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from openflowsheet.application.v2_scenario import DynamicRefusedError, refused
from openflowsheet.dynamic.exchange import Deferred, Exchange, Flow, fitted
from openflowsheet.dynamic.ledger import ConnectionTerm
from openflowsheet.units_v2.binding import v2_units
from openflowsheet.units_v2.cosimulation import COSIMULATION, given_flow
from openflowsheet.units_v2.energy import EnergyPort, port_reads

if TYPE_CHECKING:
    from openflowsheet.application.v2_scenario import Effective, Refusal
    from openflowsheet.dynamic.spec import DynamicSpec
    from openflowsheet.registry import Registry
    from openflowsheet.units_v2.energy import EnergyConnection
    from openflowsheet.units_v2.types import ContributionV2

__all__ = ["Cosimulated", "check_units", "exchanged"]


@dataclass(frozen=True, slots=True)
class Cosimulated:
    """The co-simulated instance, and its manifest's `exchange`."""

    instance: str
    receives: tuple[str, ...]
    gives: tuple[str, ...]


def check_units(run: Effective, registry: Registry) -> Cosimulated | None:
    """The co-simulated unit of the revision. Raises `DynamicRefusedError`."""
    units = v2_units(registry)
    found: list[Cosimulated] = []
    refusals: list[Refusal] = []
    for at, instance in enumerate(run.revision.document["instances"]):
        model = instance["model"]
        entry = units.get((model["id"], model["version"]))
        if entry is None or entry.payload["execution"]["class"] != COSIMULATION:
            continue
        ports = entry.payload.get("exchange")
        if ports is not None and not found:
            own = Cosimulated(instance["id"], tuple(ports["receives"]), tuple(ports["gives"]))
            found.append(own)
            continue
        why = "exchange_not_declared" if ports is None else "one_unit_per_run"
        params = {"construct": COSIMULATION, "foundation": why}
        pointer = f"/instances/{at}/model"
        refusals.append(refused("construct_unavailable", params, "revision", pointer))
    if refusals:
        raise DynamicRefusedError(refusals)
    return found[0] if found else None


def exchanged(
    unit: Cosimulated | None,
    spec: DynamicSpec,
    scenario: Mapping[str, Any],
    topology: Any,
    contributed: Mapping[str, ContributionV2],
) -> tuple[DynamicSpec, Exchange | None]:
    """`spec` as the run with the exchanges of `unit` has it, and those. Raises
    `DynamicRefusedError`."""
    steps: Mapping[str, Any] = scenario.get("exchanges", {})
    own = None if unit is None else unit.instance
    refusals = [_invalid(f"/exchanges/{name}") for name in steps if name != own]
    if unit is not None and unit.instance not in steps:
        params = {"instance": unit.instance}
        refusals.append(refused("exchange_step_missing", params, "scenario", "/exchanges"))
    if refusals:
        raise DynamicRefusedError(refusals)
    if unit is None:
        return spec, None
    given = _exchange(unit, float(steps[unit.instance]["step"]), topology, contributed)
    try:
        return fitted(spec, given)
    except ValueError as error:
        pointer = f"/exchanges/{unit.instance}/step"
        raise DynamicRefusedError([_invalid(pointer)]) from error


def _invalid(pointer: str) -> Refusal:
    return refused("schema_invalid", {"pointer": pointer}, "scenario", pointer)


def _exchange(
    unit: Cosimulated, step: float, topology: Any, contributed: Mapping[str, ContributionV2]
) -> Exchange:
    found = next(u for u in topology.units if u.binding.instance == unit.instance)
    states = {state.id for state in contributed[unit.instance].discrete_states}
    flows = {port: _flow(unit.instance, port, topology.energies) for port in unit.gives}
    missing = {flow.parameter for flow in flows.values()} - states
    if missing:
        raise ValueError(f"{unit.instance}: the unit does not contribute {sorted(missing)}")
    received = {port: found.wiring.variables[port][0] for port in unit.receives}
    return Exchange(unit.instance, step, Deferred(found.model.child), received, flows)


def _flow(instance: str, port: str, energies: tuple[EnergyConnection, ...]) -> Flow:
    """What the child gives at `port`, and the variable that the flowsheet receives it by: the
    connection's, or the port's own where nothing is connected."""
    own = EnergyPort(instance, port, 1.0).variable
    variable, sign = port_reads(energies, instance).get(own, (own, 1.0))
    term = ConnectionTerm(1 if sign > 0.0 else -1, (variable,), (1.0,))
    return Flow(given_flow(instance, port).id, term)
