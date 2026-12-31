"""A dynamic document as documents: the scenario, and the revision as the run in time sees it
(ADR 0066 D5, Amendment 1 A-3, A-3b, A-4; design note F7-refresh 3.7). Nothing is compiled here.

`effective` checks the scenario against its schema and its revision, then gives each instance its
mode:

- an instance whose model runs in dynamic mode only is taken as the revision names it;
- any other whose model has a registered variant (`variant_of`, `modes` with `dynamic`) is replaced
  by it, by the one `variants` names when there are several, unless `quasi_steady` names it: the
  variant takes the parameters both models declare and those of `variant_parameters`;
- the rest stays steady, and one with a material inlet and outlet is reported `quasi_steady_unit`.

Its parameters are then checked against the manifest of the model it runs. Every refusal is a
`Refusal`: the code, which of the two documents, and the JSON pointer in it.
"""

from __future__ import annotations

import copy
import math
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Final, Literal

from openflowsheet.application.v2_instances import (
    parameter_refusals,
    parameter_value,
    referenced_reactions,
    with_defaults,
)
from openflowsheet.dynamic.inputs import TimeInput
from openflowsheet.dynamic.schema_findings import judged
from openflowsheet.registry.tokens import Coded
from openflowsheet.revision_v2 import RevisionV2, RevisionV2Error, content_hash
from openflowsheet.revision_v2.parse import parse
from openflowsheet.schema_check import DocumentSchemaError
from openflowsheet.units import UnitConversionError, convert_input_value
from openflowsheet.units_v2.binding import v2_units

if TYPE_CHECKING:
    from openflowsheet.registry import Registry
    from openflowsheet.registry.descriptor import Registered

__all__ = [
    "DynamicRefusedError",
    "Effective",
    "Refusal",
    "effective",
    "in_program",
    "invalid",
    "located",
    "parsed_revision",
    "parsed_scenario",
    "time_refusals",
    "trajectories",
]

SCHEMA: Final = "dynamic-scenario.schema.json"
type Source = Literal["revision", "scenario"]


@dataclass(frozen=True, slots=True)
class Refusal:
    coded: Coded
    document: Source
    pointer: str


class DynamicRefusedError(ValueError):
    """A dynamic document refused, by one or more `Refusal`s."""

    def __init__(self, refusals: Sequence[Refusal]) -> None:
        first = refusals[0]
        more = f" and {len(refusals) - 1} more" if len(refusals) > 1 else ""
        told = f"{first.coded.code}({', '.join(first.coded.params.values())})"
        super().__init__(f"{told} at {first.document}#{first.pointer}{more}")
        self.refusals = tuple(refusals)


def refused(code: str, params: Mapping[str, str], document: Source, pointer: str) -> Refusal:
    return Refusal(Coded(code, dict(params)), document, pointer)


def invalid(pointer: str, rule: str, document: Source = "scenario") -> Refusal:
    """The member at `pointer` breaks `rule`, one that a reader can act on."""
    return refused("schema_invalid", {"pointer": pointer, "rule": rule}, document, pointer)


def _schema(pointer: str, rule: str) -> Refusal:
    """What the scenario's schema refuses; in a functional program it is the program's code."""
    if pointer.startswith("/programs/"):
        name, *within = pointer.removeprefix("/programs/").split("/")
        coded = Coded("functional_program_invalid", {})
        return in_program(name, coded, "".join(f"/{member}" for member in within))
    return invalid(pointer, rule)


def in_program(name: str, coded: Coded, pointer: str) -> Refusal:
    """The refusal of the scenario's program `name` at `pointer` in it."""
    where = f"/programs/{name}{pointer}"
    params = dict(coded.params)
    if coded.code != "construct_unavailable":
        params["pointer"] = where
    return refused(coded.code, params, "scenario", where)


# -- the revision ----------------------------------------------------------------------------------


def parsed_revision(document: Any) -> RevisionV2:
    """The v2 revision `document`. One of version 1 has no unit that runs in time: it is
    `mode_unsupported(dynamic)`; what else the schema refuses is `schema_invalid` at its member."""
    if isinstance(document, Mapping) and document.get("schema_version") == 1:
        raise DynamicRefusedError(
            [refused("mode_unsupported", {"mode": "dynamic"}, "revision", "/schema_version")]
        )
    try:
        return parse(document)
    except RevisionV2Error as error:
        pointer = error.coded.params["pointer"]
        raise DynamicRefusedError([Refusal(error.coded, "revision", pointer)]) from error


# -- the scenario ----------------------------------------------------------------------------------


