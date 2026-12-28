"""`tx.jacket`: a co-simulated heating jacket for the drum `std.flash.dynamic`. A test unit, not
shipped, and not collected.

**The model.** A well mixed jacket of heat capacity C with an electric heater of power w gives heat
to the drum through a wall:

    C dT_j/dt = w - UA (T_j - T),   Q = UA (T_j - T),   T = T_ref + h / c.

h is the specific enthalpy of the contents, a liquid of constant heat capacity c, that the flowsheet
gives at the port `wall`: a drum has no temperature among its variables. Between two exchanges T is
held, so T_j has a closed form, and the mean of Q over the interval is
(w h - C (T_j(h) - T_j(0))) / h.

**Why it is co-simulated.** To test co-simulation. This jacket has one state and could give it as a
column of x (`units_v2.differential.rate`), and a unit that can do so should: model exchange is the
preferred form, because the certificate then checks the unit's rows with the others'. This version
connects a child that is written in Python; it cannot connect an FMU or another program.

**What it exports.** All that its next step reads and does not get: its temperature, and the sum of
the heat it lost, as plain doubles. With one of them left out or rounded, a resumed run would differ
from one that was not interrupted, and nothing in the program could tell. The format is the unit's
own and a run compares its hash only; `pickle` is no such format, since reading it can run code from
whoever wrote the file.

**What a user of such a unit sees.** The jacket has the wall's temperature of the last exchange for
a whole step H. An event of the state that falls on an exchange, such as a level that reaches its
limit then, fires just after it, so the jacket has the values from after the event one H later. A
breakpoint of an input at an exchange comes before it.
"""

from __future__ import annotations

import functools
import math
import struct
from collections.abc import Callable, Iterator, Mapping, Sequence
from pathlib import Path
from typing import Any, Final

import documents  # type: ignore[import-not-found]
import pytest
from synthetic_method import FLUID, _descriptor  # type: ignore[import-not-found]

import openflowsheet.registry as registry_module
from openflowsheet.dynamic.exchange import Given
from openflowsheet.registry import ExtensionPackage, Registry, discovery
from openflowsheet.std import (
    common_manifest,
    declaration,
    descriptor,
    descriptor_sha256,
    owned_id,
    self_sha256,
)
from openflowsheet.units_v2.cosimulation import given_flow
from openflowsheet.units_v2.differential import closure, manifest_row
from openflowsheet.units_v2.types import (
    ContributionV2,
    OwnedVariable,
    UnitBinding,
    UnitDeclaration,
    WiringV2,
)

MODEL_ID: Final = "tx.jacket"
POLICY: Final = {"fidelity": "nominal", "validity": "declared"}
#: UA as the heat rate at a difference of 1 K, tau = C/UA in s, w in W and T_j at t0 in K; the
#: feed's mean molar mass is 0.065 kg/mol.
NUMBERS: Final = {
    "ua": 2000.0,
    "tau": 50.0,
    "power": 5e4,
    "start": 360.0,
    "t_ref": FLUID.T_r,
    "heat_capacity": FLUID.c_p / 0.065,
}
_KINDS: Final = {
    "ua": "heat_rate",
    "tau": "time",
    "power": "power",
    "start": "temperature",
    "t_ref": "temperature",
    "heat_capacity": "specific_heat_capacity",
}


class JacketChild:
    """The jacket in closed form. `made` are the children of this process, the newest last. `calls`:
    (t, h) of every advance; `lost`: the heat that left its own content; `closed`: how often."""

    made: list[JacketChild] = []  # noqa: RUF012

    def __init__(self, numbers: Mapping[str, float]) -> None:
        self.numbers, self.temperature, self.lost = dict(numbers), numbers["start"], 0.0
        self.calls: list[tuple[float, float]] = []
        self.closed, self.begun = 0, 0
        JacketChild.made.append(self)

    def start(self, t0: float, received: Mapping[str, float]) -> None:
        self.begun += 1

    def mean(self, before: float, lost: float, h: float, wall: float) -> float:
        return lost / h

    def advance(self, t: float, h: float, received: Mapping[str, float]) -> Given:
        self.calls.append((t, h))
        ua, tau, power = (self.numbers[name] for name in ("ua", "tau", "power"))
        wall = self.numbers["t_ref"] + received["wall"] / self.numbers["heat_capacity"]
        before = self.temperature
        rest = wall + power / ua
        self.temperature = rest + (before - rest) * math.exp(-h / tau)
        lost = power * h - ua * tau * (self.temperature - before)
        self.lost += lost
        return Given({"heat": self.mean(before, lost, h, wall)}, {"T_j": self.temperature})

    def export_state(self) -> bytes | None:
        return struct.pack(">dd", self.temperature, self.lost)

    def restore(self, state: bytes) -> None:
        self.temperature, self.lost = struct.unpack(">dd", state)

    def close(self) -> None:
        self.closed += 1


def _port(name: str, kind: str, direction: str, **members: Any) -> dict[str, Any]:
    port = {"name": name, "kind": kind, "direction": direction}
    return {**port, "multiplicity": 1, "subset_fill": False, **members}


def _parameter(name: str, kind: str) -> dict[str, Any]:
    found = {"name": name, "quantity_kind": kind, "structural": False, "manipulable": False}
    return {**found, "domain": {"min": 0, "integer": False}}


