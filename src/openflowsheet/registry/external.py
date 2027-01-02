"""Detailed external models (ADR 0084; design note X27 section 4.1): the description
`external-unit.json` and the `unit_model` descriptor a registration gives it.

Reading a description starts no process (I5). The descriptor's `implementation.modules` are the
description and every file it lists, so the registry's `self_sha256` (ADR 0060 D3) moves with one
byte of any of them, except that a CRLF line end is read as LF. `ExternalDescription` holds the same
digests, which the session and the record compare by the same rule (WO4, WO6). The unit's code is
WO5's: the descriptor has no factory, and its manifest declares no rows.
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
from openflowsheet.registry.selfhash import SelfHashUnavailableError, file_sha
from openflowsheet.registry.tokens import Coded
from openflowsheet.schema_check import schema_errors
from openflowsheet.units import KINDS
from openflowsheet.units.formula import formula_counts

SCHEMA_NAME: Final = "external-unit.schema.json"

#: Manifest derivative method by the description's (`none`: the flowsheet takes differences).
_METHODS: Final = MappingProxyType(
    {"exact": "analytic", "approximate": "finite_difference", "none": "finite_difference"}
)

#: The choice parameter that names one of `constant_sets` in an instance.
CONSTANTS: Final = "constants"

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
    names = _names(document, "parameters", "name")
    if "constant_sets" in document and CONSTANTS in names:
        pointer = f"/parameters/{names.index(CONSTANTS)}/name"
        raise ExternalDescriptionError("external_name_repeated", pointer=pointer, name=CONSTANTS)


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


def _manifest(document: Mapping[str, Any]) -> dict[str, Any]:
    limitations = ["The equations inside the external model are not checked."]
    if document["conserves"] == "mass":
        limitations.append("Only the total mass balance of the external model is closed.")
    return {
        "manifest_format": "openflowsheet-unit-manifest-v2",
        "modes": ["steady"],
        "variant_of": None,
        "ports": [_port(port) for port in document["ports"]],
        "parameters": [*map(_parameter, document["parameters"]), *_choices(document)],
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
