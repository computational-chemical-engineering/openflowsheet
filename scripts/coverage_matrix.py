"""F6-WO2, F6-W5b6a (ADR 0065 D16): the coverage matrix, its verdict table and its generated cases.

    python scripts/coverage_matrix.py --write   # writes benchmarks/f6/coverage-matrix.json
    python scripts/coverage_matrix.py --check   # regenerates it in memory and compares

Each prints one summary line, writes every row to the log (`--log`, default
`<tmpdir>/coverage-matrix.log`) and exits 0 only on success.

**Axes** (D16): every registered v2 `unit_model` (payload `manifest_format`
`openflowsheet-unit-manifest-v2`) with `execution.class: native` × every registered
`property_method` × the definitions the unit accepts among D16's two, `nTP-v1` and the template
`mat-v1`: those a `conn:` token of its `requires` (unit-level or a side's) names, both when it
names none (build decision WO2-3). The registry is the built-in one
(`Registry.build(builtin_tables=discovery.builtin_tables())`, E-F1-5's: no installed extension
enters a committed table). Rows are sorted by (unit id, unit version, method id, method version,
definition).

**Verdict** of a triple: D5's per-side admission (`units_v2.admission.admit_sides`) with every
side bound to (method, definition): in 0.6 every side of an instance takes the default method set
(D5). A row holds `admitted` and the refusal `{code, params}`; notices are left out (they move with
evidence and stability, not with admission).

**Cases** (D16; F6-W5b6a): each admitted triple runs its generated case (`case_revision`): the
feed(s) at the state of the method's entry in `benchmarks/f6/coverage-bases.yaml` that the unit's
`coverage.feed` names -> the unit (instance `unit`, its `coverage` parameters and
specifications) -> sink(s), through `run_v2_compiled` under FB-04's policy `F6-compiled-v1`. A
row's `case` holds the outcome's stable members: `status` (the certificate's
`verification_status`, or `refused` with the typed refusal, `error` with the exception, `missing`
with the reason: no `coverage` block, no bases entry, no such state; `no_material_case` for a
unit without a material port, whose `coverage` names no feed, DECISION F6-WO7b-6), the solve
`outcome`, the number of `attempts` and the `failing` check ids. The log adds per case the worst
residual check against its tolerance and the energy check's value and tolerance (E-F6-19); `null`
for a refused triple.

**Classes** (X10G-registration section 2.2; ADR 0065 Amendment 8 (3), proposed): each row is in
one of `CLASSES`, decided by `predict` from declared descriptor facts alone by the first failing
step in admission's order: `built`, `not_meaningful` (the meaningful-pair rule's MP-1 fails),
`limitation` (meaningful, a capability clause unsatisfied; stated in
`benchmarks/f6/coverage-limitations.yaml`), `built_as` (a legacy method whose physics a delegating
v2 method carries; the row names it as `counterpart`), `internal` (a legacy method with no
counterpart, not selectable). The table is `-v3` (rows gained `class` and, for `built_as`,
`counterpart`; `-v2` had gained `case`).

**Check:** the committed table equals the regenerated one; every refusal carries a catalogued
code (D16: "CI fails ... on an untyped refusal"); every admitted case is `VERIFIED` (a missing
bases entry or state is a failure, never a skip; no exception list); every bases state's phase set
re-measured by the method's own TP flash (`measure`) equals the recorded one. The summary line
names each problem, the misses by triple, and the class counts. D2's rule (`coverage` required at
`implemented`) is checked here too (`uncovered`), and X10G.C1-C4 and C7-C9 (`classify`): the row
count, `mat-v1` rows only, one class per row, the rule's predicted verdict equal to admission's,
every `limitation` row stated by exactly one entry and no entry stale, a `built_as` row's
counterpart registered with `conn:mat-v1` and its row present (not that the counterpart row is
built), an `internal` method not selectable; X10G.C10 (`max_components` declared
exactly by the single-record delegating methods), C11 (each bases reaction conserves mass) and
C12 (each component-indexed bases parameter names exactly its components).

**Bases sub-entries** (X10G-registration section 5.3; Amendment 8 (3)): a method entry may carry
`units.<unit id>` with `parameters` (the values of the unit's `{from: bases}` coverage
parameters, Amendment 8 (2); absent, the case is `missing`), optionally its own `components`,
`parameter_sets`, `total_flow` and `states` (used for that unit's case only; its states are
re-measured like the entry's) and `reaction` (`{<component>: [p, q]}`, Amendment 9-8: checked by
C11 and C12 here) with the reaction's `kinetics` for a unit with rates. The case writes a
sub-entry's `reaction` as the generated revision's one
reaction set `REACTION_SET` (one reaction `REACTION`, scope the definition's substream) and the
unit instance's `references: [REACTION_SET]` (Amendment 9-8).
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from collections.abc import Iterable, Iterator, Mapping, Sequence
from fractions import Fraction
from pathlib import Path
from typing import Any, Final

ROOT: Final = Path(__file__).resolve().parent.parent
TABLE: Final = ROOT / "benchmarks" / "f6" / "coverage-matrix.json"
TABLE_FORMAT: Final = "openflowsheet-coverage-matrix-v3"
BASES: Final = ROOT / "benchmarks" / "f6" / "coverage-bases.yaml"
BASES_FORMAT: Final = "openflowsheet-coverage-bases-v1"
LIMITATIONS: Final = ROOT / "benchmarks" / "f6" / "coverage-limitations.yaml"
LIMITATIONS_FORMAT: Final = "openflowsheet-coverage-limitations-v1"
#: An entry's fields that must be non-empty (X10G.C7).
LIMITATION_FIELDS: Final = ("reason", "remedy", "owner", "register")
#: X10G-registration section 2.2's five classes.
CLASSES: Final = ("built", "not_meaningful", "limitation", "built_as", "internal")
#: MP-1 (a): the phases a D16 named feed state needs the method to model (`FLUID` models both).
FEED_PHASES: Final = {
    "liquid": frozenset({"LIQUID"}),
    "vapour": frozenset({"VAPOR"}),
    "two_phase": frozenset({"LIQUID", "VAPOR"}),
    "supercritical": frozenset(),
}
#: The rule's prediction for MP-1 (a), which no admission step refuses yet (X10G section 2.2):
#: such a row always disagrees with admission (X10G.C4).
FEED_PHASE_UNMODELLED: Final = "feed_phase_unmodelled"
#: MP-2's unit-side default: `coverage.min_components` when absent (ADR 0065 Amendment 8 (2)).
MIN_COMPONENTS: Final = 1
#: X10G.C10: ADR 0063 D2's composition rules that admit exactly one record; a delegating method
#: composed by one declares `max_components: 1`, and no other method declares it.
SINGLE_RECORD_RULES: Final = frozenset({"identity", "record"})
#: Amendment 8 (2): a coverage parameter whose value is the method's bases sub-entry's.
FROM_BASES: Final = {"from": "bases"}
#: X10G-registration section 5.3: the members of a bases entry's `units.<unit id>` sub-entry that,
#: where given, replace the entry's own for that unit's case.
UNIT_ENTRY_MEMBERS: Final = ("components", "parameter_sets", "total_flow", "states")
#: X10G.C11's bound on a coverage reaction's |sum nu M| / sum |nu| M.
MASS_TOLERANCE: Final = Fraction(1, 10_000)
#: D16's named feed states.
STATES: Final = ("liquid", "vapour", "two_phase", "supercritical")
#: The case's header (convention, sections, provenance) is FB-04's revision's.
TEMPLATE: Final = ROOT / "benchmarks" / "f5" / "fb04" / "revision.json"
#: The case's names: the unit's instance (which `coverage.specifications` targets name), the one
#: `mat-v1` definition and its one `mixed` substream.
UNIT: Final = "unit"
DEFINITION_ID: Final = "mat"
SUBSTREAM: Final = "mixed"
#: Amendment 9-8: the generated revision's reaction set and its one reaction, from a bases
#: sub-entry's `reaction`.
REACTION_SET: Final = "coverage"
REACTION: Final = "r"
FEED: Final = "std.feed"
SINK: Final = "std.sink"
VERIFIED: Final = "VERIFIED"
#: The case status of a unit without a material port (std.pid; `no_material_case`): its admitted
#: triples carry no material case, and are no miss (DECISION F6-WO7b-6; `is_miss`).
NO_MATERIAL_CASE: Final = "no_material_case"
#: The case status of a unit without a steady mode (std.flash.dynamic; `no_steady_mode`): a coverage
#: case is one steady solve.
NO_STEADY_CASE: Final = "no_steady_case"
#: D16's definition axis: the legacy definition and the material template.
DEFINITIONS: Final = ("nTP-v1", "mat-v1")
NATIVE: Final = "native"


def _v2_native(unit: Any) -> bool:
    from openflowsheet.units_v2.manifest import MANIFEST_FORMAT

    payload = unit.payload
    return bool(
        payload.get("manifest_format") == MANIFEST_FORMAT
        and payload.get("execution", {}).get("class") == NATIVE
    )


def no_material_case(unit: Any) -> bool:
    """Whether the unit has no material port, so no feed and no coverage case (std.pid). Judged on
    the ports, not on `coverage.feed`: a unit with a material port that names no feed is a miss
    (DECISION F6-WO7b-10)."""
    return not any(port.get("kind") == "material" for port in unit.payload.get("ports", ()))


def no_steady_mode(unit: Any) -> bool:
    """Whether the unit runs in time only, so its coverage case, a steady solve, does not exist."""
    return "steady" not in unit.payload.get("modes", ("steady",))


def accepted_definitions(unit: Any) -> tuple[str, ...]:
    """The definitions of `DEFINITIONS` a `conn:` token of the unit's `requires` (unit-level or a
    side's) names; all of them when it names none; the material template alone for a unit without
    a material port (std.pid: no connection definition applies, DECISION F6-WO7b-6)."""
    if no_material_case(unit):
        return ("mat-v1",)
    clauses = [
        *unit.requires,
        *(c for side in unit.payload.get("sides", ()) for c in side["requires"]),
    ]
    named = {
        token.split(":")[1] for clause in clauses for token in clause if token.startswith("conn:")
    }
    found = tuple(name for name in DEFINITIONS if name in named)
    return found if named else DEFINITIONS


def verdict_rows(registry: Any) -> list[dict[str, Any]]:
    """Every (unit, method, definition) verdict on the axes, sorted."""
    from openflowsheet.units_v2.admission import admit_sides, side_ids

    units = [unit for unit in registry.descriptors(("unit_model",)) if _v2_native(unit)]
    methods = registry.descriptors(("property_method",))
    definitions = {
        entry.id: entry
        for entry in registry.descriptors(("connection_definition",))
        if entry.id in DEFINITIONS
    }
    rows = []
    for unit in units:
        for method in methods:
            for name in accepted_definitions(unit):
                definition = definitions[name]
                verdict = admit_sides(unit, {side: (method, definition) for side in side_ids(unit)})
                rows.append(
                    {
                        "unit": unit.id,
                        "unit_version": unit.version,
                        "method": method.id,
                        "method_version": method.version,
                        "definition": name,
                        "admitted": verdict.admitted,
                        "refusal": None
                        if verdict.refusal is None
                        else verdict.refusal.as_document(),
                    }
                )
    return rows


def admitted_cases(registry: Any) -> Iterator[tuple[dict[str, Any], Any, Any]]:
    """The admitted verdict rows that have a coverage case, each with its unit and method: every
    admitted row but those of a unit without a material port (`no_material_case`) or without a
    steady mode (`no_steady_mode`)."""
    units = {(u.id, u.version): u for u in registry.descriptors(("unit_model",))}
    methods = {(m.id, m.version): m for m in registry.descriptors(("property_method",))}
    for row in verdict_rows(registry):
        unit = units[(row["unit"], row["unit_version"])]
        if row["admitted"] and not no_material_case(unit) and not no_steady_mode(unit):
            yield row, unit, methods[(row["method"], row["method_version"])]


def is_miss(row: Mapping[str, Any]) -> bool:
    """`--check`'s miss rule on a table row: admitted, and its case neither VERIFIED nor
    `NO_MATERIAL_CASE` nor `NO_STEADY_CASE`."""
    without = (NO_MATERIAL_CASE, NO_STEADY_CASE)
    return row["admitted"] and row["case"]["status"] not in (VERIFIED, *without)


# -- the classes (X10G-registration sections 2.2, 6, 7) --


def _legacy(method: Any) -> bool:
    return any(token.startswith("legacy:") for token in method.provides)


def _delegate(method: Any) -> Any:
    """The v2 method's factory when it is a `Delegate` (ADR 0063 D2), else `None`."""
    import importlib

    from openflowsheet.methods.compose import Delegate

    factory = method.document.get("implementation", {}).get("factory")
    if _legacy(method) or not factory:
        return None
    built = getattr(importlib.import_module(factory["module"]), factory["attribute"])
    return built if isinstance(built, Delegate) else None


