"""`ModelManifest` v2 (ADR 0065 D2): its schema check and D2's validation rules.

A v2 manifest is the payload of a `unit_model` v2 descriptor (ADR 0060 D2), so the descriptor's
`descriptor_sha256` covers it. `manifest_problem` returns the JSON pointer, relative to the
manifest, of its first problem, in this order: the schema (`schemas/model-manifest-v2.schema.json`,
closed objects), a node with no canonical JSON form (ADR 0002 D3), then D2's rules a schema cannot
state, in the ADR's order:

- every row's index set is resolvable (F6 decision WO1-1's reading): `carried` and `port` need a
  material port, `reaction` an internal variable indexed by `reaction`;
- the sides partition (D2's `sides` row): every material port is in exactly one side, a side lists
  material ports only, and a port's own `side`, where given, is that side;
- every `holdup_balance` row's `holdup.kind` is a registered holdup kind (ADR 0066 D3);
- every state point's `side` is declared;
- every state point's `amounts: {holdup}` (Amendment 13) names a control volume of its side;
- every state point's `inputs` (Amendment 6): a point with `amounts: {rows}` or `{holdup}` declares
  them; a
  `{port}` source names a material port of the point's side and its spec quantity is `T`, `P` or
  `h`; a `{variable}` source names an internal variable with `field: x` and no `index` whose
  `quantity_kind` is the spec entry's (`v` and `beta` take none);
- every `reactivation` key is an outlet material port;
- every `phase_routing` port is an outlet of its point's side (and the point is declared);
- every `heat_ports` entry (D11) names an energy port, each at most once, and a declared side; its
  `from` is `inlet` (the side has an inlet port) or a point of the side, its `to` `outlet` or a
  point of the side; `heat_curve` names a `heat_ports` entry's port and side;
- at most one `variant_of` level: the model a variant names is not itself a variant;
- every `holdup_balance` row names a declared control volume;
- every differential row has a column to give the rate of (ADR 0066 D2): a `holdup_balance` row an
  internal variable of its holdup kind's field (`N` for `amount`, `A` for `attribute`, `U` for
  `internal_energy`, else `K`), a `state_rate` row the `r` variable its `state.symbol` names, of
  the state's quantity kind;
- control-volume ids and state-point ids are disjoint;
- `reactions` is declared iff an internal variable or a row has `index: reaction` (Amendment 9-1);
- a `domain.values_from` parameter is structural, not manipulable, dimensionless, without
  `values`, `min` or `max` (Amendment 9-2), and the manifest's `reactions` has multiplicity 1;
- an `index: carried` parameter is not structural, not manipulable, on a unit with a material
  port (Amendment 9-3);
- a parameter's `default_from` names a parameter of the manifest of the same quantity kind that
  has no `default_from` itself, both quantities without an index, on a unit without a steady mode
  (the binder of a dynamic document fills it; `docs/design/F7-rulings-R3.md` section 7);
- `separated_contents` (section 2 there) names a point over a control volume with one
  `phase_routing` entry, whose ports are its `outlets`, and parameters, `x` variables and rows of
  the kinds the law reads.

The D16 `coverage` block (Amendment 8 (2)) is the schema's alone: its optional `min_components`
(an integer >= 1; absent, `registry.capability.MIN_COMPONENTS_DEFAULT`, 1) is what admission step
0b reads, and a coverage parameter given as `{from: bases}` is resolved by the coverage matrix's
generator from the method's bases entry; neither is a rule here.

Validation is typed and happens at registration: a refused manifest is refused
`extension_invalid(<entry point>, <pointer>)` (ADR 0060 D7's code, the pointer into the package
document; `manifest_refusal`), and a built-in that fails is a build failure. D2's `out_min <=
out_max` for `std.pid` (D10) needs the instance's values and is not checked here (F6 decisions
WO1). Nothing here reads a property, a unit's code or the registry: the facts a rule needs from
outside the manifest come in a `ManifestContext`.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import Any, Final

from openflowsheet.canonical import first_noncanonical
from openflowsheet.registry.tokens import Coded
from openflowsheet.schema_check import DocumentSchemaError, validate_document

__all__ = [
    "MANIFEST_FORMAT",
    "MANIFEST_SCHEMA",
    "SEEDED_HOLDUP_KINDS",
    "SEMANTIC_ROLES",
    "SEMANTIC_ROLE_DESCRIPTIONS",
    "SEPARATION_LAWS",
    "ManifestContext",
    "descriptor_digest",
    "implementation_digest",
    "manifest_problem",
    "manifest_refusal",
    "material_sides",
]

MANIFEST_FORMAT: Final = "openflowsheet-unit-manifest-v2"
MANIFEST_SCHEMA: Final = "model-manifest-v2.schema.json"
#: The side a manifest without `sides` has, over all its material ports (D2).
DEFAULT_SIDE: Final = "main"
#: The quantity kind a `{variable}` point input must have, per spec entry (D2, Amendment 6).
_INPUT_KINDS: Final[Mapping[tuple[str, str], str]] = MappingProxyType(
    {
        **{("T", kind): "temperature" for kind in ("molar", "specific", "extensive")},
        **{("P", kind): "pressure" for kind in ("molar", "specific", "extensive")},
        ("h", "specific"): "specific_enthalpy",
        ("h", "molar"): "molar_enthalpy",
        ("h", "extensive"): "enthalpy_flow",
        ("s", "specific"): "specific_entropy",
        ("s", "molar"): "molar_entropy",
        ("s", "extensive"): "entropy_flow",
    }
)
#: The spec quantities a `{port}` input reads: a connection's single-valued slots.
_PORT_QUANTITIES: Final = frozenset({"T", "P", "h"})
#: ADR 0066 D3's seeded holdup kinds: the built-in descriptors of the F1 kind `holdup_kind`
#: (`registry/builtin/units.json`), which the default context reads without building a registry.
SEEDED_HOLDUP_KINDS: Final = frozenset(
    {"amount", "attribute", "internal_energy", "wall_energy", "angular_momentum"}
)
#: ADR 0066 D2: the internal-variable field of a holdup kind's columns; `K` for any other kind.
_HOLDUP_FIELDS: Final[Mapping[str, str]] = MappingProxyType(
    {"amount": "N", "attribute": "A", "internal_energy": "U"}
)
#: D15's built-in `semantic_role` vocabulary: ADR 0054's fourteen values (the v1 enum of
#: `process-revision.schema.json`, unchanged) in their order, then ADR 0062 D11's four.
SEMANTIC_ROLES: Final = (
    "feed",
    "product_sink",
    "mixer",
    "heater",
    "flash",
    "splitter",
    "reactor",
    "separator",
    "valve",
    "pump",
    "heat_exchanger",
    "compressor",
    "turbine",
    "other",
    "utility",
    "controller",
    "shaft",
    "relief_device",
)
#: D15's built-in descriptors' payloads `{description}`, in `SEMANTIC_ROLES`' order: one neutral
#: sentence each, from ADR 0054's enum meaning and ADR 0062 D11. Descriptive only: no solver or
#: verifier code reads a role (ADR 0054 D2). `scripts/registry_builtin.py` writes them to
#: `registry/builtin/units.json`.
SEMANTIC_ROLE_DESCRIPTIONS: Final[Mapping[str, str]] = MappingProxyType(
    {
        "feed": "A unit that brings a material stream into the flowsheet from outside it.",
        "product_sink": "A unit that takes a material stream out of the flowsheet as a product.",
        "mixer": "A unit that combines two or more inlet streams into one outlet stream.",
        "heater": "A unit that adds heat to, or removes heat from, a single stream.",
        "flash": (
            "A unit that brings a stream to phase equilibrium and separates the phases that "
            "coexist."
        ),
        "splitter": "A unit that divides one stream into outlet streams of the same composition.",
        "reactor": "A unit in which chemical reactions convert the material passing through it.",
        "separator": (
            "A unit, such as a column, that separates its feed into outlet streams of different "
            "composition."
        ),
        "valve": "A unit that lowers the pressure of a stream without exchanging work or heat.",
        "pump": "A unit that raises the pressure of a liquid stream with shaft work.",
        "heat_exchanger": "A unit that transfers heat between two streams without mixing them.",
        "compressor": "A unit that raises the pressure of a gas stream with shaft work.",
        "turbine": "A unit that lowers the pressure of a stream while delivering shaft work.",
        "other": "A unit whose function none of the other roles describes.",
        "utility": "A unit that supplies or absorbs heat or work as a service to other units.",
        "controller": (
            "A unit that sets a manipulated input from a measured signal to hold a set point."
        ),
        "shaft": "A unit that carries shaft work between the units it connects.",
        "relief_device": (
            "A unit that discharges material when the pressure it protects exceeds a set limit."
        ),
    }
)


@dataclass(frozen=True)
class ManifestContext:
    """What D2's rules read from outside the manifest: the registered holdup kinds and, by unit
    model id, the v2 manifests a `variant_of` may name (a model absent here is not judged: its
    resolution is the registry's)."""

    holdup_kinds: frozenset[str] = SEEDED_HOLDUP_KINDS
    manifests: Mapping[str, Mapping[str, Any]] = field(default_factory=lambda: MappingProxyType({}))


def material_sides(manifest: Mapping[str, Any]) -> dict[str, str]:
    """Each material port's side by D2: the declared side listing it, else `main` when the
    manifest declares no `sides`. A port no side lists is absent."""
    material = [port["name"] for port in manifest["ports"] if port["kind"] == "material"]
    if "sides" not in manifest:
        return dict.fromkeys(material, DEFAULT_SIDE)
    found: dict[str, str] = {}
    for side in manifest["sides"]:
        for name in side["ports"]:
            found.setdefault(name, side["id"])
    return found


def _side_ids(manifest: Mapping[str, Any]) -> list[str]:
    if "sides" not in manifest:
        return [DEFAULT_SIDE]
    return [side["id"] for side in manifest["sides"]]


def _sides_partition(manifest: Mapping[str, Any]) -> str | None:
    ports = {port["name"]: (index, port) for index, port in enumerate(manifest["ports"])}
    seen: set[str] = set()
    for i, side in enumerate(manifest.get("sides", ())):
        for j, name in enumerate(side["ports"]):
            if name not in ports or ports[name][1]["kind"] != "material" or name in seen:
                return f"/sides/{i}/ports/{j}"
            seen.add(name)
    sides = material_sides(manifest)
    for name, (index, port) in ports.items():
        if port["kind"] != "material":
            continue
        if name not in sides:
            return f"/ports/{index}"
        if "side" in port and port["side"] != sides[name]:
            return f"/ports/{index}/side"
    return None


def _row_indices_resolvable(manifest: Mapping[str, Any]) -> str | None:
    provided = set()
    if any(port["kind"] == "material" for port in manifest["ports"]):
        provided |= {"carried", "port"}
    if any(var.get("index") == "reaction" for var in manifest["internal_variables"]):
        provided.add("reaction")
    for index, row in enumerate(manifest["rows"]):
        if "index" in row and row["index"] not in provided:
            return f"/rows/{index}/index"
    return None


def _holdup_rows(manifest: Mapping[str, Any]) -> Iterator[tuple[int, Mapping[str, Any]]]:
    for index, row in enumerate(manifest["rows"]):
        if row["accumulation"]["kind"] == "holdup_balance":
            yield index, row["accumulation"]["holdup"]


def _holdup_kinds_registered(manifest: Mapping[str, Any], context: ManifestContext) -> str | None:
    for index, holdup in _holdup_rows(manifest):
        if holdup["kind"] not in context.holdup_kinds:
            return f"/rows/{index}/accumulation/holdup/kind"
    return None


def _point_sides_declared(manifest: Mapping[str, Any]) -> str | None:
    sides = set(_side_ids(manifest))
    for index, point in enumerate(manifest["state_points"]):
        if point["side"] not in sides:
            return f"/state_points/{index}/side"
    return None


def _point_volumes(manifest: Mapping[str, Any]) -> str | None:
    volumes = {volume["id"]: volume["side"] for volume in manifest["control_volumes"]}
    for index, point in enumerate(manifest["state_points"]):
        named = point["amounts"].get("holdup")
        if named is not None and volumes.get(named) != point["side"]:
            return f"/state_points/{index}/amounts/holdup"
    return None


def _point_inputs(manifest: Mapping[str, Any]) -> str | None:
    sides = material_sides(manifest)
    owned = {
        var["name"]: var["quantity_kind"]
        for var in manifest["internal_variables"]
        if var["field"] == "x" and "index" not in var
    }
    for index, point in enumerate(manifest["state_points"]):
        where = f"/state_points/{index}"
        if "inputs" not in point:
            if "port" not in point["amounts"]:
                return where
            continue
        for j, (source, (quantity, kind)) in enumerate(
            zip(point["inputs"], point["spec"], strict=True)
        ):
            if "port" in source:
                if sides.get(source["port"]) != point["side"]:
                    return f"{where}/inputs/{j}/port"
                if quantity not in _PORT_QUANTITIES:
                    return f"{where}/inputs/{j}"
            elif owned.get(source["variable"]) != _INPUT_KINDS.get((quantity, kind), ""):
                return f"{where}/inputs/{j}/variable"
    return None


def _outlets(manifest: Mapping[str, Any]) -> dict[str, str]:
    """Outlet material ports and their sides."""
    sides = material_sides(manifest)
    return {
        port["name"]: sides[port["name"]]
        for port in manifest["ports"]
        if port["kind"] == "material" and port["direction"] == "outlet" and port["name"] in sides
    }


def _reactivation_outlets(manifest: Mapping[str, Any]) -> str | None:
    outlets = _outlets(manifest)
    for name in manifest["reactivation"]:
        if name not in outlets:
            return f"/reactivation/{name}"  # a name: nothing to escape
    return None


def _routing_outlets(manifest: Mapping[str, Any]) -> str | None:
    outlets = _outlets(manifest)
    points = {point["id"]: point["side"] for point in manifest["state_points"]}
    for index, routing in enumerate(manifest["phase_routing"]):
        where = f"/phase_routing/{index}"
        side = points.get(routing["point"])
        if side is None:
            return where + "/point"
        named = [("vapor", routing["vapor"]), ("solids", routing["solids"])]
        named[1:1] = [(f"light_to_heavy/{j}", p) for j, p in enumerate(routing["light_to_heavy"])]
        for member, port in named:
            if port is not None and outlets.get(port) != side:
                return f"{where}/{member}"
    return None


def _heat_ports(manifest: Mapping[str, Any]) -> str | None:
    sides = material_sides(manifest)
    energy = {port["name"] for port in manifest["ports"] if port["kind"] == "energy"}
    ends = {
        (port["direction"], sides[port["name"]])
        for port in manifest["ports"]
        if port["name"] in sides
    } | {(point["id"], point["side"]) for point in manifest["state_points"]}
    for index, entry in enumerate(manifest["heat_ports"]):
        where, side = f"/heat_ports/{index}", entry["side"]
        if entry["port"] not in energy:
            return where + "/port"
        energy.remove(entry["port"])
        if side not in _side_ids(manifest):
            return where + "/side"
        for member, wrong in (("from", "outlet"), ("to", "inlet")):
            if entry[member] == wrong or (entry[member], side) not in ends:
                return f"{where}/{member}"
    return None


def _heat_curve(manifest: Mapping[str, Any]) -> str | None:
    curve = manifest["heat_curve"]
    if curve is None:
        return None
    sides = {entry["port"]: entry["side"] for entry in manifest["heat_ports"]}
    if curve["port"] not in sides:
        return "/heat_curve/port"
    return None if curve["side"] == sides[curve["port"]] else "/heat_curve/side"


def _one_variant_level(manifest: Mapping[str, Any], context: ManifestContext) -> str | None:
    named = manifest["variant_of"]
    if named is not None and context.manifests.get(named, {}).get("variant_of") is not None:
        return "/variant_of"
    return None


def _volumes_declared(manifest: Mapping[str, Any]) -> str | None:
    volumes = {volume["id"] for volume in manifest["control_volumes"]}
    for index, holdup in _holdup_rows(manifest):
        if holdup["cv"] not in volumes:
            return f"/rows/{index}/accumulation/holdup/cv"
    return None


def _differential_columns(manifest: Mapping[str, Any]) -> str | None:
    fields = {variable["field"] for variable in manifest["internal_variables"]}
    states = {
        variable["name"]: variable["quantity_kind"]
        for variable in manifest["internal_variables"]
        if variable["field"] == "r"
    }
    # A steady unit's holdup_balance row stays algebraic and owns no holdup (ADR 0066 A-3).
    owned = "dynamic" in manifest["modes"]
    for index, row in enumerate(manifest["rows"]):
        accumulation = row["accumulation"]
        where = f"/rows/{index}/accumulation"
        if accumulation["kind"] == "holdup_balance":
            if owned and _HOLDUP_FIELDS.get(accumulation["holdup"]["kind"], "K") not in fields:
                return f"{where}/holdup/kind"
        elif accumulation["kind"] == "state_rate":
            state = accumulation["state"]
            if states.get(state["symbol"]) != state["quantity_kind"]:
                return f"{where}/state/symbol"
    return None


def _volume_point_ids_disjoint(manifest: Mapping[str, Any]) -> str | None:
    points = {point["id"] for point in manifest["state_points"]}
    for index, volume in enumerate(manifest["control_volumes"]):
        if volume["id"] in points:
            return f"/control_volumes/{index}/id"
    return None


def _reactions_declared(manifest: Mapping[str, Any]) -> str | None:
    indexed = [
        f"/{member}/{index}/index"
        for member in ("internal_variables", "rows")
        for index, entry in enumerate(manifest[member])
        if entry.get("index") == "reaction"
    ]
    if "reactions" in manifest:
        return None if indexed else "/reactions"
    return indexed[0] if indexed else None


def _values_from_form(manifest: Mapping[str, Any]) -> str | None:
    for index, parameter in enumerate(manifest["parameters"]):
        domain = parameter["domain"]
        if "values_from" in domain and (
            parameter["structural"] is not True
            or parameter["manipulable"] is not False
            or parameter["quantity_kind"] != "dimensionless"
            or any(member in domain for member in ("values", "min", "max"))
        ):
            return f"/parameters/{index}"
    return None


def _values_from_multiplicity(manifest: Mapping[str, Any]) -> str | None:
    single = manifest.get("reactions", {}).get("multiplicity") == 1
    for index, parameter in enumerate(manifest["parameters"]):
        if "values_from" in parameter["domain"] and not single:
            return f"/parameters/{index}/domain/values_from"
    return None


def _carried_form(manifest: Mapping[str, Any]) -> str | None:
    material = any(port["kind"] == "material" for port in manifest["ports"])
    for index, parameter in enumerate(manifest["parameters"]):
        if parameter.get("index") == "carried" and (
            parameter["structural"] or parameter["manipulable"] or not material
        ):
            return f"/parameters/{index}/index"
    return None


def _quantity(parameter: Mapping[str, Any] | None) -> str | None:
    """The kind of a parameter that is one quantity, else `None`."""
    if parameter is None or parameter["structural"] or "index" in parameter:
        return None
    return str(parameter["quantity_kind"])


def _defaults_from(manifest: Mapping[str, Any]) -> str | None:
    steady = "steady" in manifest["modes"]
    own = {p["name"]: _quantity(p) for p in manifest["parameters"] if "default_from" not in p}
    for index, parameter in enumerate(manifest["parameters"]):
        if "default_from" not in parameter:
            continue
        kind = _quantity(parameter)
        if steady or kind is None or own.get(parameter["default_from"]) != kind:
            return f"/parameters/{index}/default_from"
    return None


#: The laws of a separated volume's outlet (`application.v2_separation`).
SEPARATION_LAWS: Final = frozenset({"valve", "valve_void", "pump"})
#: The kinds of what `separated_contents` names, by member: (what it is, its quantity kind).
_SEPARATED_KINDS: Final = {
    "volume": ("parameter", "volume"),
    "dp_nominal": ("parameter", "pressure"),
    "pressure": ("column", "pressure"),
}
_LEVEL_KINDS: Final = {"column": ("column", "dimensionless"), "row": ("row", "dimensionless")}
_OUTLET_KINDS: Final = {
    "law": ("law", "dimensionless"),
    "capacity": ("parameter", "molar_flow"),
    "opening": ("parameter", "dimensionless"),
    "flow": ("column", "molar_flow"),
    "flow_row": ("row", "molar_flow"),
    "enthalpy_row": ("row", "specific_enthalpy"),
}


def _named_kinds(manifest: Mapping[str, Any]) -> dict[tuple[str, str], str | None]:
    """The kind of everything that `separated_contents` may name, by (what it is, name)."""
    parameters = manifest["parameters"]
    columns = [v for v in manifest["internal_variables"] if v["field"] == "x" and "index" not in v]
    laws = [p for p in parameters if SEPARATION_LAWS.issuperset(p["domain"].get("values", ("",)))]
    return {
        **{("parameter", p["name"]): _quantity(p) for p in parameters},
        **{("law", p["name"]): p["quantity_kind"] for p in laws},
        **{("column", f"x[{v['name']}]"): v["quantity_kind"] for v in columns},
        **{("row", r["id"]): r["quantity_kind"] for r in manifest["rows"] if "index" not in r},
    }


def _misnamed(
    named: Mapping[str, Any],
    expected: Mapping[str, tuple[str, str]],
    kinds: Mapping[tuple[str, str], str | None],
) -> str | None:
    """The first member of `named` whose name does not exist or is of another kind."""
    for member, (what, kind) in expected.items():
        if kinds.get((what, named[member])) != kind:
            return member
    return None


def _separated_ports(manifest: Mapping[str, Any], point: str) -> set[str] | None:
    """The routed ports of a `point` over a control volume, `None` for any other point."""
    held = {p["id"] for p in manifest["state_points"] if "holdup" in p["amounts"]}
    routed = [r for r in manifest["phase_routing"] if r["point"] == point]
    if point not in held or len(routed) != 1:
        return None
    ports = (routed[0]["vapor"], *routed[0]["light_to_heavy"], routed[0]["solids"])
    return {port for port in ports if port is not None}


def _separation(manifest: Mapping[str, Any]) -> str | None:
    entry = manifest.get("separated_contents")
    if entry is None:
        return None
    where, ports = "/separated_contents", _separated_ports(manifest, entry["point"])
    if ports is None:
        return f"{where}/point"
    if ports != entry["outlets"].keys():
        return f"{where}/outlets"
    parts = {where: (entry, _SEPARATED_KINDS), f"{where}/level": (entry["level"], _LEVEL_KINDS)}
    parts |= {f"{where}/outlets/{q}": (o, _OUTLET_KINDS) for q, o in entry["outlets"].items()}
    kinds = _named_kinds(manifest)
    wrong = ((at, _misnamed(named, expected, kinds)) for at, (named, expected) in parts.items())
    return next((f"{at}/{member}" for at, member in wrong if member is not None), None)


def manifest_problem(
    manifest: Mapping[str, Any], context: ManifestContext | None = None
) -> str | None:
    """The pointer, relative to the manifest, of its first problem (the module's order), or
    `None` when it is valid under `context` (default: the seeded holdup kinds, no models)."""
    try:
        validate_document(MANIFEST_SCHEMA, manifest)
    except DocumentSchemaError as error:
        return error.pointer
    found = first_noncanonical(manifest)
    if found is not None:
        return found
    context = context or ManifestContext()
    for found in (
        _row_indices_resolvable(manifest),
        _sides_partition(manifest),
        _holdup_kinds_registered(manifest, context),
        _point_sides_declared(manifest),
        _point_volumes(manifest),
        _point_inputs(manifest),
        _reactivation_outlets(manifest),
        _routing_outlets(manifest),
        _heat_ports(manifest),
        _heat_curve(manifest),
        _one_variant_level(manifest, context),
        _volumes_declared(manifest),
        _differential_columns(manifest),
        _volume_point_ids_disjoint(manifest),
        _reactions_declared(manifest),
        _values_from_form(manifest),
        _values_from_multiplicity(manifest),
        _carried_form(manifest),
        _defaults_from(manifest),
        _separation(manifest),
    ):
        if found is not None:
            return found
    return None


def manifest_refusal(
    manifest: Mapping[str, Any],
    *,
    entry_point: str,
    where: str,
    context: ManifestContext | None = None,
) -> Coded | None:
    """The registration refusal of a v2 manifest at `where` (the pointer of its descriptor in the
    package document): `extension_invalid(<entry point>, <where>/payload<pointer>)`, or `None`."""
    found = manifest_problem(manifest, context)
    if found is None:
        return None
    return Coded(
        "extension_invalid", {"entry_point": entry_point, "pointer": f"{where}/payload{found}"}
    )


def descriptor_digest(document: Mapping[str, Any]) -> str:
    """ADR 0060 D2's `descriptor_sha256` of a `unit_model` descriptor document (for a unit that
    states its own descriptor, `std.*`, whose import rule keeps `registry` out of its modules)."""
    from openflowsheet.registry.descriptor import descriptor_sha256

    return descriptor_sha256(document)


def implementation_digest(root: Path, modules: Sequence[str]) -> str:
    """ADR 0060 D3's `self_sha256` of the implementation set `modules` below the import root
    `root` (for `std.*`, as `descriptor_digest`): the value the registry computes for the
    registered descriptor, so a declaration's `model` equals the registered entry's (ADR 0065 D3;
    F6 decision S18a-2)."""
    from openflowsheet.registry.selfhash import self_sha256

    return self_sha256(root, modules)