def parsed_scenario(document: Any, revision: RevisionV2) -> Mapping[str, Any]:
    """`document`, valid against the schema, of `revision`, with finite and ordered times."""
    try:
        judged(SCHEMA, document)
    except DocumentSchemaError as error:
        raise DynamicRefusedError([_schema(error.pointer, error.message)]) from error
    found = [_schema(pointer, "a finite number") for pointer in _not_finite(document, "")]
    found = found or _horizon(document)
    held = content_hash(revision.document)
    if document["revision"] != held:
        params = {"expected": held, "found": document["revision"]}
        found.append(refused("scenario_revision_mismatch", params, "scenario", "/revision"))
    if found:
        raise DynamicRefusedError(found)
    return document  # type: ignore[no-any-return]


def _horizon(document: Mapping[str, Any]) -> list[Refusal]:
    t0, t_end = document["t0"], document["t_end"]
    return [] if t0 < t_end else [invalid("/t_end", f"t_end is after t0: {t_end!r}, t0 {t0!r}")]


def time_refusals(document: Mapping[str, Any]) -> list[Refusal]:
    """The rules on the times of `document`, valid against its schema, that need no revision."""
    return _horizon(document) or trajectories(document, [""] * len(document["inputs"]))[1]


def _not_finite(node: Any, pointer: str) -> Iterator[str]:
    if isinstance(node, float) and not math.isfinite(node):
        yield pointer
    members: Any = ()
    if isinstance(node, Mapping):
        members = node.items()
    elif isinstance(node, list):
        members = enumerate(node)
    for name, member in members:
        yield from _not_finite(member, f"{pointer}/{name}")


def target_name(target: Mapping[str, str]) -> str:
    """A parameter or specification target as F2's `parameter_binding_conflict` names it."""
    if "specification" in target:
        return f"specification:{target['specification']}"
    return f"{target['instance']}.{target['parameter']}"


def trajectories(
    scenario: Mapping[str, Any], targets: Sequence[str]
) -> tuple[tuple[TimeInput, ...], list[Refusal]]:
    """The scenario's time inputs, `targets` their parameter ids, and the refusals of those that
    break a rule: every breakpoint lies strictly inside (t0, t_end)."""
    inputs, found = [], []
    for at, (entry, target) in enumerate(zip(scenario["inputs"], targets, strict=True)):
        given = entry["trajectory"]
        times, values = (tuple(float(v) for v in given[name]) for name in ("times", "values"))
        made = TimeInput(target, given["kind"], times, values)
        pointer = f"/inputs/{at}/trajectory"
        refusal = _trajectory_refusal(made, entry["target"], scenario, pointer)
        if refusal is not None:
            found.append(refusal)
        inputs.append(made)
    return tuple(inputs), found


def _trajectory_refusal(
    made: TimeInput, target: Mapping[str, str], scenario: Mapping[str, Any], pointer: str
) -> Refusal | None:
    """The first rule `made`, at `pointer`, breaks."""
    if (problem := made.problem()) is not None:
        return invalid(f"{pointer}/{problem[0]}", problem[1])
    times = made.times
    if times and times[0] <= scenario["t0"]:
        params = {"target": target_name(target)}
        return refused("time_input_at_start", params, "scenario", f"{pointer}/times/0")
    if times and times[-1] >= scenario["t_end"]:
        late = next(i for i, t in enumerate(times) if t >= scenario["t_end"])
        rule = f"every time is before t_end: {times[late]!r}, t_end {scenario['t_end']!r}"
        return invalid(f"{pointer}/times/{late}", rule)
    return None


# -- the revision a run in time sees ---------------------------------------------------------------


@dataclass
class Effective:
    revision: RevisionV2
    dynamic: frozenset[str]
    notices: list[Coded] = field(default_factory=list)


def _manifest(entry: Registered) -> Mapping[str, Any]:
    return entry.document["payload"]  # type: ignore[no-any-return]