def counterparts(methods: Iterable[Any]) -> dict[str, str]:
    """`built_as`'s M' by legacy method id: the registered method whose factory is a `Delegate`
    (ADR 0063 D2) whose `adapter.provider_id` is the legacy method."""
    found: dict[str, str] = {}
    for method in methods:
        delegate = _delegate(method)
        if delegate is not None:
            found[delegate.adapter.provider_id] = method.id
    return found


def max_components_problems(methods: Iterable[Any]) -> list[str]:
    """X10G.C10: a delegating method whose composition rule is in `SINGLE_RECORD_RULES` declares
    `max_components: 1`; no other method declares it."""
    problems = []
    for method in methods:
        rule = getattr(_delegate(method), "rule", None)
        expected = 1 if rule in SINGLE_RECORD_RULES else None
        declared = method.payload.get("max_components")
        if declared != expected:
            problems.append(
                f"C10 max_components({method.id}): declared {declared}, rule {rule}"
                f" gives {expected}"
            )
    return problems


def predict(
    unit: Any, method: Any, definition: Any, counterpart: Mapping[str, str]
) -> dict[str, Any]:
    """X10G-registration section 2.2: the triple's class and the verdict the rule predicts
    (`admitted`, refusal `code`, `capability`), from declared descriptor facts alone (never
    `admit`), decided by the first failing step in admission's order: step 0, MP-1 (a) and (b)
    (step 0a), MP-2 (step 0b), then steps 1, 2, 3. A unit refused at step 0 has no class (`class`
    `None`)."""
    from openflowsheet.registry.tokens import parse, render, satisfied

    def row(
        cls: str | None, code: str | None = None, capability: str | None = None
    ) -> dict[str, Any]:
        return {"class": cls, "admitted": cls == "built", "code": code, "capability": capability}

    if unit.payload.get("bindable") is False:
        return row(None, "model_unsupported")
    meaningless = _not_meaningful(unit.payload.get("coverage") or {}, method.payload)
    if meaningless is not None:
        return row("not_meaningful", meaningless)
    unresolved = {
        (t.space, t.name)
        for t in map(parse, (*unit.unresolved, *method.unresolved, *definition.unresolved))
    }

    def held(token: str, provisions: Iterable[str]) -> bool:
        return satisfied(token, provisions, lambda t: (t.space, t.name) not in unresolved)

    p_m, p_d = tuple(method.provides), tuple(definition.provides)
    own = f"conn:{definition.id}"
    if not held(own, p_m):  # step 1
        if _legacy(method) and method.id in counterpart:
            return row("built_as", "capability_missing", own)
        if _legacy(method) and method.payload.get("selectable") is False:
            return row("internal", "capability_missing", own)
        return row("limitation", "capability_missing", own)
    clauses = [
        *unit.requires,
        *(clause for side in unit.payload.get("sides", ()) for clause in side["requires"]),
    ]
    for clause in clauses:  # step 2
        if not any(
            held(token, p_d if parse(token).space == "conn" else (*p_m, *p_d)) for token in clause
        ):
            return row("limitation", "capability_missing", render(clause))
    for clause in method.requires:  # step 3
        if not any(held(token, p_d) for token in clause):
            return row("limitation", "capability_missing", render(clause))
    return row("built")


