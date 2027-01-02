"""Detailed external models (ADR 0084; design note X27 section 4.1): the description
`external-unit.json` and the `unit_model` descriptor a registration gives it.

Reading a description starts no process (I5). The descriptor's `implementation.modules` are the
description and every file it lists, so the registry's `self_sha256` (ADR 0060 D3) moves with one
byte of any of them, except that a CRLF line end is read as LF. `ExternalDescription` holds the same
digests, which the session and the record compare by the same rule (WO4, WO6).

The descriptor has no factory: one core class, `units_v2.external_unit.ExternalUnit`, is the unit of
every description, and the route takes it by the execution class `external_process`. The manifest
declares that class's points, variables, rows and forms (design note section 5), by the names below
(`inlet_point`, ...). `registered_description` reads the description of a registered model again.
"""

from __future__ import annotations

import re
from collections.abc import Collection, Iterator, Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path, PurePosixPath, PureWindowsPath
from types import MappingProxyType
from typing import Any, Final

from openflowsheet.canonical import CanonicalizationError, first_noncanonical, load_document
from openflowsheet.registry.descriptor import Registered
from openflowsheet.registry.selfhash import SelfHashUnavailableError, file_sha, self_sha256
from openflowsheet.registry.tokens import Coded
from openflowsheet.schema_check import schema_errors
from openflowsheet.units import KINDS
from openflowsheet.units.formula import formula_counts

#: The `format` of a description.
FORMAT: Final = "external-unit-v1"
SCHEMA_NAME: Final = "external-unit.schema.json"

#: Manifest derivative method by the description's (`none`: the flowsheet takes differences).
_METHODS: Final = MappingProxyType(
    {"exact": "analytic", "approximate": "finite_difference", "none": "finite_difference"}
)

#: The choice parameter that names one of `constant_sets` in an instance.
CONSTANTS: Final = "constants"

#: The name of the unit's energy port where the description gives none (design note section 5.1).
DUTY: Final = "duty"
#: The internal variable of the mode `duty`: the common shift of the outlet temperatures.
SHIFT: Final = "shift"
#: The quantity kinds that a solve policy scales a variable and a row of; a parameter of another
#: kind is a `dimensionless` variable with the number in SI units (DECISION X27-WO5-2).
SCALED_KINDS: Final = frozenset(
    {"molar_flow", "pressure", "temperature", "heat_rate", "dimensionless"}
)

#: The end of a file's name: a dot and a suffix that starts with a letter.
_SUFFIX: Final = re.compile(r"\.[A-Za-z][A-Za-z0-9]*\Z")


class ExternalDescriptionError(ValueError):
    """A description or a package that is refused, with its typed reason."""

    def __init__(self, code: str, **params: str) -> None:
        self.coded = Coded(code, params)
        super().__init__(f"{code}({', '.join(params.values())})")


@dataclass(frozen=True)
class ExternalDescription:
    """A checked description. `sha256` and `files` are the LF-normalised digests (ADR 0060 D3)
    of `external-unit.json` and of each file in `files`, by its path in the package; `modules`
    are the same files' paths below the import root."""

    document: Mapping[str, Any]
    sha256: str
    files: Mapping[str, str]
    modules: tuple[str, ...]


# ---------------------------------------------------------------------------------------------
# Reading


def _parse(path: Path) -> Mapping[str, Any]:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        raise ExternalDescriptionError("external_file_missing", path=path.name) from None
    try:
        # a JSON object only: `load_document` would read anything else as YAML
        if not text.lstrip().startswith("{"):
            raise ValueError("not a JSON object")
        document = load_document(text, source=path.name)
    except (ValueError, CanonicalizationError):
        raise ExternalDescriptionError("external_description_invalid", pointer="") from None
    assert isinstance(document, Mapping)
    return document


def _check_document(document: Mapping[str, Any]) -> None:
    errors = schema_errors(SCHEMA_NAME, document)
    pointer = errors[0].partition(":")[0] if errors else first_noncanonical(document)
    if pointer is not None:
        raise ExternalDescriptionError("external_description_invalid", pointer=pointer)