class _Variants:
    """The choice of each instance's model (module docstring)."""

    def __init__(self, scenario: Mapping[str, Any], registry: Registry) -> None:
        self.units = v2_units(registry)
        self.named = scenario.get("variants", {})
        self.given = scenario.get("variant_parameters", {})
        self.steady = frozenset(scenario["quasi_steady"])
        self.refusals: list[Refusal] = []
        self.notices: list[Coded] = []

    def _refuse(self, code: str, params: Mapping[str, str], pointer: str) -> None:
        self.refusals.append(refused(code, params, "scenario", pointer))

    def known(self, instances: Sequence[str]) -> None:
        """Every instance the scenario names is one of the revision's."""
        places = [(f"/quasi_steady/{i}", n) for i, n in enumerate(sorted(self.steady))]
        places += [(f"/variants/{n}", n) for n in self.named]
        places += [(f"/variant_parameters/{n}", n) for n in self.given]
        for pointer, name in places:
            if name not in instances:
                self._refuse("instance_missing", {"instance": name}, pointer)

    def _candidates(self, model: str) -> list[Registered]:
        return [
            entry
            for _, entry in sorted(self.units.items())
            if _manifest(entry)["variant_of"] == model and "dynamic" in _manifest(entry)["modes"]
        ]

    def chosen(self, name: str, model: str) -> Registered | None:
        """The variant that replaces `model` at the instance `name`; `None` keeps it steady."""
        found = self._candidates(model)
        if name in self.steady:
            self._not_dynamic("variants", self.named, name)
            self._not_dynamic("variant_parameters", self.given, name)
            return None
        if name in self.named:
            found = [entry for entry in found if entry.id == self.named[name]]
            if not found:
                self._not_dynamic("variants", self.named, name)
        elif not found:
            self._not_dynamic("variant_parameters", self.given, name)
        if len(found) > 1:
            params = {"instance": name, "variants": ", ".join(entry.id for entry in found)}
            self._refuse("dynamic_variant_ambiguous", params, "/variants")
        return found[0] if len(found) == 1 else None

    def _not_dynamic(self, member: str, entries: Mapping[str, Any], name: str) -> None:
        """Refuses the entry of `name` in the scenario's `member`, if it has one."""
        if name in entries:
            params = {"mode": "dynamic", "instance": name}
            self._refuse("mode_unsupported", params, f"/{member}/{name}")

    def replaced(self, instance: Mapping[str, Any], entry: Registered) -> dict[str, Any]:
        """`instance` as `entry`, with the parameters of the module docstring."""
        name, given = instance["id"], self.given.get(instance["id"], {})
        model = (instance["model"]["id"], instance["model"]["version"])
        steady = {p["name"] for p in _manifest(self.units[model])["parameters"]}
        declared = {p["name"] for p in _manifest(entry)["parameters"]}
        for added in given:
            if added in steady or added not in declared:
                params = {"instance": name, "parameter": added}
                pointer = f"/variant_parameters/{name}/{added}"
                self._refuse("parameter_unknown", params, pointer)
        self.notices += [
            Coded("variant_parameter_unused", {"instance": name, "parameter": held})
            for held in instance["parameters"]
            if held in steady - declared
        ]
        kept = {n: v for n, v in instance["parameters"].items() if n in declared or n not in steady}
        model_of = {"id": entry.id, "version": entry.version, "artifact_ref": None}
        return {**instance, "model": model_of, "parameters": {**kept, **given}}


def effective(revision: RevisionV2, scenario: Mapping[str, Any], registry: Registry) -> Effective:
    """`revision` with every instance's model for this run. Raises `DynamicRefusedError`."""
    document = copy.deepcopy(dict(revision.document))
    variants = _Variants(scenario, registry)
    variants.known([i["id"] for i in document["instances"]])
    dynamic: set[str] = set()
    found: list[Refusal] = []
    for at in range(len(document["instances"])):
        entry = _in_dynamic_mode(document, at, variants, found)
        if entry is None:
            continue
        dynamic.add(document["instances"][at]["id"])
        refusals = _parameter_refusals(document, at, _manifest(entry), variants.given)
        if not refusals:
            document["instances"][at] = with_defaults(_manifest(entry), document["instances"][at])
        found += refusals
    if found or variants.refusals:
        raise DynamicRefusedError([*variants.refusals, *found])
    if not dynamic:
        raise DynamicRefusedError(
            [refused("mode_unsupported", {"mode": "dynamic"}, "revision", "/instances")]
        )
    return Effective(parse(document), frozenset(dynamic), variants.notices)


def _in_dynamic_mode(
    document: dict[str, Any], at: int, variants: _Variants, found: list[Refusal]
) -> Registered | None:
    """The model instance `at` of `document` runs in dynamic mode, its variant written into
    `document` when it has one; `None` when it stays steady or is refused."""
    instance = document["instances"][at]
    name, model = instance["id"], instance["model"]
    entry = variants.units.get((model["id"], model["version"]))
    if entry is None:
        return None  # the validation's refusal
    if "steady" in _manifest(entry)["modes"]:
        chosen = variants.chosen(name, model["id"])
        if chosen is None:
            variants.notices += _stays_steady(name, entry)
            return None
        document["instances"][at] = variants.replaced(instance, chosen)
        return chosen
    if name in variants.steady or name in variants.named or name in variants.given:
        member = "quasi_steady" if name in variants.steady else "variants"
        params = {"mode": "steady", "instance": name}
        found.append(refused("mode_unsupported", params, "scenario", f"/{member}"))
        return None
    return entry