def _not_meaningful(coverage: Mapping[str, Any], payload: Mapping[str, Any]) -> str | None:
    """The meaningful-pair rule (section 2.1) on a unit's `coverage` and a method's payload: the
    refusal code of its first failing clause, MP-1 (a), MP-1 (b) (step 0a), MP-2 (step 0b), or
    `None`."""
    feed = coverage.get("feed")
    phases = payload.get("phase_models")
    if feed in FEED_PHASES and phases is not None:
        modelled = {entry["phase"] for entry in phases}
        if "FLUID" not in modelled and not FEED_PHASES[feed] <= modelled:
            return FEED_PHASE_UNMODELLED  # MP-1 (a)
    if feed == "liquid" and payload.get("liquid_excludes"):
        return "liquid_components_excluded"  # MP-1 (b), step 0a
    bound = payload.get("max_components")
    if bound is not None and coverage.get("min_components", MIN_COMPONENTS) > bound:
        return "too_few_components"  # MP-2, step 0b
    return None


def load_limitations(path: Path = LIMITATIONS) -> list[dict[str, Any]]:
    """The stated limitations (X10G.C7), each `{method, capability, reason, remedy, owner,
    register}` (`[]` when the file is missing: every `limitation` row is then unmatched)."""
    import yaml

    if not path.is_file():
        return []
    document = yaml.safe_load(path.read_text(encoding="utf-8"))
    if document.get("limitations_format") != LIMITATIONS_FORMAT:
        raise ValueError(f"{path}: limitations_format {document.get('limitations_format')!r}")
    return [dict(entry) for entry in document["limitations"]]