def _member(root: Path, package: Path, path: str) -> str:
    """The module path below `root` of the file `path` of the package `package`."""
    normal = "\\" not in path and not {"", ".", ".."} & set(path.split("/"))
    if not normal or not (package / PurePosixPath(path)).resolve().is_relative_to(package):
        raise ExternalDescriptionError("external_path_outside_package", path=path)
    return (package / PurePosixPath(path)).relative_to(root).as_posix()


def _digest(root: Path, module: str, path: str) -> str:
    try:
        return file_sha(root, module)
    except SelfHashUnavailableError:
        raise ExternalDescriptionError("external_file_missing", path=path) from None


def _is_absolute(text: str) -> bool:
    """Whether `text` is an absolute path on any system: a description that one system admits is
    admitted on every other."""
    return PurePosixPath(text).is_absolute() or PureWindowsPath(text).is_absolute()


def _looks_like_a_path(text: str, program: bool) -> bool:
    """Whether an argument of `command` is meant as a file of the package: it starts with `./` or
    `../`, or ends with a suffix. A `program` without `/` is looked up by the system."""
    if program:
        return "/" in text
    found = text.startswith(("./", "../")) or _SUFFIX.search(text) is not None
    return found and "://" not in text


def _place(package: Path, text: str, module: bool) -> Path:
    """The file that `text` names in `command`, there or not: the file of a `module`, or the
    `__main__.py` of a directory, where there is one; else `text` below `package`."""
    place = package / (text.replace(".", "/") if module else text)
    places = (place, place / "__main__.py", *([place.with_suffix(".py")] if module else ()))
    return next((p for p in places if p.is_file()), place)


def _commanded(package: Path, command: Sequence[str]) -> Iterator[tuple[str, Path]]:
    """(path as given, file) of each argument of `command` that is a file, or is meant as one of
    the package. An option's value after `=` counts, and the module after `-m`. What the program
    imports or opens by itself cannot be seen."""
    for index, argument in enumerate(command):
        before = command[index - 1] if index else ""
        text = argument.partition("=")[2] if argument.startswith("-") else argument
        if not text or argument == "{python}" or before == "-c":
            continue
        module = before == "-m"
        place = _place(package, text, module)
        outside = module or _is_absolute(text)
        if place.is_file() or (not outside and _looks_like_a_path(text, index == 0)):
            yield text, place


def _check_command(package: Path, command: Sequence[str], files: Collection[str]) -> None:
    """Each file of the package that `command` names is hashed: it is in `files`, or is the
    description. A program elsewhere, by an absolute path, is the environment's."""
    hashed = {(package / name).resolve() for name in files}
    for given, place in _commanded(package, command):
        path = place.resolve()
        if not path.is_relative_to(package):
            if _is_absolute(given):
                continue
            raise ExternalDescriptionError("external_path_outside_package", path=given)
        if not path.is_file():
            raise ExternalDescriptionError("external_file_missing", path=given)
        if path not in hashed:
            name = path.relative_to(package).as_posix()
            raise ExternalDescriptionError("external_command_file_unlisted", path=name)


def read_description(description: str | Path, root: str | Path) -> ExternalDescription:
    """Read and check the description at `description` (below the import root `root`; its
    directory is the package) and hash it and each file it lists. Raises
    `ExternalDescriptionError`; starts no process."""
    base = Path(root).resolve()
    given = Path(description)
    path = (given if given.is_absolute() else base / given).resolve()
    if not path.is_relative_to(base):
        raise ExternalDescriptionError("external_path_outside_package", path=given.as_posix())
    document = _parse(path)
    _check_document(document)
    _check_names(document)
    _check_rules(document)
    package = path.parent
    members = {name: _member(base, package, name) for name in document["files"]}
    files = {name: _digest(base, module, name) for name, module in members.items()}
    _check_command(package, document["command"], (path.name, *members))
    own = path.relative_to(base).as_posix()
    return ExternalDescription(
        document=document,
        sha256=_digest(base, own, path.name),
        files=MappingProxyType(files),
        modules=tuple(sorted({own, *members.values()}, key=lambda text: text.encode("utf-8"))),
    )


