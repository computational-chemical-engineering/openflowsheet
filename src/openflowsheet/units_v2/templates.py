"""Template instances of a v2 revision, flattened (ADR 0065 D13; LINE07 F6-WO8).

`flatten(document, read, root)` replaces each instance that carries `template: {revision, ports,
parameters}` by the instances, connections and specifications of the template revision whose
`content_hash` is `revision`, recursively:

- **Ids.** An inner instance, connection or specification id becomes `<outer id>/<inner id>` (an
  owner path of `material.vid`'s grammar), so an id depends on ids only, never on array order.
- **Ports and parameters.** `ports` and `parameters` map an exposed name to
  `<inner instance>.<name>` of the template revision. An outer connection's end on an exposed
  port, or a signal's sink into an exposed parameter, is moved to the inner one; an outer
  `parameters` entry replaces the inner instance's value. An exposed name of an inner template
  instance resolves through it.
- **Specifications.** Inner ones are kept, their targets prefixed.
- **Sources.** `(<instance path>, <content_hash>)` of every template instance, nested ones included:
  the `template` rows of the structure document (D3).

The result is derived: nobody stores it, and a run's record names the authored revision. A document
without a template instance is returned as it is, the same object.

Order: the inner instances take their template instance's place; inner connections and
specifications follow the outer ones, in template-instance order.

Refusals (`TemplateRefusedError.refusals`, sorted and unique; an instance is named by its path).
A template that cannot be expanded ends the flattening at once:

- `template_unavailable(<hash>)`: `read` has no such revision;
- `template_cycle(<hash>)`: the hash is already on the path from `root`, the authored revision's;
- `construct_unavailable(template_depth:<instance>, design-lane)`: deeper than `MAX_DEPTH`.

The others are all found:

- `template_port_unknown(<instance>, <port>)`: a port the instance does not expose, or an exposed
  one that names no inner instance or no exposed port of an inner template;
- `parameter_unsupported(<instance>, <parameter>)`: the same for a parameter;
- `specification_target_unknown(<specification or signal>)`: a `{variable}` target that names a
  flattened id, which only the template itself may do;
- `model_unsupported(<instance>, <model>)`: a template instance's `model` is not `TEMPLATE_MODEL`;
- `construct_unavailable(references:<instance>, F6)`, and `(section:<namespace>, F6)` of a template;
- `construct_unavailable(template_<member>:<instance>, design-lane)`: the template's `convention`,
  `component_set`, `materials`, `reaction_sets` or default `property_methods` is not the outer
  revision's (a flowsheet has one of each; its definitions and reaction sets may be a subset).

That an inner port or parameter exists on its unit is judged on the flattened document, as for any
instance.
"""

from __future__ import annotations

import copy
from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass, field
from typing import Any, Final

from openflowsheet.canonical import canonical_json
from openflowsheet.material.definitions import normalise_instance
from openflowsheet.registry.tokens import Coded

__all__ = [
    "MAX_DEPTH",
    "TEMPLATE_MODEL",
    "Flattened",
    "TemplateReader",
    "TemplateRefusedError",
    "flatten",
]

#: D13: the deepest nesting of template instances.
MAX_DEPTH: Final = 8
#: The `model.id` of a template instance (`model` is required by D11 and names no unit here).
TEMPLATE_MODEL: Final = "template"
#: A stored v2 revision document by its `content_hash`, or `None`.
TemplateReader = Callable[[str], Mapping[str, Any] | None]

#: The target members that begin with the id of what they name (ADR 0062 D7, D10).
_TARGET_IDS: Final = ("variable", "stream", "energy", "signal", "object_id")
_FOUNDATION: Final = "design-lane"


class TemplateRefusedError(ValueError):
    """The typed refusals of a revision whose templates do not flatten."""

    def __init__(self, refusals: Iterable[Coded]) -> None:
        unique = {coded.sort_key(): coded for coded in refusals}
        self.refusals = tuple(unique[key] for key in sorted(unique))
        super().__init__("; ".join(f"{c.code}{tuple(c.params.values())}" for c in self.refusals))


@dataclass(frozen=True, slots=True)
class Flattened:
    """A revision document without template instances, and its `template` structure sources."""

    document: Mapping[str, Any]
    sources: tuple[tuple[str, str], ...] = ()


#: Exposed name -> the flattened instance and its own name of the port or parameter.
_Names = dict[str, tuple[str, str]]


@dataclass(frozen=True, slots=True)
class _Level:
    """One document flattened, its ids relative to it: what each of its template instances exposes,
    by kind (`port`, `parameter`) and instance, and its `template` sources."""

    document: dict[str, Any]
    exposed: dict[str, dict[str, _Names]]
    sources: list[tuple[str, str]]