def _stays_steady(name: str, entry: Registered) -> list[Coded]:
    ends = {p["direction"] for p in _manifest(entry)["ports"] if p["kind"] == "material"}
    return [Coded("quasi_steady_unit", {"instance": name})] if len(ends) > 1 else []


def _parameter_refusals(
    document: Mapping[str, Any],
    at: int,
    manifest: Mapping[str, Any],
    given: Mapping[str, Mapping[str, Any]],
) -> list[Refusal]:
    """A dynamic instance's parameters against its manifest: one the unit does not declare, one it
    needs, one of another form, and a quantity in a unit that is not one of its kind's."""
    instance = document["instances"][at]
    name = instance["id"]
    declared = {p["name"] for p in manifest["parameters"]}

    def place(parameter: str) -> tuple[Source, str]:
        if parameter in given.get(name, {}):
            return "scenario", f"/variant_parameters/{name}/{parameter}"
        if name in given and parameter not in instance["parameters"]:
            return "scenario", f"/variant_parameters/{name}"
        missing = parameter not in instance["parameters"]
        end = "" if missing else f"/{parameter}"
        return "revision", f"/instances/{at}/parameters{end}"

    found = [
        refused("parameter_unknown", {"instance": name, "parameter": p}, *place(p))
        for p in instance["parameters"]
        if p not in declared
    ]
    judged = {n: v for n, v in instance["parameters"].items() if n in declared}
    reactions = referenced_reactions(document, instance)
    coded = parameter_refusals(manifest, {**instance, "parameters": judged}, reactions)
    found += [Refusal(c, *place(c.params["parameter"])) for c in coded]
    found += _unit_refusals(judged, place)
    return found or _range_refusals(name, judged, manifest, place)


def _unit_refusals(
    judged: Mapping[str, Any], place: Callable[[str], tuple[Source, str]]
) -> list[Refusal]:
    """Each quantity of `judged` in a unit that is not one of its kind's."""
    found = []
    for parameter, value in judged.items():
        if isinstance(value, Mapping) and "unit" in value and not _convertible(value):
            source, pointer = place(parameter)
            pointer = f"{pointer}/unit"
            found.append(invalid(pointer, f"not a unit of the kind {value['kind']}", source))
    return found


def _range_refusals(
    instance: str,
    judged: Mapping[str, Any],
    manifest: Mapping[str, Any],
    place: Callable[[str], tuple[Source, str]],
) -> list[Refusal]:
    """Each quantity, of its parameter's kind, outside the parameter's `domain`. The rows of
    `separated_contents` divide by its volume and its nominal drop, so these are not zero either."""
    contents = manifest.get("separated_contents", {})
    divisors = {contents.get("volume"), contents.get("dp_nominal")}
    found = []
    for name, domain in ((p["name"], p["domain"]) for p in manifest["parameters"]):
        value = judged.get(name)
        if not isinstance(value, Mapping):
            continue
        si = parameter_value(name, value, value["kind"])
        inside = domain.get("min", -math.inf) <= si <= domain.get("max", math.inf)
        if not inside or (name in divisors and si == 0.0):
            params = {"instance": instance, "parameter": name}
            found.append(refused("parameter_quantity_invalid", params, *place(name)))
    return found


def _convertible(value: Mapping[str, Any]) -> bool:
    kind = value["kind"]
    try:
        convert_input_value("parameter", value["value"], value["unit"], kind, kind, "", None, {})
    except UnitConversionError:
        return False
    return True


# -- where a refusal of the revision's own checks is -----------------------------------------------


def located(coded: Coded, revision: RevisionV2) -> Refusal:
    """`coded`, of the validation or the compiler, at the member of the revision it names."""
    params = coded.params
    named = _named(revision.document, params)
    if named is None:
        return Refusal(coded, "revision", params.get("pointer", ""))
    pointer, entry = named
    if params.get("parameter") in entry.get("parameters", {}):
        pointer += f"/parameters/{params['parameter']}"
    return Refusal(coded, "revision", pointer)


def _named(
    document: Mapping[str, Any], params: Mapping[str, str]
) -> tuple[str, Mapping[str, Any]] | None:
    """The pointer and the entry of the first member of the revision that `params` names."""
    for member, param in (
        ("connections", "connection"),
        ("specifications", "specification"),
        ("connections", "specification"),  # a probe is judged as a specification of its id
        ("instances", "instance"),
    ):
        if param not in params:
            continue
        for at, entry in enumerate(document[member]):
            if entry["id"] == params[param]:
                return f"/{member}/{at}", entry
    return None