# ---------------------------------------------------------------------------------------------
# Rules a JSON Schema cannot state


def _material(document: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    return [port for port in document["ports"] if port["kind"] == "material"]


def _names(document: Mapping[str, Any], member: str, key: str) -> list[str]:
    return [entry[key] for entry in document.get(member, ())]


def _unique(document: Mapping[str, Any]) -> None:
    for member, key in (
        ("components", "name"),
        ("ports", "name"),
        ("parameters", "name"),
        ("constant_sets", "id"),
    ):
        seen: set[str] = set()
        for index, name in enumerate(_names(document, member, key)):
            if name in seen:
                raise ExternalDescriptionError(
                    "external_name_repeated", pointer=f"/{member}/{index}/{key}", name=name
                )
            seen.add(name)
    _one_duty(document)
    names = _names(document, "parameters", "name")
    if "constant_sets" in document and CONSTANTS in names:
        pointer = f"/parameters/{names.index(CONSTANTS)}/name"
        raise ExternalDescriptionError("external_name_repeated", pointer=pointer, name=CONSTANTS)


def _one_duty(document: Mapping[str, Any]) -> None:
    """At most one energy port; without one, no material port has the name that it gets."""
    energy = [i for i, port in enumerate(document["ports"]) if port["kind"] == "energy"]
    if len(energy) > 1:
        pointer = f"/ports/{energy[1]}"
        raise ExternalDescriptionError("external_description_invalid", pointer=pointer)
    names = _names(document, "ports", "name")
    if not energy and DUTY in names:
        pointer = f"/ports/{names.index(DUTY)}/name"
        raise ExternalDescriptionError("external_name_repeated", pointer=pointer, name=DUTY)


def input_names(document: Mapping[str, Any]) -> list[str]:
    """The names of the inputs u (design note section 4.2), in the order of u: per inlet its
    flows, T and a given P; per outlet a given P; `Q` with `duty_input`; the movable
    parameters."""
    components = _names(document, "components", "name")
    material = _material(document)
    found: list[str] = []
    for port in (p for p in material if p["direction"] == "inlet"):
        found += [f"{port['name']}.n.{c}" for c in components] + [f"{port['name']}.T"]
        if port["pressure"] == "given":
            found.append(f"{port['name']}.P")
    found += [
        f"{p['name']}.P"
        for p in material
        if p["direction"] == "outlet" and p["pressure"] == "given"
    ]
    if document.get("duty_input", False):
        found.append("Q")
    return found + [p["name"] for p in document["parameters"] if p["movable"]]


def _quantities(document: Mapping[str, Any]) -> set[str]:
    """What a range's `quantity` may name: a parameter, a material port's `T`, `P`, `n_total`
    or `x.<c>`, or a ratio of two component flows of one port."""
    components = _names(document, "components", "name")
    found = set(_names(document, "parameters", "name"))
    for port in _names({"ports": _material(document)}, "ports", "name"):
        found |= {f"{port}.{name}" for name in ("T", "P", "n_total")}
        found |= {f"{port}.x.{c}" for c in components}
        found |= {f"{port}.n.{a}/{port}.n.{b}" for a in components for b in components}
    return found


def _references(document: Mapping[str, Any]) -> Iterator[tuple[str, str, Collection[str]]]:
    """(pointer, name, the names it may be) of every name that refers to another entry."""
    ports = [p["name"] for p in _material(document)]
    components = _names(document, "components", "name")
    inputs = input_names(document)
    nominal = document["nominal"]
    for port in nominal["n_total"]:
        yield f"/nominal/n_total/{port}", port, ports
    for name in nominal.get("typical", {}):
        yield f"/nominal/typical/{name}", name, inputs
    listed = document["derivatives"].get("inputs", "all")
    for index, name in enumerate(listed if listed != "all" else ()):
        yield f"/derivatives/inputs/{index}", name, inputs
    conserves = document["conserves"]
    reactions = conserves["reactions"] if isinstance(conserves, Mapping) else ()
    for index, reaction in enumerate(reactions):
        for name in reaction:
            yield f"/conserves/reactions/{index}", name, components
    for index, entry in enumerate(document.get("constant_sets", ())):
        yield f"/constant_sets/{index}/file", entry["file"], document["files"]
    quantities = _quantities(document)
    for side in ("data", "call"):
        for index, entry in enumerate(document["ranges"][side]):
            yield f"/ranges/{side}/{index}/quantity", entry["quantity"], quantities
    for index, parameter in enumerate(document["parameters"]):
        yield f"/parameters/{index}/quantity_kind", parameter["quantity_kind"], KINDS


def _check_names(document: Mapping[str, Any]) -> None:
    _unique(document)
    for pointer, name, known in _references(document):
        if name not in known:
            raise ExternalDescriptionError("external_name_unknown", pointer=pointer, name=name)


def _check_pressures(document: Mapping[str, Any]) -> None:
    """R6, for every set of connected ports: as many returned pressures as outlets. An absent
    optional port must therefore leave the count as it was: an optional outlet returns its
    pressure and an optional inlet takes one."""
    material = _material(document)
    returned = sum(p["pressure"] == "returned" for p in material)
    outlets = sum(p["direction"] == "outlet" for p in material)
    unbalanced = any(
        (p["pressure"] == "returned") != (p["direction"] == "outlet")
        for p in material
        if p["presence"] == "optional"
    )
    if returned != outlets or unbalanced:
        raise ExternalDescriptionError("external_pressure_count", unit=document["id"])


def _check_formulas(document: Mapping[str, Any]) -> None:
    conserves = document["conserves"]
    for component in document["components"]:
        if conserves == "mass" and component["formula"] is not None:
            raise ExternalDescriptionError(
                "external_mass_conservation", component=component["name"]
            )
        if conserves == "elements" and component["formula"] is None:
            name = component["name"]
            raise ExternalDescriptionError("external_formula_missing", component=name)


def _element_counts(document: Mapping[str, Any]) -> dict[str, Mapping[str, int]]:
    """The atoms of each component that has a formula, read as a component record's is."""
    found: dict[str, Mapping[str, int]] = {}
    for component in document["components"]:
        name, formula = component["name"], component["formula"]
        if formula is None:
            continue
        counts = formula_counts(formula)
        if counts is None or 0 in counts.values():
            raise ExternalDescriptionError(
                "external_formula_invalid", component=name, formula=formula
            )
        found[name] = counts
    return found


def _imbalanced(
    reaction: Mapping[str, float], counts: Mapping[str, Mapping[str, int]]
) -> str | None:
    """The first element that `reaction` does not conserve, in exact arithmetic as
    `records.reactions` has it for a revision's reactions; `None` for one that conserves each, or
    with a component without a formula, which is not judged."""
    if not reaction.keys() <= counts.keys():
        return None
    held = [(Fraction(nu), counts[name]) for name, nu in reaction.items()]
    elements = sorted({element for _, atoms in held for element in atoms})
    return next((e for e in elements if sum(nu * atoms.get(e, 0) for nu, atoms in held)), None)


def _check_reactions(document: Mapping[str, Any]) -> None:
    counts = _element_counts(document)
    conserves = document["conserves"]
    for index, reaction in enumerate(
        conserves["reactions"] if isinstance(conserves, Mapping) else ()
    ):
        element = _imbalanced(reaction, counts)
        if element is not None:
            pointer = f"/conserves/reactions/{index}"
            raise ExternalDescriptionError(
                "reaction_element_imbalance", reaction=pointer, element=element
            )


def _intervals(document: Mapping[str, Any]) -> Iterator[tuple[str, Mapping[str, float]]]:
    for side in ("data", "call"):
        for index, entry in enumerate(document["ranges"][side]):
            yield f"/ranges/{side}/{index}", entry
    for index, parameter in enumerate(document["parameters"]):
        for member in ("data_range", "call_range"):
            if parameter[member] is not None:
                yield f"/parameters/{index}/{member}", parameter[member]


def _check_rules(document: Mapping[str, Any]) -> None:
    _check_pressures(document)
    _check_formulas(document)
    _check_reactions(document)
    for pointer, entry in _intervals(document):
        if entry["min"] > entry["max"]:
            raise ExternalDescriptionError("external_range_empty", pointer=pointer)
    for port in _material(document):
        if port["name"] not in document["nominal"]["n_total"]:
            raise ExternalDescriptionError("external_nominal_missing", port=port["name"])


# ---------------------------------------------------------------------------------------------
# The descriptor


def inlet_point(port: str) -> str:
    """The state point (h, P) of the inlet `port`, which gives its T."""
    return f"in_{port}"


def outlet_point(port: str) -> str:
    """The state point (T, P) of the outlet `port`, which gives its enthalpy flow."""
    return f"out_{port}"


def inlet_temperature(port: str) -> str:
    return f"t_in_{port}"


def outlet_temperature(port: str) -> str:
    return f"t_out_{port}"


def moved_parameter(parameter: str) -> str:
    return f"par_{parameter}"


def duty_port(document: Mapping[str, Any]) -> str:
    """The name of the unit's energy port: the description's own, else `DUTY`."""
    return next((p["name"] for p in document["ports"] if p["kind"] == "energy"), DUTY)


def parameter_kind(parameter: Mapping[str, Any]) -> str:
    """The quantity kind of a movable parameter's variable and row."""
    kind: str = parameter["quantity_kind"]
    return kind if kind in SCALED_KINDS else "dimensionless"


def _ports(document: Mapping[str, Any]) -> list[dict[str, Any]]:
    """The manifest's ports. The heat into the unit is positive whatever the description calls the
    direction of its duty (I6), so the energy port is an inlet; it may stay unconnected."""
    material = [_port(port) for port in _material(document)]
    return [*material, _port({"name": duty_port(document), **_DUTY_PORT})]


_DUTY_PORT: Final = MappingProxyType(
    {"kind": "energy", "direction": "inlet", "presence": "required"}
)


def _port(port: Mapping[str, Any]) -> dict[str, Any]:
    found = {
        "name": port["name"],
        "kind": port["kind"],
        "direction": port["direction"],
        "multiplicity": "optional" if port["presence"] == "optional" else 1,
        "subset_fill": False,
    }
    if port["kind"] == "material":
        found["accepts"] = ["mat-v1"]
    return found


def _parameter(parameter: Mapping[str, Any], call: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """A parameter that does not move is a setting of `open`, so it is structural. Its domain is
    where its own `call_range` and the `call` ranges that name it meet."""
    domain: dict[str, Any] = {"integer": parameter["integer"]}
    limits = [entry for entry in call if entry["quantity"] == parameter["name"]]
    limits += [parameter["call_range"]] if parameter["call_range"] is not None else []
    if limits:
        domain["min"] = max(entry["min"] for entry in limits)
        domain["max"] = min(entry["max"] for entry in limits)
    return {
        "name": parameter["name"],
        "quantity_kind": parameter["quantity_kind"],
        "structural": not parameter["movable"],
        "domain": domain,
        "manipulable": parameter["movable"],
    }


def _choices(document: Mapping[str, Any]) -> list[dict[str, Any]]:
    """The choice of a constant set, for one set too, so that every instance names its own
    (design note section 4.3, R8: there is no silent default)."""
    sets = _names(document, "constant_sets", "id")
    if not sets:
        return []
    return [
        {
            "name": CONSTANTS,
            "quantity_kind": "dimensionless",
            "structural": True,
            "domain": {"values": sets, "integer": False},
            "manipulable": False,
        }
    ]


def _derivatives(document: Mapping[str, Any]) -> list[dict[str, Any]]:
    declared = document["derivatives"]
    listed: Sequence[str] = declared.get("inputs", "all")
    return [
        {
            "output": "outlets",
            "with_respect_to": input_names(document) if listed == "all" else list(listed),
            "method": _METHODS[declared["method"]],
        }
    ]


def _by_direction(document: Mapping[str, Any]) -> tuple[list[str], list[str]]:
    """The material inlets and outlets, in the description's order."""
    material = _material(document)
    inlets = [p["name"] for p in material if p["direction"] == "inlet"]
    return inlets, [p["name"] for p in material if p["direction"] == "outlet"]


def _movable(document: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    return [p for p in document["parameters"] if p["movable"]]


def _state_point(name: str, port: str, variable: str | None) -> dict[str, Any]:
    """A point of the stream at `port`: at its own (h, P), or at the T of `variable` and its P."""
    found: dict[str, Any] = {
        "id": name,
        "side": "main",
        "amounts": {"port": port},
        "spec": [["h" if variable is None else "T", "specific"], ["P", "specific"]],
        "candidates": "method",
        "outputs": ["T" if variable is None else "enthalpy_flow"],
        "formulation": "procedural",
    }
    if variable is not None:
        found["inputs"] = [{"variable": variable}, {"port": port}]
    return found


def _state_points(document: Mapping[str, Any]) -> list[dict[str, Any]]:
    inlets, outlets = _by_direction(document)
    return [
        *(_state_point(inlet_point(k), k, None) for k in inlets),
        *(_state_point(outlet_point(j), j, outlet_temperature(j)) for j in outlets),
    ]


def _variables(document: Mapping[str, Any]) -> list[dict[str, Any]]:
    inlets, outlets = _by_direction(document)
    temperatures = [*map(inlet_temperature, inlets), *map(outlet_temperature, outlets)]
    kinds = [(name, "temperature") for name in temperatures]
    kinds += [(moved_parameter(p["name"]), parameter_kind(p)) for p in _movable(document)]
    if document["thermal"] == "duty":
        kinds.append((SHIFT, "temperature"))
    return [{"name": name, "field": "x", "quantity_kind": kind} for name, kind in kinds]


def _row(row: str, kind: str, statement: str, index: str | None = None) -> dict[str, Any]:
    found = {
        "id": row,
        "accumulation": {"kind": "algebraic"},
        "quantity_kind": kind,
        "dimension": list(KINDS[kind]),
        "statement": statement,
    }
    return found if index is None else {**found, "index": index}


def _rows(document: Mapping[str, Any]) -> list[dict[str, Any]]:
    """The rows of design note section 5.1. A row of a port stands only where it is connected."""
    inlets, outlets = _by_direction(document)
    returned = [p["name"] for p in _material(document) if p["pressure"] == "returned"]
    shift = " - shift" if document["thermal"] == "duty" else ""
    return [
        *(_row(f"ext_tin_{k}", "temperature", "T_in - T(h, P, n) = 0") for k in inlets),
        *(
            _row(f"ext_par_{p['name']}", parameter_kind(p), "x[par] - p = 0")
            for p in _movable(document)
        ),
        *(_row(f"ext_n_{j}", "molar_flow", "n - p(u) = 0", "carried") for j in outlets),
        *(_row(f"ext_t_{j}", "temperature", f"T_out - f_T(u){shift} = 0") for j in outlets),
        *(_row(f"ext_p_{i}", "pressure", "P - f_P(u) = 0") for i in returned),
        *(_row(f"ext_h_{j}", "heat_rate", "mdot h - H(n, T_out, P) = 0") for j in outlets),
        _row("ext_energy", "heat_rate", "Q + sum mdot_in h_in - sum mdot_out h_out = 0"),
    ]


def _form(name: str, trigger: Mapping[str, Any], swap: str, label: Mapping[str, str]) -> Any:
    labels = [{"row": f"{name}_label", **label}]
    return {"id": name, "trigger": dict(trigger), "swap": [swap], "labels": labels}


def _zero_flow_forms(document: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Design note section 5.4: an inlet at rest has the T label 0, a dormant outlet the h of the
    first inlet, and with every outlet dormant the shift of the mode `duty` is 0."""
    inlets, outlets = _by_direction(document)

    def zero(variable: str) -> dict[str, str]:
        return {"field": "x", "label": "zero", "variable": variable}

    found = [
        _form(f"{k}_at_rest", {"port": k}, f"ext_tin_{k}", zero(inlet_temperature(k)))
        for k in inlets
    ]
    first = {"field": "h", "label": "first_inlet"}
    found += [_form(f"{j}_dormant", {"port": j}, f"ext_h_{j}", first) for j in outlets]
    if document["thermal"] == "duty":
        found.append(_form("unit_dormant", {"ports": outlets}, "ext_energy", zero(SHIFT)))
    return found


def _manifest(document: Mapping[str, Any]) -> dict[str, Any]:
    limitations = ["The equations inside the external model are not checked."]
    if document["conserves"] == "mass":
        limitations.append("Only the total mass balance of the external model is closed.")
    return {
        "manifest_format": "openflowsheet-unit-manifest-v2",
        "modes": ["steady"],
        "variant_of": None,
        "ports": _ports(document),
        "parameters": [
            *(_parameter(p, document["ranges"]["call"]) for p in document["parameters"]),
            *_choices(document),
        ],
        "internal_variables": _variables(document),
        "state_points": _state_points(document),
        "control_volumes": [],
        "rows": _rows(document),
        "zero_flow_forms": _zero_flow_forms(document),
        "zero_holdup_forms": [],
        "reactivation": {j: {"kind": "unit_code"} for j in _by_direction(document)[1]},
        "t_seed": "first_flowing_inlet",
        "phase_routing": [],
        "heat_ports": [],
        "heat_curve": None,
        "derivatives": _derivatives(document),
        "initialization": {
            "strategy": "upstream_propagation",
            "notes": "One call of the model at the inlets of the start.",
        },
        "execution": {
            "class": "external_process",
            "derivative_method": _METHODS[document["derivatives"]["method"]],
            "thread_safety": "unknown",
            "cost_class": "unknown",
        },
        "stateful": False,
        "causal_evaluation": False,
        "semantic_roles": ["other"],
        "validity": {
            "domain": {"components": _names(document, "components", "name")},
            "limitations": limitations,
        },
    }


def external_descriptor(description: str | Path, root: str | Path) -> dict[str, Any]:
    """The `unit_model` descriptor of the external model described at `description`, for a
    plugin's `package()`. `root` is the import root the package's `modules` are relative to.
    Raises `ExternalDescriptionError`; starts no process."""
    read = read_description(description, root)
    document = read.document
    return {
        "descriptor_format": "openflowsheet-extension-v1",
        "kind": "unit_model",
        "id": document["id"],
        "version": document["version"],
        "title": document["title"],
        "status": "declared",
        "requires": [["conn:mat-v1"]],
        "provides": [],
        "limitations": [],
        "platforms": ["any"],
        "pip_extra": None,
        "data_rights": None,
        "implementation": {"modules": list(read.modules), "factory": None},
        "payload": _manifest(document),
    }


def registered_description(
    entry: Registered, root: Path | None
) -> tuple[ExternalDescription, Path]:
    """The description of the registered external model `entry` and its package, the directory of
    the description, read again below its import root `root`. Raises `ExternalDescriptionError`,
    `external_environment_changed` when a byte has moved since the registration."""
    modules = entry.document["implementation"]["modules"]
    if root is None:
        raise ExternalDescriptionError("external_file_missing", path=modules[0])
    base = root.resolve()
    if self_sha256(base, modules) != entry.self_sha256:
        raise ExternalDescriptionError("external_environment_changed")
    for module in modules:
        place = base / module
        if module.endswith(".json") and _parse(place).get("format") == FORMAT:
            return read_description(place, base), place.parent
    raise ExternalDescriptionError("external_file_missing", path="external-unit.json")