def classify(
    registry: Any, rows: list[dict[str, Any]], limitations: Sequence[Mapping[str, Any]]
) -> list[str]:
    """Each row gains `class` (and, for `built_as`, `counterpart`); the problems of X10G.C1-C4 and
    C7-C10, each naming its triple, entry or method (section 7). C5 is `untyped`, C6 the cases'
    misses, C11 and C12 `unit_entry_problems`."""
    from openflowsheet.registry.tokens import satisfied

    units = {(u.id, u.version): u for u in registry.descriptors(("unit_model",))}
    methods = registry.descriptors(("property_method",))
    by_key = {(m.id, m.version): m for m in methods}
    definitions = {d.id: d for d in registry.descriptors(("connection_definition",))}
    counterpart = counterparts(methods)
    problems = []
    expected = sum(
        len(methods) * len(accepted_definitions(unit))
        for unit in units.values()
        if _v2_native(unit)
    )
    if len(rows) != expected:  # C1
        problems.append(f"C1 rows {len(rows)}, expected {expected}")
    keys = {(r["unit"], r["method"], r["definition"]) for r in rows}
    for unit in sorted({r["unit"] for r in rows if r["definition"] != "mat-v1"}):  # C2
        problems.append(f"C2 definition_without_case({unit})")
    for row in rows:
        unit = units[(row["unit"], row["unit_version"])]
        method = by_key[(row["method"], row["method_version"])]
        where = f"{row['unit']}, {row['method']}, {row['definition']}"
        rule = predict(unit, method, definitions[row["definition"]], counterpart)
        row["class"] = rule["class"]
        if rule["class"] is None:  # C3
            problems.append(f"C3 unclassified({where})")
            continue
        verdict = (row["admitted"], (row["refusal"] or {}).get("code"), _capability(row))
        predicted = (rule["admitted"], rule["code"], rule["capability"])
        if verdict != predicted:  # C4
            problems.append(f"C4 disagreement({where}): rule {predicted}, admission {verdict}")
        if rule["class"] == "built_as":  # C8
            twin = counterpart[method.id]
            row["counterpart"] = twin
            if not any(
                m.id == twin and satisfied("conn:mat-v1", m.provides, lambda _: True)
                for m in methods
            ):
                problems.append(f"C8 counterpart({where}): {twin} lacks conn:mat-v1")
            if (row["unit"], twin, row["definition"]) not in keys:
                problems.append(f"C8 counterpart({where}): no row ({row['unit']}, {twin})")
        if rule["class"] == "internal" and (  # C9
            method.payload.get("selectable") is not False or method.id in counterpart
        ):
            problems.append(f"C9 internal({where}): selectable or with a counterpart")
    problems.extend(_limitation_problems(rows, limitations))
    problems.extend(max_components_problems(methods))
    return problems


def _capability(row: Mapping[str, Any]) -> Any:
    """The refusal's `capability` parameter, or `None` (an admitted row, an untyped refusal)."""
    return ((row["refusal"] or {}).get("params") or {}).get("capability")


def _limitation_problems(
    rows: Sequence[Mapping[str, Any]], limitations: Sequence[Mapping[str, Any]]
) -> list[str]:
    """X10G.C7: every `limitation` row matched by exactly one entry (method, capability); every
    entry matches a row; an entry's `LIMITATION_FIELDS` non-empty."""
    problems = []
    for row in rows:
        if row.get("class") != "limitation":
            continue
        capability = _capability(row)
        pair = (row["method"], capability)
        matched = [e for e in limitations if (e.get("method"), e.get("capability")) == pair]
        if len(matched) != 1:
            problems.append(
                f"C7 limitation {row['unit']}, {row['method']}, {row['definition']} ({capability})"
                f" matched by {len(matched)} entries"
            )
    for entry in limitations:
        pair = (entry.get("method"), entry.get("capability"))
        if not any(
            r.get("class") == "limitation" and (r["method"], _capability(r)) == pair for r in rows
        ):
            problems.append(f"C7 stale limitation {pair[0]} ({pair[1]})")
        empty = [name for name in LIMITATION_FIELDS if not str(entry.get(name) or "").strip()]
        if empty:
            problems.append(f"C7 limitation {pair[0]} ({pair[1]}) without {', '.join(empty)}")
    return problems


def class_counts(rows: Iterable[Mapping[str, Any]]) -> dict[str, int]:
    """Rows per class, in `CLASSES`' order (X10G.C13)."""
    found = [row.get("class") for row in rows]
    return {name: found.count(name) for name in CLASSES}


# -- the generated cases (D16; F6-W5b6a) --


def load_bases(path: Path = BASES) -> dict[str, Any]:
    """The bases file's method entries by method id (`{}` when the file is missing: every admitted
    triple then fails as missing)."""
    import yaml

    if not path.is_file():
        return {}
    document = yaml.safe_load(path.read_text(encoding="utf-8"))
    if document.get("bases_format") != BASES_FORMAT:
        raise ValueError(f"{path}: bases_format {document.get('bases_format')!r}")
    return dict(document["methods"])


def unit_entry(entry: Mapping[str, Any], unit_id: str) -> dict[str, Any]:
    """Section 5.3: the bases entry `unit_id`'s case reads, the method entry with its
    `units.<unit id>` sub-entry's `UNIT_ENTRY_MEMBERS` over the entry's own."""
    sub = (entry.get("units") or {}).get(unit_id) or {}
    return {**entry, **{name: sub[name] for name in UNIT_ENTRY_MEMBERS if name in sub}}


def bases_parameters(unit: Any, entry: Mapping[str, Any]) -> tuple[dict[str, Any], list[str]]:
    """The unit's coverage parameters, each `{from: bases}` replaced by the entry's
    `units.<unit id>.parameters.<name>` (Amendment 8 (2)), and the names the entry lacks."""
    given = ((entry.get("units") or {}).get(unit.id) or {}).get("parameters") or {}
    found: dict[str, Any] = {}
    absent = []
    for name, value in unit.payload["coverage"]["parameters"].items():
        if value != FROM_BASES:
            found[name] = value
        elif name in given:
            found[name] = given[name]
        else:
            absent.append(name)
    return found, absent


def _component_map(value: Any) -> bool:
    """A component-indexed value `{<component>: <quantity>}` (W3 section 2.2's `split_top`)."""
    return (
        isinstance(value, Mapping)
        and bool(value)
        and all(isinstance(item, Mapping) for item in value.values())
    )


def _store() -> Any:
    """A fresh stack: an empty in-memory project store over the committed legacy records."""
    from openflowsheet.records.importers.legacy import available_records
    from openflowsheet.records.stack import LegacyStore, StoreStack
    from openflowsheet.records.store import RecordStore

    return StoreStack(RecordStore.in_memory(), LegacyStore(available_records))


def _quantity(kind: str, unit: str, value: float, meaning: str) -> dict[str, Any]:
    from openflowsheet.units import dimension_of

    return {
        "kind": kind,
        "unit": unit,
        "value": value,
        "dimension": list(dimension_of(kind)),
        "meaning": meaning,
        "role": "fixed",
    }


def _instance(name: str, unit: Any, parameters: Mapping[str, Any]) -> dict[str, Any]:
    roles = unit.payload.get("semantic_roles") or ["other"]
    return {
        "id": name,
        "model": {"id": unit.id, "version": unit.version, "artifact_ref": None},
        "semantic_role": roles[0],
        "parameters": dict(parameters),
        "policy": {"fidelity": "nominal", "validity": "declared"},
    }


