"""The `std.*` seed (ADR 0065 D16), `h_mass` rows of `docs/derivations/F6-std-seed.md`: so far
`std.feed`, `std.sink` and `std.turbine` (LINE07 slice SL-15); the other units join in F6-WO5.

This layer was introduced by package F6 (ADR 0065 D16).

Every module of this package imports only `openflowsheet.units_v2`, `openflowsheet.material` and
the standard library (D16, E-F6-1). A unit states its manifest (`MANIFEST`, D2) and its own
`unit_model` descriptor (`DESCRIPTOR`, from `descriptor()`); its declaration's `model` is (id,
version, the descriptor's `descriptor_sha256`, ADR 0060 D3's `self_sha256` of its implementation
set), the registered entry's. The descriptors are registered in the built-in table `std.json`
(`scripts/registry_builtin.py`; F6 decisions S18a-1 to S18a-3).

Shared here: the port view of a `mat-v1` `h_mass` connection (`Stream`: the carried amounts'
ids, ĥ, P and the molar masses, so ṁ = Σ M_c n_c in component order, no fma, sheet §1) and the
manifest's common members.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any, Final

from openflowsheet.material.layout import ConnectionLayout
from openflowsheet.material.vid import VariableId
from openflowsheet.units_v2.manifest import (
    MANIFEST_FORMAT,
    descriptor_digest,
    implementation_digest,
)
from openflowsheet.units_v2.types import StatePointRequest, UnitBinding, UnitDeclaration

__all__ = [
    "VERSION",
    "Stream",
    "common_manifest",
    "declaration",
    "descriptor",
    "descriptor_sha256",
    "dimension",
    "enthalpy_flow",
    "material_port",
    "owned_id",
    "point_requests",
    "row_entry",
    "self_sha256",
    "stream",
]

VERSION: Final = "1.0.0"
#: ADR 0001 D1.2's exponent vectors (L, M, T, Θ, N, I, J) of the kinds the seed's rows carry;
#: `entropy_flow` (W/K) is a manifest kind only (ruling F6-S1 §6 item 6).
_DIMENSIONS: Final[Mapping[str, tuple[int, ...]]] = {
    "molar_flow": (0, 0, -1, 0, 1, 0, 0),
    "pressure": (-1, 1, -2, 0, 0, 0, 0),
    "specific_enthalpy": (2, 0, -2, 0, 0, 0, 0),
    "heat_rate": (2, 1, -3, 0, 0, 0, 0),
    "power": (2, 1, -3, 0, 0, 0, 0),
    "temperature": (0, 0, 0, 1, 0, 0, 0),
    "entropy_flow": (2, 1, -3, -1, 0, 0, 0),
}


def dimension(kind: str) -> tuple[int, ...]:
    return _DIMENSIONS[kind]


def owned_id(instance: str, field: str, name: str) -> str:
    """D4: a unit-owned id `<instance>~<field>[<name>]`."""
    return VariableId(tuple(instance.split("/")), field, (name,)).render()


@dataclass(frozen=True)
class Stream:
    """One `h_mass` connection as a row reads it."""

    amounts: tuple[str, ...]
    h: str
    pressure: str
    molar_masses: tuple[float, ...]

    def mass_flow(self, x: Mapping[str, Any]) -> Any:
        """ṁ = Σ M_c n_c in component order (sheet §1)."""
        total = self.molar_masses[0] * x[self.amounts[0]]
        for mass, amount in zip(self.molar_masses[1:], self.amounts[1:], strict=True):
            total = total + mass * x[amount]
        return total


def stream(connection: ConnectionLayout) -> Stream:
    """The single-substream view of `connection` (the slice's points take one substream)."""
    (substream,) = connection.substreams
    fields = {slot.field: connection.variable_id(slot) for slot in connection.slots}
    amounts = tuple(connection.variable_id(connection.slots[i]) for i in substream.carried)
    return Stream(amounts, fields["h"], fields["P"], substream.molar_masses)


def self_sha256(module_file: str, document: Mapping[str, Any]) -> str:
    """The declaration's `self_sha256`: ADR 0060 D3's digest of the implementation set of the
    unit's descriptor `document`, below the import root that holds `module_file` (one of its
    modules), as the registry computes it for the registered entry (F6 decision S18a-2)."""
    modules = document["implementation"]["modules"]
    depth = len(PurePosixPath(modules[0]).parts)
    return implementation_digest(Path(module_file).resolve().parents[depth - 1], modules)


def material_port(name: str, direction: str) -> dict[str, Any]:
    return {
        "name": name,
        "kind": "material",
        "direction": direction,
        "multiplicity": 1,
        "subset_fill": False,
        "accepts": ["mat-v1"],
    }


def heat_port(to: str = "outlet") -> dict[str, str]:
    """ADR 0065 D11's `heat_ports` entry of a unit whose `duty` heats its one side, from the inlet
    to `to`: the outlet, or the drum point of a unit with routed outlets."""
    return {"port": "duty", "side": "main", "from": "inlet", "to": to}


#: D11's `heat_curve` of a unit whose `duty` heats one stream of constant composition.
HEAT_CURVE: Final = {"port": "duty", "side": "main", "points": 21}


def common_manifest(**members: Any) -> dict[str, Any]:
    """A D2 manifest: the seed's common members, then `members`."""
    manifest: dict[str, Any] = {
        "manifest_format": MANIFEST_FORMAT,
        "modes": ["steady"],
        "variant_of": None,
        "parameters": [],
        "internal_variables": [],
        "state_points": [],
        "control_volumes": [],
        "rows": [],
        "zero_flow_forms": [],
        "zero_holdup_forms": [],
        "reactivation": {},
        "t_seed": "first_flowing_inlet",
        "phase_routing": [],
        "heat_ports": [],
        "heat_curve": None,
        "derivatives": [{"output": "residuals", "with_respect_to": ["x"], "method": "analytic"}],
        "execution": {
            "class": "native",
            "derivative_method": "analytic",
            "thread_safety": "thread_safe",
            "cost_class": "cheap",
        },
        "stateful": False,
        "validity": {"domain": {"phases": ["VAPOR", "LIQUID"]}, "limitations": []},
    }
    manifest.update(members)
    return manifest


def descriptor(
    model_id: str,
    title: str,
    manifest: Mapping[str, Any],
    modules: Sequence[str],
    *,
    factory: str,
    requires: Sequence[Sequence[str]] = (("conn:mat-v1",),),
) -> dict[str, Any]:
    """The unit's `unit_model` descriptor (ADR 0060 D2): status `implemented` until F6's
    close-out; its payload is the kind's v2 form, so the registry gives it stability `preview`
    while ADR 0065 is Proposed (ADR 0060 D1; F6 decision S18a-1). Its factory (D7) is
    `BUILDERS[model_id]` of the module `factory`, the descriptor's own, so the module's digest
    covers the builder (LINE07 SL-18-R §5.1; DECISION F8-SL18c-1). `requires` is the descriptor's
    capability clauses: the material connection, plus (the component separator) the `flash:` token
    of a state point the unit needs (W3 rulings §21.3)."""
    return {
        "descriptor_format": "openflowsheet-extension-v1",
        "kind": "unit_model",
        "id": model_id,
        "version": VERSION,
        "title": title,
        "status": "implemented",
        "requires": [list(clause) for clause in requires],
        "provides": [],
        "limitations": [],
        "platforms": ["any"],
        "pip_extra": None,
        "data_rights": None,
        "implementation": {
            "modules": list(modules),
            "factory": {"module": factory, "attribute": "BUILDERS", "key": model_id},
        },
        "payload": dict(manifest),
    }


def descriptor_sha256(document: Mapping[str, Any]) -> str:
    return descriptor_digest(document)


def declaration(
    unit: Any,
    binding: UnitBinding,
    manifest: Mapping[str, Any],
    rows: Sequence[str],
) -> UnitDeclaration:
    """D3's declaration of `binding` from the manifest: its points (spec, candidates `method`,
    side `main`), `rows`, the internal variables and then each unconnected energy port's
    variable (D4: `W[work]` for a port named `work`, else `Q[<port>]`; F6 decision S2-3) and
    the parameters as D4 ids, the forms."""
    ports = tuple(
        (port, tuple(c.connection for c in found), found[0].definition_sha256)
        for port, found in sorted(binding.ports.items())
    )
    instance = binding.instance
    return UnitDeclaration(
        instance=instance,
        model=(unit.model_id, unit.version, unit.descriptor_sha256, unit.self_sha256),
        mode=binding.mode,
        ports=ports,
        sides=tuple(sorted(binding.method_sets.items())),
        structural_parameters={},
        state_points=tuple(
            (p["id"], (tuple(p["spec"][0]), tuple(p["spec"][1])), "method", p["side"])
            for p in manifest["state_points"]
        ),
        control_volumes=(),
        rows=tuple(rows),
        owned_variables=tuple(
            owned_id(instance, v["field"], v["name"]) for v in manifest["internal_variables"]
        )
        + tuple(
            owned_id(instance, "W" if port["name"] == "work" else "Q", port["name"])
            for port in manifest["ports"]
            if port["kind"] == "energy" and port["name"] not in binding.ports
        ),
        parameters=tuple(owned_id(instance, "p", p["name"]) for p in manifest["parameters"]),
        forms=tuple(f["id"] for f in manifest["zero_flow_forms"]),
        routing=(),
    )


def point_requests(manifest: Mapping[str, Any]) -> tuple[StatePointRequest, ...]:
    """The manifest's state points as requests (D2: amounts a port, `inputs` explicit or
    omitted; ADR 0082 D1: `basis`)."""
    found = []
    for p in manifest["state_points"]:
        inputs = p.get("inputs")
        found.append(
            StatePointRequest(
                p["id"],
                p["side"],
                ("port", p["amounts"]["port"]),
                (tuple(p["spec"][0]), tuple(p["spec"][1])),
                tuple(p["outputs"]),
                inputs=None
                if inputs is None
                else tuple(  # type: ignore[arg-type]
                    ("port", s["port"]) if "port" in s else ("variable", s["variable"])
                    for s in inputs
                ),
                basis=p.get("basis"),
            )
        )
    return tuple(found)


def enthalpy_flow(point: Any, slots: Sequence[str]) -> Any:
    """Ḣ^pt = Σ_p n_p h_p over the point's candidate slots in canonical order, each read
    `amount_weighted` (sheet §1; `+0.0` at an inactive slot)."""
    total = point.amount_weighted("h", slots[0])
    for slot in slots[1:]:
        total = total + point.amount_weighted("h", slot)
    return total


def row_entry(row: str, kind: str, statement: str, index: str | None = None) -> dict[str, Any]:
    entry: dict[str, Any] = {
        "id": row,
        "accumulation": {"kind": "algebraic"},
        "quantity_kind": kind,
        "dimension": list(dimension(kind)),
        "statement": statement,
    }
    if index is not None:
        entry["index"] = index
    return entry