def flatten(document: Mapping[str, Any], read: TemplateReader, root: str) -> Flattened:
    """`document` (`content_hash` `root`) with every template instance flattened (module
    docstring); raises `TemplateRefusedError`."""
    if not any("template" in instance for instance in document["instances"]):
        return Flattened(document)
    flattener = _Flattener(read)
    level = flattener.level(document, "", (root,))
    if flattener.refusals:
        raise TemplateRefusedError(flattener.refusals)
    return Flattened(level.document, tuple(sorted(level.sources)))


@dataclass(slots=True)
class _Flattener:
    """One flattening: the reader and the refusals found. In every method `at` is the path of the
    document in hand (`""`, or `<path>/`), which refusals name instances by."""

    read: TemplateReader
    refusals: list[Coded] = field(default_factory=list)

    def level(self, source: Mapping[str, Any], at: str, path: tuple[str, ...]) -> _Level:
        """`source` flattened; `path` holds the hashes from the root to `source`, both included."""
        document = copy.deepcopy(dict(source))
        level = _Level(document, {"port": {}, "parameter": {}}, [])
        inner: dict[str, _Level] = {}
        for instance in document["instances"]:
            if "template" in instance:
                inner[instance["id"]] = found = self.template(instance, document, at, path)
                self.expose(instance, found, level, at)
                self.override(instance, found, level, at)
        self.rewire(level, at)
        _merge(level, inner)
        level.sources.extend(
            (i["id"], i["template"]["revision"]) for i in source["instances"] if i["id"] in inner
        )
        return level

    def template(
        self, instance: Mapping[str, Any], outer: Mapping[str, Any], at: str, path: tuple[str, ...]
    ) -> _Level:
        """The template revision of `instance`, flattened."""
        name, sha = at + instance["id"], instance["template"]["revision"]
        model = instance["model"]["id"]
        if model != TEMPLATE_MODEL:
            self.refusals.append(Coded("model_unsupported", {"instance": name, "model": model}))
        if "references" in instance:
            self.refusals.append(_unavailable(f"references:{name}", "F6"))
        if sha in path:
            raise TemplateRefusedError([*self.refusals, Coded("template_cycle", {"revision": sha})])
        if len(path) > MAX_DEPTH:
            deep = _unavailable(f"template_depth:{name}", _FOUNDATION)
            raise TemplateRefusedError([*self.refusals, deep])
        document = self.read(sha)
        if document is None:
            unavailable = Coded("template_unavailable", {"revision": sha})
            raise TemplateRefusedError([*self.refusals, unavailable])
        self.refusals.extend(_foreign(document, outer, name))
        return self.level(document, f"{name}/", (*path, sha))

    def expose(self, instance: Mapping[str, Any], inner: _Level, level: _Level, at: str) -> None:
        """Resolve what `instance` exposes in its flattened template `inner`, into `level`."""
        name, kept = instance["id"], {i["id"] for i in inner.document["instances"]}
        for kind, member in (("port", "ports"), ("parameter", "parameters")):
            found = level.exposed[kind][name] = {}
            for exposed, value in instance["template"][member].items():
                target = _resolved(value, kept, inner.exposed[kind])
                if target is None:
                    self.refusals.append(_unknown(kind, at + name, exposed))
                else:
                    found[exposed] = (f"{name}/{target[0]}", target[1])

    def override(self, instance: Mapping[str, Any], inner: _Level, level: _Level, at: str) -> None:
        """Write `instance`'s parameters over the inner instances' values."""
        name, slot = instance["id"], instance["template"]
        exposed = level.exposed["parameter"][name]
        instances = {f"{name}/{i['id']}": i for i in inner.document["instances"]}
        for parameter, value in instance["parameters"].items():
            if parameter in exposed:
                target, local = exposed[parameter]
                instances[target]["parameters"][local] = value
            elif parameter not in slot["parameters"]:  # else refused with the exposure
                self.refusals.append(_unknown("parameter", at + name, parameter))

    def rewire(self, level: _Level, at: str) -> None:
        """Move the document's own connection ends from a template instance to what it exposes, and
        refuse its own `{variable}` targets that name a flattened id."""
        for connection in level.document["connections"]:
            for end in ("from", "to"):
                connection[end] = self.moved(connection[end], level, at)
            self.target(connection["from"].get("probe", {}), at + connection["id"])
        for spec in level.document["specifications"]:
            self.target(spec["target"], at + spec["id"])

    def moved(self, endpoint: Mapping[str, Any], level: _Level, at: str) -> Mapping[str, Any]:
        """A connection end, on the inner instance when it names a template instance."""
        kind = "port" if "port" in endpoint else "parameter"
        names = level.exposed[kind].get(endpoint.get("instance", ""))
        if names is None:
            return endpoint
        if endpoint[kind] not in names:
            self.refusals.append(_unknown(kind, at + endpoint["instance"], endpoint[kind]))
            return endpoint
        target, local = names[endpoint[kind]]
        return {"instance": target, kind: local}

    def target(self, target: Mapping[str, Any], name: str) -> None:
        """Refuse an authored `{variable}` target whose owner is a path: no id of an authored
        document holds `/` (its schema), so it names a flattened one."""
        if "/" in str(target.get("variable", "")).split("~", 1)[0]:
            self.refusals.append(Coded("specification_target_unknown", {"specification": name}))