def _slots(unit: Any, direction: str) -> list[str]:
    """The unit's material ports of `direction`, one entry per connection the case makes: a port
    of multiplicity `many` takes two (DECISION F6-W5b6a-3)."""
    found = []
    for port in unit.payload["ports"]:
        if port["kind"] == "material" and port["direction"] == direction:
            multiplicity = port["multiplicity"]
            found.extend([port["name"]] * (2 if multiplicity == "many" else int(multiplicity)))
    return found


def _state_parameters(state: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "t_spec": _quantity("temperature", "K", float(state["T"]), "coverage feed T"),
        "p_spec": _quantity("pressure", "Pa", float(state["P"]), "coverage feed P"),
    }


def _instantiated(name: str, kind: str, given: Mapping[str, Any], state: Mapping[str, Any]) -> Any:
    """A coverage parameter's quantity. A ratio `{value: r, unit: "1", of: "feed.P"}` is r times the
    pressure of the method's own feed state (ADR 0065 D16; LINE07-X08 round 3, ruling 3)."""
    if "of" in given:
        if given["of"] != "feed.P":
            raise ValueError(f"coverage {name}: unknown ratio base {given['of']!r}")
        return _quantity(kind, "Pa", float(given["value"]) * float(state["P"]), f"coverage {name}")
    return _quantity(kind, given["unit"], float(given["value"]), f"coverage {name}")


def _coverage_value(name: str, kind: str, given: Any, state: Mapping[str, Any]) -> Any:
    """A coverage parameter's instance value: a string as given (a choice, X08 ruling 6; a
    component, W3 `key`), a component map entry by entry, else one quantity (`_instantiated`)."""
    if isinstance(given, str):
        return given
    if _component_map(given):
        return {c: _instantiated(f"{name}[{c}]", kind, q, state) for c, q in given.items()}
    return _instantiated(name, kind, given, state)


def case_revision(unit: Any, method: Any, entry: Mapping[str, Any]) -> dict[str, Any]:
    """D16's case of (unit, method, `mat-v1`): feed(s) at the bases entry's state named by the
    unit's `coverage.feed` -> the unit (instance `unit`, its `coverage` parameters and
    specifications) -> sink(s), as a v2 revision on FB-04's header (DECISION F6-W5b6a-3). The
    entry is the method's; the unit's sub-entry, where it has one, is applied here
    (`unit_entry`, `bases_parameters`), its `reaction` as the revision's reaction set (Amendment
    9-8)."""
    from openflowsheet.registry import default_registry

    coverage = unit.payload["coverage"]
    given, absent = bases_parameters(unit, entry)
    if absent:
        raise ValueError(f"bases entry lacks units.{unit.id}.parameters {absent}")
    entry = unit_entry(entry, unit.id)
    state = entry["states"][coverage["feed"]]
    kinds = {p["name"]: p["quantity_kind"] for p in unit.payload["parameters"]}
    parameters = {
        name: _coverage_value(name, kinds[name], value, state) for name, value in given.items()
    }
    feed_unit = default_registry().resolve("unit_model", FEED)
    sink_unit = default_registry().resolve("unit_model", SINK)
    inlets, outlets = _slots(unit, "inlet"), _slots(unit, "outlet")
    instances, connections, fed = [], [], []
    if not inlets:  # the unit is a feed: its T, P are the state's
        parameters = {**_state_parameters(state), **parameters}
    for index, port in enumerate(inlets, 1):
        instances.append(_instance(f"feed{index}", feed_unit, _state_parameters(state)))
        connections.append(_connection(f"F{index}", (f"feed{index}", "outlet"), (UNIT, port)))
        fed.append(f"F{index}")
    instances.append(_instance(UNIT, unit, parameters))
    own = (entry.get("units") or {}).get(unit.id) or {}
    reaction = own.get("reaction")
    if reaction:
        instances[-1]["references"] = [REACTION_SET]
    for index, port in enumerate(outlets, 1):
        instances.append(_instance(f"sink{index}", sink_unit, {}))
        connections.append(_connection(f"O{index}", (UNIT, port), (f"sink{index}", "inlet")))
        if not inlets:
            fed.append(f"O{index}")
    components = [c["id"] for c in entry["components"]]
    total = float(entry["total_flow"])
    amounts = [
        {
            "id": f"n_{connection}_{c}",
            "target": {"variable": f"{connection}@{SUBSTREAM}~n[{c}]"},
            "kind": "molar_flow",
            "unit": "mol/s",
            "value": total * float(z),
            "tolerance": {"absolute": 1e-9},
            "role": "fixed",
            "provenance": "coverage feed amounts (ADR 0065 D16)",
        }
        for connection in fed
        for c, z in zip(components, state["z"], strict=True)
    ]
    document: dict[str, Any] = json.loads(TEMPLATE.read_text(encoding="utf-8"))
    document.update(
        revision_id=f"coverage-{unit.id}-{method.id}",
        convention=entry["convention"],
        component_set={
            "components": [{"id": c["id"], "record": c["record"]} for c in entry["components"]],
            "parameter_sets": list(entry["parameter_sets"]),
        },
        property_methods={"default": method.id, "overrides": []},
        instances=instances,
        connections=connections,
        specifications=[*amounts, *coverage["specifications"]],
    )
    if reaction:
        stoichiometry = {c: list(pq) for c, pq in reaction.items()}
        document["reaction_sets"] = [
            {
                "id": REACTION_SET,
                "reactions": [
                    {"id": REACTION, "stoichiometry": stoichiometry, "scope": [SUBSTREAM]}
                ],
            }
        ]
        if "kinetics" in own:
            document["reaction_sets"][0]["kinetics"] = own["kinetics"]
    document["materials"]["definitions"] = [
        {
            "id": DEFINITION_ID,
            "template": "mat-v1",
            "thermal_coordinate": document["materials"]["thermal_coordinate"],
            "substreams": [
                {
                    "id": SUBSTREAM,
                    "kind": "mixed",
                    "components": components,
                    "conserved_basis": {"preset": "true"},
                    "grids": [],
                    "attributes": [],
                }
            ],
        }
    ]
    return document


