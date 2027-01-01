"""Detailed external models (ADR 0084; design note X27 section 4.1): the description
`external-unit.json` and the `unit_model` descriptor a registration gives it.

Reading a description starts no process (I5). The descriptor's `implementation.modules` are the
description and every file it lists, so the registry's `self_sha256` (ADR 0060 D3) moves with one
byte of any of them; `ExternalDescription` holds the same digests, which the session and the
record compare (WO4, WO6). The unit's code is WO5's: the descriptor has no factory, and its
manifest declares no rows.
"""

from __future__ import annotations

from collections.abc import Collection, Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from types import MappingProxyType
from typing import Any, Final

from openflowsheet.canonical import CanonicalizationError, first_noncanonical, load_document
from openflowsheet.registry.selfhash import SelfHashUnavailableError, file_sha
from openflowsheet.registry.tokens import Coded
from openflowsheet.schema_check import schema_errors
from openflowsheet.units import UnknownKindError, dimension_of

SCHEMA_NAME: Final = "external-unit.schema.json"

#: Manifest derivative method by the description's (`none`: the flowsheet takes differences).
_METHODS: Final = MappingProxyType(
    {"exact": "analytic", "approximate": "finite_difference", "none": "finite_difference"}
)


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


def _flow_port(term: str, ports: Collection[str], components: Collection[str]) -> str | None:
    """The port of `<port>.n.<component>`, or `None` when `term` is not such a name."""
    parts = term.split(".")
    if len(parts) != 3 or parts[1] != "n" or parts[0] not in ports or parts[2] not in components:
        return None
    return parts[0]


def _quantity_known(document: Mapping[str, Any], quantity: str) -> bool:
    """Whether a range's `quantity` names something: a parameter, a material port's `T`, `P`,
    `n_total` or `x.<c>`, or a ratio of two component flows of one port."""
    ports = [p["name"] for p in _material(document)]
    components = _names(document, "components", "name")
    top, ratio, bottom = quantity.partition("/")
    if ratio:
        port = _flow_port(top, ports, components)
        return port is not None and port == _flow_port(bottom, ports, components)
    known = {f"{port}.{name}" for port in ports for name in ("T", "P", "n_total")}
    known |= {f"{port}.x.{c}" for port in ports for c in components}
    return quantity in known or quantity in _names(document, "parameters", "name")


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


def _unknown(pointer: str, name: str) -> ExternalDescriptionError:
    return ExternalDescriptionError("external_name_unknown", pointer=pointer, name=name)


def _check_names(document: Mapping[str, Any]) -> None:
    _unique(document)
    for pointer, name, known in _references(document):
        if name not in known:
            raise _unknown(pointer, name)
    for side in ("data", "call"):
        for index, entry in enumerate(document["ranges"][side]):
            if not _quantity_known(document, entry["quantity"]):
                raise _unknown(f"/ranges/{side}/{index}/quantity", entry["quantity"])
    for index, parameter in enumerate(document["parameters"]):
        try:
            dimension_of(parameter["quantity_kind"])
        except UnknownKindError:
            pointer = f"/parameters/{index}/quantity_kind"
            raise _unknown(pointer, parameter["quantity_kind"]) from None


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
            raise ExternalDescriptionError("external_formula_missing", component=component["name"])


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
    for pointer, entry in _intervals(document):
        if entry["min"] > entry["max"]:
            raise ExternalDescriptionError("external_range_empty", pointer=pointer)
    for port in _material(document):
        if port["name"] not in document["nominal"]["n_total"]:
            raise ExternalDescriptionError("external_nominal_missing", port=port["name"])


# ---------------------------------------------------------------------------------------------
# The descriptor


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


def _parameter(parameter: Mapping[str, Any]) -> dict[str, Any]:
    """A parameter that does not move is a setting of `open`, so it is structural."""
    domain: dict[str, Any] = {"integer": parameter["integer"]}
    if parameter["call_range"] is not None:
        domain.update(parameter["call_range"])
    return {
        "name": parameter["name"],
        "quantity_kind": parameter["quantity_kind"],
        "structural": not parameter["movable"],
        "domain": domain,
        "manipulable": parameter["movable"],
    }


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


def _manifest(document: Mapping[str, Any]) -> dict[str, Any]:
    limitations = ["The equations inside the external model are not checked."]
    if document["conserves"] == "mass":
        limitations.append("Only the total mass balance of the external model is closed.")
    return {
        "manifest_format": "openflowsheet-unit-manifest-v2",
        "modes": ["steady"],
        "variant_of": None,
        "ports": [_port(port) for port in document["ports"]],
        "parameters": [_parameter(parameter) for parameter in document["parameters"]],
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
        "validity": {"domain": {}, "limitations": limitations},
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