def _unavailable(construct: str, foundation: str) -> Coded:
    return Coded("construct_unavailable", {"construct": construct, "foundation": foundation})


def _unknown(kind: str, instance: str, name: str) -> Coded:
    """The refusal of a port or parameter a template instance does not expose."""
    code = "template_port_unknown" if kind == "port" else "parameter_unsupported"
    return Coded(code, {"instance": instance, kind: name})


def _foreign(inner: Mapping[str, Any], outer: Mapping[str, Any], name: str) -> Iterator[Coded]:
    """The refusals of what the template `inner` of instance `name` brings and `outer` lacks."""
    held = _shared(outer)
    for member, entries in _shared(inner).items():
        if any(held[member].get(key) != body for key, body in entries.items()):
            yield _unavailable(f"template_{member}:{name}", _FOUNDATION)
    for namespace in inner.get("sections", {}):
        yield _unavailable(f"section:{namespace}", "F6")


def _shared(document: Mapping[str, Any]) -> dict[str, dict[str, bytes]]:
    """A document's document-wide members, each as entries by key, in canonical bytes."""
    materials = document["materials"]
    return {
        "convention": {"": canonical_json(document["convention"])},
        "component_set": {"": canonical_json(document["component_set"])},
        "materials": {
            "thermal_coordinate": canonical_json(materials["thermal_coordinate"]),
            "phase_order_keys": canonical_json(materials.get("phase_order_keys")),
            **{
                f"definition:{d['id']}": canonical_json(normalise_instance(d))
                for d in materials["definitions"]
            },
        },
        "reaction_sets": {r["id"]: canonical_json(r) for r in document.get("reaction_sets", ())},
        "property_methods": {"": canonical_json(document["property_methods"]["default"])},
    }


def _resolved(value: str, kept: set[str], nested: Mapping[str, _Names]) -> tuple[str, str] | None:
    """`<inner instance>.<name>` as the flattened instance and its name: the longest instance id
    of the template revision that fits (an id and a name may hold dots), an inner template
    instance through what it exposes."""
    for dot in range(len(value) - 1, 0, -1):
        if value[dot] != ".":
            continue
        head, tail = value[:dot], value[dot + 1 :]
        if head in nested:
            return nested[head].get(tail)
        if head in kept and "/" not in head:
            return head, tail
    return None


def _merge(level: _Level, inner: Mapping[str, _Level]) -> None:
    """Put each template's prefixed elements into `level`'s document (module docstring, Order)."""
    document = level.document
    instances: list[Mapping[str, Any]] = []
    for instance in document["instances"]:
        found = inner.get(instance["id"])
        if found is None:
            instances.append(instance)
            continue
        prefix, body = f"{instance['id']}/", found.document
        instances.extend({**i, "id": prefix + i["id"]} for i in body["instances"])
        document["connections"].extend(_connection(c, prefix) for c in body["connections"])
        document["specifications"].extend(
            {**s, "id": prefix + s["id"], "target": _target(s["target"], prefix)}
            for s in body["specifications"]
        )
        document["property_methods"]["overrides"].extend(
            {**o, "instance": prefix + o["instance"]} for o in body["property_methods"]["overrides"]
        )
        level.sources.extend((prefix + path, sha) for path, sha in found.sources)
    document["instances"] = instances


def _connection(connection: Mapping[str, Any], prefix: str) -> dict[str, Any]:
    ends = {end: _endpoint(connection[end], prefix) for end in ("from", "to")}
    return {**connection, "id": prefix + connection["id"], **ends}


def _endpoint(endpoint: Mapping[str, Any], prefix: str) -> dict[str, Any]:
    """A connection end with its instance, specification or probe target prefixed."""
    if "probe" in endpoint:
        return {"probe": _target(endpoint["probe"], prefix)}
    owner = "instance" if "instance" in endpoint else "specification"
    return {**endpoint, owner: prefix + endpoint[owner]}


def _target(target: Mapping[str, Any], prefix: str) -> dict[str, Any]:
    """A target (ADR 0062 D10) with the id it begins with, or names, prefixed."""
    return {k: prefix + v if k in _TARGET_IDS else v for k, v in target.items()}