def _connection(name: str, source: tuple[str, str], target: tuple[str, str]) -> dict[str, Any]:
    return {
        "id": name,
        "kind": "material",
        "from": {"instance": source[0], "port": source[1]},
        "to": {"instance": target[0], "port": target[1]},
        "definition": DEFINITION_ID,
    }


def _coded(error: BaseException) -> Any:
    """The typed refusal an exception carries (`coded`, or a `V2RunRefusedError`'s first), or
    `None`."""
    refusals = getattr(error, "refusals", None)
    if refusals:
        return refusals[0]
    return getattr(error, "coded", None)


def run_case(unit: Any, method: Any, bases: Mapping[str, Any]) -> tuple[dict[str, Any], str]:
    """The case of (unit, method) through `run_v2_compiled` under FB-04's policy: its table
    outcome and its log detail (residual, tolerance, energy-check margin; E-F6-19)."""
    from openflowsheet.application.v2_compiled_run import run_v2_compiled
    from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1

    entry = bases.get(method.id)
    coverage = unit.payload.get("coverage")
    if coverage is None:
        return {"status": "missing", "reason": "no coverage block"}, ""
    if no_material_case(unit):
        return {"status": NO_MATERIAL_CASE, "reason": "no material port, no feed"}, ""
    if no_steady_mode(unit):
        return {"status": NO_STEADY_CASE, "reason": "the unit has no steady mode"}, ""
    if "feed" not in coverage:
        return {"status": "missing", "reason": "coverage names no feed"}, ""
    if entry is None:
        return {"status": "missing", "reason": "no bases entry"}, ""
    if coverage["feed"] not in unit_entry(entry, unit.id)["states"]:
        return {"status": "missing", "reason": f"bases entry lacks state {coverage['feed']}"}, ""
    absent = bases_parameters(unit, entry)[1]
    if absent:
        reason = f"bases entry lacks units.{unit.id}.parameters {', '.join(absent)}"
        return {"status": "missing", "reason": reason}, ""
    try:
        found = run_v2_compiled(case_revision(unit, method, entry), _store(), F6_COMPILED_V1)
    except ImportError as error:
        return {"status": "missing", "reason": f"{type(error).__name__}: {error}"}, ""
    except Exception as error:  # noqa: BLE001 - every failure is the case's outcome
        coded = _coded(error)
        if coded is not None:
            return {"status": "refused", "refusal": coded.as_document()}, ""
        return {"status": "error", "error": f"{type(error).__name__}: {error}"}, ""
    certificate = found.certificate.as_document()
    checks = certificate["checks"]
    outcome = {
        "status": certificate["verification_status"],
        "outcome": found.result.outcome,
        "attempts": len(found.result.attempts),
        "failing": sorted(c["id"] for c in checks if c["result"] == "fail"),
    }
    return outcome, _detail(checks)


def _detail(checks: Sequence[Mapping[str, Any]]) -> str:
    """The log's numbers of a run: the residual check with the largest |value|/tolerance and the
    energy check's value and tolerance."""
    ratios = [
        (abs(c["value"]) / c["tolerance"], c)
        for c in checks
        if c["category"] == "residual" and c["tolerance"] and c["value"] is not None
    ]
    parts = []
    if ratios:
        _, worst = max(ratios, key=lambda item: item[0])
        parts.append(f"residual {worst['id']} {worst['value']!r} tolerance {worst['tolerance']!r}")
    for check in checks:
        if check["category"] == "energy_balance" and check["value"] is not None:
            parts.append(
                f"energy {check['id']} {check['value']!r} tolerance {check['tolerance']!r}"
            )
    return "; ".join(parts)


def _material_of(method: Any, entry: Mapping[str, Any]) -> Any:
    """The route's material of `method` over the bases entry's components."""
    from openflowsheet.application import v2_compiled_run as route
    from openflowsheet.material.scales import energy_scales
    from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1
    from openflowsheet.revision_v2 import parse

    document = json.loads(TEMPLATE.read_text(encoding="utf-8"))
    document.update(
        convention=entry["convention"],
        component_set={
            "components": [{"id": c["id"], "record": c["record"]} for c in entry["components"]],
            "parameter_sets": list(entry["parameter_sets"]),
        },
        property_methods={"default": method.id, "overrides": []},
    )
    document["materials"]["definitions"][0]["substreams"][0]["components"] = [
        c["id"] for c in entry["components"]
    ]
    return route._material(  # noqa: SLF001 - the route's own composition
        parse(document), _store(), energy_scales(F6_COMPILED_V1.as_document())
    )


def measure(method: Any, entry: Mapping[str, Any], name: str) -> list[str]:
    """The phase set the method's own TP flash gives the bases state `name` (DECISION
    F6-W5b6a-1): a delegating method's frozen-protocol flash (`LIQUID`, `VAPOR`, or both for
    `TWO_PHASE`), a native method's phase-service flash (its signature's labels)."""
    from openflowsheet.compiled import EvaluationContext
    from openflowsheet.material.model import OutputRequest, PhasePolicy, StateInputs
    from openflowsheet.material.state import StreamState
    from openflowsheet.methods.native import NativeProvider
    from openflowsheet.thermo import FlashRequest

    state = entry["states"][name]
    n = tuple(float(entry["total_flow"]) * float(z) for z in state["z"])
    t, p = float(state["T"]), float(state["P"])
    material = _material_of(method, entry)
    model, provider = material.fresh()
    if not isinstance(provider, NativeProvider):
        # The frozen protocol's context, as `compose` builds it for its own reads (PERF-5b, codex
        # PERF-5-RES): the method's id and the provider's data digest.
        context = EvaluationContext(method.id, provider.describe().data_sha256)
        found = provider.flash(
            FlashRequest(state=StreamState(n=n, temperature=t, pressure=p)), context
        )
        if found.status != "ok":
            return [f"{found.status}: {found.message}"]
        return (
            ["LIQUID", "VAPOR"] if found.phase_signature == "TWO_PHASE" else [found.phase_signature]
        )
    ids = tuple(f"m.n{i}" for i in range(len(n)))
    model.state_point(
        "m",
        StateInputs((ids,), ("m.T", "m.P")),
        (("T", "temperature"), ("P", "pressure")),
        next(iter(material.substreams)),
        PhasePolicy("method", "equilibrium"),
        OutputRequest(mixture=("T",)),
    )
    model.open("m", (*n, t, p))
    return list(model.signature("m") or ())