MANIFEST: Final = common_manifest(
    modes=["dynamic"],
    ports=[
        _port("wall", "signal", "inlet", quantity_kind="specific_enthalpy"),
        _port("heat", "energy", "outlet"),
    ],
    exchange={"receives": ["wall"], "gives": ["heat"]},
    parameters=[_parameter(name, kind) for name, kind in _KINDS.items()],
    rows=[manifest_row("heat_given", "heat_rate", "Q - mean of the interval = 0")],
    execution={
        "class": "cosimulation",
        "derivative_method": "unavailable",
        "thread_safety": "not_thread_safe",
        "cost_class": "cheap",
    },
    stateful=True,
    initialization={"strategy": "none", "notes": "The child starts itself."},
    causal_evaluation=False,
    semantic_roles=["utility"],
    validity={"domain": {}, "limitations": []},
    coverage={"parameters": {}, "specifications": []},
)
DESCRIPTOR: Final = descriptor(
    MODEL_ID, "Heating jacket", MANIFEST, ["jacket_unit.py"], factory=__name__, requires=()
)


class Jacket:
    model_id = MODEL_ID
    version = "1.0.0"
    reactivation: Final = MANIFEST["reactivation"]
    t_seed: Final = MANIFEST["t_seed"]
    descriptor_sha256 = descriptor_sha256(DESCRIPTOR)
    self_sha256 = self_sha256(__file__, DESCRIPTOR)
    #: What makes the child; a test puts another in its place.
    make: Callable[[Mapping[str, float]], Any] = JacketChild

    def __init__(self, parameters: Mapping[str, Any]) -> None:
        self.parameters = dict(parameters)

    def child(self) -> Any:
        return type(self).make(self.parameters)

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        return declaration(self, binding, MANIFEST, ("heat_given",))

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        heat, given = owned_id(decl.instance, "Q", "heat"), given_flow(decl.instance, "heat")
        values = [self.parameters[p["name"]] for p in MANIFEST["parameters"]]
        return ContributionV2(
            rows=(closure("heat_given", lambda x, o, p, a: x[heat] - p[given.id], "heat_rate"),),
            owned_variables=(OwnedVariable(heat, "heat_rate", "energy"),),
            parameters=(*zip(decl.parameters, values, strict=True), (given.id, given.initial)),
            discrete_states=(given,),
        )


BUILDERS: Final[Mapping[str, Callable[[Mapping[str, Any]], Jacket]]] = {MODEL_ID: Jacket}


# -- the registry and the documents ----------------------------------------------------------------


@functools.cache
def registry(offered: tuple[str, ...] = ()) -> Registry:
    """The built-in tables, the fluid of `synthetic_method` and the jacket."""
    tables = discovery.builtin_tables()
    for entry in (entry for table in tables.values() for entry in table):
        if entry["id"] in offered:
            entry["status"] = "implemented"
    package = ExtensionPackage(
        distribution="tx-jacket",
        distribution_version="1.0.0",
        entry_point="tx",
        import_root=Path(__file__).parent,
        document={
            "package_format": "openflowsheet-extension-package-v1",
            "namespace": "tx",
            "descriptors": [_descriptor(documents.METHOD_ID, "METHOD"), DESCRIPTOR],
        },
    )
    built = Registry.build(builtin_tables=tables, packages=[package])
    assert built.quarantined == (), built.quarantined
    return built


@pytest.fixture
def offered(monkeypatch: pytest.MonkeyPatch) -> Iterator[Registry]:
    found = registry(("transient", "dae-bdf"))
    monkeypatch.setattr(registry_module, "_process_registry", found)
    monkeypatch.setattr(JacketChild, "made", [])
    yield found


def _instance(name: str) -> dict[str, Any]:
    parameters = {k: documents._quantity(_KINDS[k], v, k) for k, v in NUMBERS.items()}
    model = {"id": MODEL_ID, "version": "1.0.0", "artifact_ref": None}
    found = {"id": name, "model": model, "parameters": parameters, "policy": POLICY}
    return {**found, "semantic_role": "utility"}


def revision(records: Mapping[str, str], names: Sequence[str] = ("jacket",)) -> dict[str, Any]:
    """TX-4's flowsheet with the jacket's heat in place of the drum's specified duty. A second
    jacket of `names` heats nothing."""
    found: dict[str, Any] = documents.revision("TX-4", records)
    found["revision_id"] = "jacketed"
    found["instances"] += [_instance(name) for name in names]
    for k, name in enumerate(names):
        probe = {"probe": {"variable": "drum~x[h]"}}
        wall = {"id": f"HT{k}", "kind": "signal", "definition": "signal-v1", "from": probe}
        wall |= {"to": {"instance": name, "port": "wall"}, "quantity_kind": "specific_enthalpy"}
        found["connections"].append(wall)
    heat = {"id": "J", "kind": "energy", "definition": "heat-v1"}
    ends = {
        "from": {"instance": names[0], "port": "heat"},
        "to": {"instance": "drum", "port": "duty"},
    }
    found["connections"].append(heat | ends)
    found["specifications"] = [s for s in found["specifications"] if s["id"] != "q_drum"]
    return found


def scenario(step: float, t_end: float = 200.0, **members: Any) -> dict[str, Any]:
    own = {"t_end": t_end, "inputs": [], "exchanges": {"jacket": {"step": step}}}
    return {**own, **members}