def table_document(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    return {"table_format": TABLE_FORMAT, "rows": [dict(row) for row in rows]}


def render(document: Mapping[str, Any]) -> str:
    return json.dumps(document, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def untyped(rows: Iterable[Mapping[str, Any]], catalogued: Any) -> list[str]:
    """The rows refused without a catalogued code, as `unit/method/definition: <code>`."""
    found = []
    for row in rows:
        code = None if row["refusal"] is None else row["refusal"]["code"]
        if not row["admitted"] and (code is None or code not in catalogued):
            found.append(f"{row['unit']}/{row['method']}/{row['definition']}: {code}")
    return found


def _builtin_registry() -> Any:
    from openflowsheet.registry import Registry, discovery

    return Registry.build(builtin_tables=discovery.builtin_tables())


def _counts(registry: Any, rows: Sequence[Mapping[str, Any]]) -> str:
    units = sum(1 for unit in registry.descriptors(("unit_model",)) if _v2_native(unit))
    methods = len(registry.descriptors(("property_method",)))
    admitted = [row for row in rows if row["admitted"]]
    verified = sum(1 for row in admitted if row["case"]["status"] == VERIFIED)
    classes = ", ".join(f"{name} {count}" for name, count in class_counts(rows).items())
    return (
        f"{len(rows)} triples ({units} v2 native units x {methods} methods x accepted definitions; "
        f"{len(admitted)} admitted, {verified} cases VERIFIED; {len(rows) - len(admitted)} refused;"
        f" classes {classes})"
    )


def _log(
    path: Path,
    rows: Sequence[Mapping[str, Any]],
    details: Mapping[tuple[str, str, str], str],
    lines: Iterable[str],
) -> None:
    body = []
    for row in rows:
        key = (row["unit"], row["method"], row["definition"])
        head = (
            f"{row['unit']} {row['unit_version']} | {row['method']} {row['method_version']} | "
            f"{row['definition']} | "
        )
        tail = f" | class {row.get('class')}"
        if not row["admitted"]:
            body.append(head + json.dumps(row["refusal"], sort_keys=True) + tail)
            continue
        case = json.dumps(row["case"], sort_keys=True)
        body.append(
            head + f"admitted | case {case}" + (f" | {details[key]}" if details[key] else "") + tail
        )
    path.write_text("\n".join([*body, *lines]) + "\n", encoding="utf-8")


def uncovered(registry: Any) -> list[str]:
    """ADR 0065 D2: the registered v2 `unit_model`s at `status` `implemented` or above without a
    `coverage` block, as `id version` (DECISION F6-W5b6a-5). The registry refuses such a unit
    since ruling LINE07-W5b6a-Q2 (a) (DECISION F6-W5b6b-4), so this finds none in a registry that
    builds; kept as the check's own statement of the rule."""
    from openflowsheet.registry.descriptor import STATUSES
    from openflowsheet.units_v2.manifest import MANIFEST_FORMAT

    floor = STATUSES.index("implemented")
    return [
        f"{unit.id} {unit.version}"
        for unit in registry.descriptors(("unit_model",))
        if unit.payload.get("manifest_format") == MANIFEST_FORMAT
        and STATUSES.index(unit.status) >= floor
        and "coverage" not in unit.payload
    ]


def _bases_problems(registry: Any, bases: Mapping[str, Any]) -> tuple[list[str], list[str]]:
    """Each bases state re-measured (`measure`), a `units.<unit id>` sub-entry's own states on its
    own components (section 5.3): the problems (a phase set that differs from the recorded one, a
    state outside `STATES`, a measurement that raises) and the log lines."""
    problems, lines = [], []
    for method_id, entry in sorted(bases.items()):
        method = registry.resolve("property_method", method_id)
        scopes = [(method_id, entry)] + [
            (f"{method_id} units.{unit_id}", unit_entry(entry, unit_id))
            for unit_id, sub in sorted((entry.get("units") or {}).items())
            if "states" in sub
        ]
        for where, local in scopes:
            for name, state in local["states"].items():
                if name not in STATES:
                    problems.append(f"bases {where}: unknown state {name}")
                    continue
                try:
                    found = measure(method, local, name)
                except Exception as error:  # noqa: BLE001 - a measurement that raises is a problem
                    found = [f"{type(error).__name__}: {error}"]
                lines.append(f"bases {where} {name} T={state['T']!r} P={state['P']!r} -> {found}")
                if found != list(state["phase_set"]):
                    problems.append(
                        f"bases {where} {name}: measured {found}, recorded {state['phase_set']}"
                    )
    return problems, lines


def unit_entry_problems(bases: Mapping[str, Any]) -> tuple[list[str], list[str]]:
    """X10G.C11 and C12 over every `units.<unit id>` sub-entry: its component-indexed parameters
    (a component string, a component map) and its `reaction` name exactly (a map) or only (a
    string, the reaction) the sub-entry's components; each reaction's relative mass imbalance
    |sum nu M| / sum |nu| M (exact, over the records' molar masses) is at most `MASS_TOLERANCE`.
    The problems and one log line per reaction."""
    problems, lines = [], []
    store = None
    for method_id, entry in sorted(bases.items()):
        for unit_id, sub in sorted((entry.get("units") or {}).items()):
            where = f"{method_id} units.{unit_id}"
            components = {c["id"]: c["record"] for c in unit_entry(entry, unit_id)["components"]}
            found = _indexed_problems(where, sub, components)
            problems.extend(found)
            reaction = sub.get("reaction")
            if not reaction or found:
                continue
            store = store or _store()
            try:
                relative = _imbalance(reaction, components, store)
            except (KeyError, TypeError, ValueError, ZeroDivisionError) as error:
                problems.append(f"C11 {where} reaction: {type(error).__name__}: {error}")
                continue
            lines.append(f"reaction {where}: relative mass imbalance {float(relative)!r}")
            if relative > MASS_TOLERANCE:
                problems.append(
                    f"C11 {where} reaction: relative mass imbalance {float(relative)!r}"
                    f" > {float(MASS_TOLERANCE)!r}"
                )
    return problems, lines


def _indexed_problems(
    where: str, sub: Mapping[str, Any], components: Mapping[str, str]
) -> list[str]:
    """X10G.C12 for one sub-entry (`unit_entry_problems`)."""
    problems = []
    for name, value in (sub.get("parameters") or {}).items():
        if isinstance(value, str) and value not in components:
            problems.append(f"C12 {where} {name}: {value} is not a component")
        elif _component_map(value) and set(value) != set(components):
            problems.append(
                f"C12 {where} {name}: names {sorted(value)}, components {sorted(components)}"
            )
    outside = sorted(set(sub.get("reaction") or {}) - set(components))
    if outside:
        problems.append(f"C12 {where} reaction: {outside} are not components")
    return problems


def _imbalance(
    reaction: Mapping[str, Sequence[int]], components: Mapping[str, str], store: Any
) -> Fraction:
    """|sum nu M| / sum |nu| M of `{<component>: [p, q]}` over the components' records, exact."""
    from openflowsheet.records.reactions import exact

    terms = [
        Fraction(p, q) * exact(store.record(components[c])["molar_mass"]["value"], c)
        for c, (p, q) in reaction.items()
    ]
    return abs(sum(terms, Fraction(0))) / sum((abs(t) for t in terms), Fraction(0))


def domain_problems(
    rows: Sequence[Mapping[str, Any]],
    units: Mapping[tuple[str, str], Any],
    methods: Mapping[tuple[str, str], Any],
    bases: Mapping[str, Any],
) -> tuple[list[str], list[str]]:
    """ADR 0065 D16 (LINE07-X08 round 3, ruling 3): every admitted triple's ratio coverage
    parameter (`{value: r, unit: "1", of: "feed.P"}`) puts r times the method's own feed state
    pressure inside the method's `describe().domain["P"]` (bounds inclusive, as `verify.checks`
    compares a state against the domain). The problems, one
    `coverage_parameter_out_of_domain(<unit>, <method>, <parameter>)` per violation, and one log
    line per ratio parameter checked, whether or not the triple constructs. A parameter in a
    pressure unit is a difference and is not checked, nor is a choice parameter (a string). A
    triple without a bases entry has no provider here, and one without its feed state has no
    pressure to judge (the case reports it `missing`); the latter's log line says so."""
    problems, lines = [], []
    for row in rows:
        if not row["admitted"]:
            continue
        unit = units[(row["unit"], row["unit_version"])]
        method = methods[(row["method"], row["method_version"])]
        entry = bases.get(method.id)
        coverage = unit.payload.get("coverage")
        if coverage is None or entry is None or "feed" not in coverage:
            continue  # no case, or `run_case` reports it `missing`
        ratios = {
            name: given
            for name, given in bases_parameters(unit, entry)[0].items()
            if not isinstance(given, str) and "of" in given
        }
        if not ratios:
            continue
        entry = unit_entry(entry, unit.id)
        kinds = {p["name"]: p["quantity_kind"] for p in unit.payload["parameters"]}
        state = entry["states"].get(coverage["feed"])
        for name, given in ratios.items():
            head = f"domain {row['unit']} {row['method']} {name}"
            if state is None:
                lines.append(f"{head}: no feed state {coverage['feed']} (case reports missing)")
                continue
            pascal = _instantiated(name, kinds[name], given, state)["value"]
            low, high = _material_of(method, entry).fresh()[1].describe().domain["P"]
            inside = low <= pascal <= high
            lines.append(
                f"{head}={given['value']!r} x {state['P']!r} = {pascal!r} Pa in [{low!r}, {high!r}]"
                f" -> {'inside' if inside else 'OUTSIDE'}"
            )
            if not inside:
                problems.append(
                    f"coverage_parameter_out_of_domain({row['unit']}, {row['method']}, {name})"
                )
    return problems, lines


def run(
    mode: str,
    log: Path,
    table: Path = TABLE,
    bases_path: Path = BASES,
    limitations_path: Path = LIMITATIONS,
) -> int:
    from openflowsheet.messages.catalogue import CATALOGUE

    registry = _builtin_registry()
    rows = verdict_rows(registry)
    classified = classify(registry, rows, load_limitations(limitations_path))
    bases = load_bases(bases_path)
    units = {(u.id, u.version): u for u in registry.descriptors(("unit_model",))}
    methods = {(m.id, m.version): m for m in registry.descriptors(("property_method",))}
    details: dict[tuple[str, str, str], str] = {}
    misses = []
    for row in rows:
        row["case"] = None
        if row["admitted"]:
            unit = units[(row["unit"], row["unit_version"])]
            method = methods[(row["method"], row["method_version"])]
            row["case"], details[(row["unit"], row["method"], row["definition"])] = run_case(
                unit, method, bases
            )
        if is_miss(row):
            misses.append(f"{row['unit']}@{row['method']}")
    text = render(table_document(rows))
    problems = [*classified, *(f"untyped refusal {item}" for item in untyped(rows, CATALOGUE))]
    problems.extend(f"no coverage block at implemented: {item}" for item in uncovered(registry))
    bases_found, lines = _bases_problems(registry, bases)
    problems.extend(bases_found)
    domain_found, domain_lines = domain_problems(rows, units, methods, bases)
    problems.extend(domain_found)
    lines.extend(domain_lines)
    entry_found, entry_lines = unit_entry_problems(bases)
    problems.extend(entry_found)
    lines.extend(entry_lines)
    if misses:
        problems.append(f"{len(misses)} admitted cases not VERIFIED: {', '.join(misses)}")
    if mode == "write":
        table.parent.mkdir(parents=True, exist_ok=True)
        table.write_text(text, encoding="utf-8", newline="\n")
    elif not table.is_file():
        problems.append(f"{table.relative_to(ROOT)} is missing (run --write)")
    elif table.read_text(encoding="utf-8") != text:
        problems.append(f"{table.relative_to(ROOT)} differs from the regenerated table")
    _log(log, rows, details, [*lines, *problems])
    verdict = "FAIL" if problems else ("written" if mode == "write" else "clean")
    detail = f"; {len(problems)} problems: {' | '.join(problems)}" if problems else ""
    print(f"coverage_matrix --{mode}: {verdict}, {_counts(registry, rows)}{detail}; log {log}")
    return 1 if problems else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--write", action="store_true")
    parser.add_argument(
        "--log", type=Path, default=Path(tempfile.gettempdir()) / "coverage-matrix.log"
    )
    arguments = parser.parse_args(argv)
    return run("write" if arguments.write else "check", arguments.log)


if __name__ == "__main__":
    sys.exit(main())
