"""FIT: what the version 2 formats of today make of a solids, a polymer and an electrolyte document.

Run from the repository root (docs/briefs/FIT.md gives the environment):
`python docs/design/prototypes/fit/fit.py --check` recomputes everything and compares it with the
committed files; `--write` writes them. It reads the schemas and the code of the working tree and
changes neither. `output.json` holds refusals word for word, so a later change of a rule shows.
Every claim of `docs/roadmap/1.0-format-fit.md` marked "run" is a key of `output.json` or an
`expect` below; the script stops when an `expect` no longer holds.
"""

from __future__ import annotations

import copy
import json
import sys
from collections.abc import Callable, Mapping
from dataclasses import replace
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(HERE), str(ROOT / "src"), str(ROOT), str(ROOT / "scripts"), str(ROOT / "tests")]

import documents  # noqa: E402
import registry_builtin  # noqa: E402
from f2.vid_parse import parse_vid  # noqa: E402
from jsonschema import Draft202012Validator  # noqa: E402

from openflowsheet.application import v2_compiled_run, v2_findings  # noqa: E402
from openflowsheet.application.revision_context import revision_context  # noqa: E402
from openflowsheet.application.validation import v2_admission  # noqa: E402
from openflowsheet.material.definitions import definition_sha256  # noqa: E402
from openflowsheet.material.layout import (  # noqa: E402
    AttributeKind,
    MaterialFacts,
    MaterialLayout,
    draft_connection,
)
from openflowsheet.material.phase_id import PhaseId  # noqa: E402
from openflowsheet.material.vid import VariableId  # noqa: E402
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1  # noqa: E402
from openflowsheet.records.identity import identify  # noqa: E402
from openflowsheet.records.importers.legacy import available_records  # noqa: E402
from openflowsheet.records.stack import LegacyStore, StoreStack  # noqa: E402
from openflowsheet.records.store import RecordStore  # noqa: E402
from openflowsheet.registry import default_registry  # noqa: E402
from openflowsheet.registry.descriptor import descriptor_sha256  # noqa: E402
from openflowsheet.revision_v2 import ModelFacts, PortFacts, parse, validate  # noqa: E402
from openflowsheet.revision_v2.validate import state_refusals  # noqa: E402
from openflowsheet.run.solution_state import document_v2  # noqa: E402
from openflowsheet.schema_check import schema_errors  # noqa: E402
from openflowsheet.units_v2.binding import (  # noqa: E402
    record_component_facts,
    unit_field_targets,
    with_record_components,
)

Json = dict[str, Any]
REVISION = "process-revision-v2.schema.json"


def expect(holds: bool, claim: str) -> None:
    if not holds:
        raise SystemExit(f"fit.py: no longer true: {claim}")


def port(direction: str) -> PortFacts:
    return PortFacts("material", direction, frozenset({"mat-v1"}))


#: What X19 and X20 would register: their units' ports and their attribute kinds.
LATER_MODELS = {
    "x19.crystallizer": ModelFacts({"inlet": port("inlet"), "outlet": port("outlet")}, h_mass=True),
    "x19.hydrocyclone": ModelFacts(
        {"inlet": port("inlet"), "overflow": port("outlet"), "underflow": port("outlet")},
        h_mass=True,
    ),
    "x20.polymer_cstr": ModelFacts({"inlet": port("inlet"), "outlet": port("outlet")}, h_mass=True),
}
LATER_KINDS = {
    "psd.amount": AttributeKind("component", True, True, "molar_flow"),
    "psd.number": AttributeKind("substream", False, True, "number_flow"),
    "poly.lambda0": AttributeKind("component", False, False, "molar_flow"),
    "poly.lambda2": AttributeKind("component", False, False, "molar_flow"),
    "poly.segments": AttributeKind("component", True, True, "segment_molar_flow"),
}


def later_context(revision: Any) -> Any:
    """`revision_context` with the attribute kinds of X19 and X20 registered."""
    base = revision_context(revision)
    return replace(base, attribute_kinds={**base.attribute_kinds, **LATER_KINDS})


def texts(found: Any) -> list[str]:
    return [
        f"{c.code}({', '.join(f'{k}={v}' for k, v in sorted(c.params.items()))})" for c in found
    ]


def attempt(call: Callable[[], Any]) -> str:
    """The refusal of `call` in one line, or "admitted"."""
    try:
        call()
    except Exception as error:  # noqa: BLE001  (the prototype reports whatever refuses)
        coded = getattr(error, "refusals", None)
        shown = "; ".join(texts(coded)) if coded else str(error).splitlines()[0][:300]
        return f"{type(error).__name__}: {shown}"
    return "admitted"


def reported(call: Callable[[], Json]) -> Json | str:
    """The answer of `call`, or its refusal in one line."""
    kept: list[Json] = []
    refused = attempt(lambda: kept.append(call()))
    return kept[0] if kept else refused


def without_length(document: Json) -> Json:
    """`document` in the quantity kinds of today: a length or a velocity written `dimensionless`."""
    text = json.dumps(document)
    plain = json.dumps(documents.known("dimensionless", 1e-8))
    velocity = json.dumps(documents.quantity("velocity", 1e-8, "m/s", [1, 0, -1, 0, 0, 0, 0]))
    return json.loads(text.replace(velocity, plain).replace('"length"', '"dimensionless"'))


class Case:
    """One document, its records in a store, and the questions asked of it."""

    def __init__(self, build: Callable[[Mapping[str, str]], Json], store: StoreStack) -> None:
        self.store = store
        outcomes = {n: identify(documents.record(n)) for n in documents.SPECIES}
        refused = {n: texts(o.errors) for n, o in outcomes.items() if o.refused}
        expect(not refused, f"every record is admitted: {refused}")
        self.shas = {n: store.project.add(o.record)[0] for n, o in outcomes.items()}
        self.document = build(self.shas)
        self.today = without_length(self.document)

    def found(self, document: Json, *, later: bool) -> list[str]:
        """F2's errors on `document`, with the component facts of its records: with the registry
        of today, or (`later`) with the units and attribute kinds of X19 and X20."""
        revision = parse(document)
        context = v2_findings.validation_context(revision, default_registry())
        if later:
            kinds = later_context(revision).attribute_kinds
            context = replace(
                context, models={**context.models, **LATER_MODELS}, attribute_kinds=kinds
            )
        context = with_record_components(context, revision, self.store)
        errors, notices = validate(revision, context)
        judged = unit_field_targets(revision, default_registry())  # `admit` judges these
        kept = [
            e
            for e in errors
            if not v2_findings.f4_preview(e) and e.params.get("specification") not in judged
        ]
        return texts([*kept, *notices])

    def layout(self, values: Mapping[str, Mapping[str, float]]) -> tuple[Json, list[str]]:
        """The material layout of `today`, and the ids and the state document of `values`
        (connection, then `<substream>.<index>` or a stream field, to a value)."""
        revision = parse(self.today)
        context = with_record_components(later_context(revision), revision, self.store)
        order = tuple(c["id"] for c in self.today["component_set"]["components"])
        facts = MaterialFacts(order, context.components, context.attribute_kinds)
        template = default_registry().resolve("connection_definition", "mat-v1")
        shas = {
            d["id"]: definition_sha256(
                {k: v for k, v in d.items() if k != "id"},
                template.version,
                template.descriptor_sha256,
            )
            for d in self.today["materials"]["definitions"]
        }
        inputs = revision.connection_inputs(shas)
        drafts = [draft_connection(given, facts) for given in inputs]
        ids = [c.variable_id(slot) for c in drafts for slot in c.slots]
        for vid in ids:
            expect(parse_vid(vid).render() == vid, f"{vid} parses back to itself")
        layout = MaterialLayout.build(inputs, facts, ids)
        vector = [values[v.partition("@")[0].partition("~")[0]].get(v, 0.0) for v in ids]
        known = {v for given in values.values() for v in given}
        expect(known <= set(ids), f"every given value is a variable: {known - set(ids)}")
        state = document_v2(ids, vector, layout, [("drum#flash", "VAPOR+LIQUID")])
        expect(schema_errors("solution-state-v2.schema.json", state) == [], "state document valid")
        refused = [
            r
            for c in layout.connections
            for r in state_refusals(
                revision, context, layout, vector, c.connection, feed=c.connection == "F"
            )
        ]
        expect(not refused, f"the state is admitted: {texts(refused)}")
        masses = {
            c.connection: sum(
                m * vector[c.slots[i].variable_index]
                for s in c.substreams
                for i, m in zip(s.carried, s.molar_masses, strict=True)
            )
            for c in layout.connections
        }
        return {"ids": [c.variable_id(s) for c in drafts[1:2] for s in c.slots]}, masses

    def compiled(self, used: str, *, later: bool) -> str:
        """The compiled route on feed, valve, sink, with the definition `used` of `today`."""
        main = next(d for d in self.today["materials"]["definitions"] if d["id"] == used)
        revision = parse(self.today)
        context = with_record_components(later_context(revision), revision, self.store)
        order = tuple(c["id"] for c in self.today["component_set"]["components"])
        facts = MaterialFacts(order, context.components, context.attribute_kinds)
        given = replace(revision.connection_inputs()[0], connection="A", instance=main)
        draft = draft_connection(
            replace(given, instance={k: v for k, v in main.items() if k != "id"}), facts
        )
        sheet = copy.deepcopy(self.today)
        p_spec = {"p_spec": documents.known("pressure", 9.0e4)}
        sheet["instances"] = [
            documents.instance("feed", "std.feed", "feed", parameters=documents.FEED),
            documents.instance("valve", "std.valve", "valve", parameters=p_spec),
            documents.instance("end", "std.sink", "product_sink"),
        ]
        sheet["connections"] = [
            documents.stream("A", "feed.outlet", "valve.inlet", used),
            documents.stream("B", "valve.outlet", "end.inlet", used),
        ]
        fast = {s["conserved_basis"].get("fast_reactions") for s in main["substreams"]}
        sheet["reaction_sets"] = [r for r in sheet["reaction_sets"] if r["id"] in fast]
        sheet["specifications"] = [
            documents.fixed(draft.variable_id(s), s.quantity_kind, 1.0)
            for s in draft.slots
            if s.substream is not None
        ]
        names = (v2_findings, v2_compiled_run)
        try:
            for module in names:
                module.revision_context = later_context if later else revision_context
            return attempt(lambda: v2_compiled_run.compile_v2(sheet, self.store, F6_COMPILED_V1))
        finally:
            for module in names:
                module.revision_context = revision_context


def solid_values() -> dict[str, dict[str, float]]:
    """A state of the solids sheet that closes: 0.9 mol/s CaCO3, 0.85 as crystals."""
    made, sizes = [0.15, 0.3, 0.3, 0.1], [0.2, 0.6, 0.9, 1.0]
    liquor = {"H2O": 50.9, "CO2": 0.1, "CaOH2": 0.1, "CaCO3": 0.05}

    def slurry(name: str, part: float, share: list[float]) -> dict[str, float]:
        found = {f"{name}@mixed~n[{c}]": part * v for c, v in liquor.items()}
        for k, (amount, kept) in enumerate(zip(made, share, strict=True), 1):
            found[f"{name}@solid~n[CaCO3][{k}]"] = amount * kept
            found[f"{name}@solid~a[psd.number][{k}]"] = 1e9 * amount * kept
        return found

    return {
        "F": {"F@mixed~n[H2O]": 50.0, "F@mixed~n[CO2]": 1.0, "F@mixed~n[CaOH2]": 1.0},
        "S": slurry("S", 1.0, [1.0] * 4),
        "O": slurry("O", 0.9, [1.0 - s for s in sizes]),
        "U": slurry("U", 0.1, sizes),
    }


def polymer_values() -> dict[str, dict[str, float]]:
    """10 mol/s styrene, half of it in chains of 1000 segments with Mw/Mn = 2."""
    chains = 5.0 / 1000.0
    return {
        "F": {"F@mixed~n[STY]": 10.0},
        "P": {
            "P@mixed~n[STY]": 5.0,
            "P@mixed~n[PS]": 5.0,
            "P@mixed~a[poly.lambda0][PS]": chains,
            "P@mixed~a[poly.lambda2][PS]": 2.0 * 5.0 * 5.0 / chains,
        },
    }


def amine_values() -> dict[str, dict[str, float]]:
    feed = {"H2O": 40.0, "CO2": 2.0, "N2": 1.0, "MEA": 5.0}
    gas = {"H2O": 0.03, "CO2": 0.1, "N2": 0.99, "MEA": 0.0}
    return {
        "F": {f"F@mixed~n[{g}]": v for g, v in feed.items()},
        "V": {f"V@mixed~n[{g}]": v for g, v in gas.items()},
        "L": {f"L@mixed~n[{g}]": v - gas[g] for g, v in feed.items()},
    }


def closes(masses: Mapping[str, float], into: str, out: str) -> float:
    """The relative mass defect of the streams `into` against `out`, judged at 4e-15."""
    total = sum(masses[c] for c in into)
    defect = abs(total - sum(masses[c] for c in out)) / total
    expect(defect <= 4e-15, f"mass of {into} equals mass of {out}: {defect}")
    return defect


def identity() -> Json:
    """What an added form in the substream grammar does to the identity of an existing document."""
    grammar = json.loads((ROOT / "schemas" / "connection-definition.schema.json").read_text())
    widened = copy.deepcopy(grammar)
    grid = widened["$defs"]["grid"]
    grid["required"].remove("edges")
    grid["properties"]["classes"] = {"type": "array", "items": {"$ref": "#/$defs/uid"}}
    table = {d["id"]: d for d in registry_builtin.material()}
    before = table["mat-v1"]
    after = copy.deepcopy(before)
    schema = after["payload"]["instance_schema"]
    pointer = schema["pointer"]
    expect(
        schema["sha256"] == registry_builtin.instance_schema_sha256(grammar, pointer),
        "mat-v1's descriptor holds the digest of its grammar",
    )
    schema["sha256"] = registry_builtin.instance_schema_sha256(widened, pointer)
    decanter = json.loads((ROOT / "benchmarks" / "x08" / "revision.json").read_text())
    (used,) = decanter["materials"]["definitions"]
    body = {k: v for k, v in used.items() if k != "id"}
    shas = [definition_sha256(body, "1.0.0", descriptor_sha256(d)) for d in (before, after)]
    expect(shas[0] != shas[1], "an added grammar form moves the definition SHA of old documents")
    return {"x08_sheet_today": shas[0][:16], "x08_sheet_after_one_added_form": shas[1][:16]}


def results() -> Json:
    """The result formats against values that a solids or polymer run has."""
    table = json.loads((ROOT / "schemas" / "stream-table.schema.json").read_text())
    ledger = json.loads((ROOT / "schemas" / "balance-ledger.schema.json").read_text())

    def refused(schema: Any, value: Any) -> str:
        errors = [e.message for e in Draft202012Validator(schema).iter_errors(value)]
        return errors[0][:200] if errors else "admitted"

    sub = table["$defs"]["substream"]["properties"]
    component = table["properties"]["components"]["items"]
    balance = ledger["properties"]["balances"]["items"]["properties"]
    calcite = PhaseId("SOLID", "CaCO3,calcite", 1)
    phase = {"family": calcite.family, "qualifier": calcite.qualifier, "ordinal": 1}
    langmuir = {"family": "SOLID", "qualifier": "model=langmuir-co2", "ordinal": 1}
    return {
        "stream_table.substream.n_total=null": refused(sub["n_total"], None),
        "stream_table.substream.n=[mol, null]": refused(sub["n"], [1.0, None]),
        "stream_table.component.molar_mass=null": refused(
            component, {"id": "C", "molar_mass": None}
        ),
        "stream_table.phase_id SOLID(CaCO3,calcite)": refused(table["$defs"]["phase_id"], phase),
        "stream_table.phase_id SOLID(model=langmuir-co2)": refused(
            table["$defs"]["phase_id"], langmuir
        ),
        "stream_table.substream.kind=solid": refused(sub["kind"], "solid"),
        "balance_ledger.holdup_kind=attribute": refused(balance["holdup_kind"], "attribute"),
    }


def silent(solid: Case, amine: Case) -> Json:
    """Documents that are admitted today although a later package could read them two ways."""
    found: Json = {}
    found["reaction on a component of two substreams of its scope"] = solid.found(
        solid.today, later=True
    )
    mixed = copy.deepcopy(amine.today)
    (groups,) = [
        s["conserved_basis"]["groups"]
        for d in mixed["materials"]["definitions"]
        for s in d["substreams"]
    ]
    for group in groups:  # an equally valid basis: the row CO2 becomes CO2 + MEA
        if group["id"] == "CO2":
            group["content"] = {"CO2": 1, "MEACOO": 2, "HCO3": 1, "MEA": 1, "MEAH": 1}
    found["group named CO2 that counts CO2 and MEA"] = amine.found(mixed, later=True)
    gas = copy.deepcopy(amine.today)
    gas["materials"]["definitions"].append(
        documents.definition("gas", documents.substream("mixed", ["H2O", "CO2", "N2"]))
    )
    found["two definitions, one substream id, other components"] = amine.found(gas, later=True)
    for name, errors in found.items():
        expect(errors == [], f"admitted without a word: {name}: {errors}")
    return found


def grammar(solid: Case, poly: Case) -> Json:
    """Forms that X18 to X20 want and the grammar of today has not."""

    def first(document: Json) -> str:
        errors = schema_errors(REVISION, document)
        return errors[0][:260] if errors else "admitted"

    def edit(case: Case, change: Callable[[Json], None]) -> str:
        document = copy.deepcopy(case.today)
        change(document)
        return first(document)

    def named(document: Json) -> None:
        sub = document["materials"]["definitions"][0]["substreams"][0]
        sub["grids"] = [{"id": "types", "classes": ["S", "AN"]}]
        sub["attributes"].append(documents.attribute("poly.segments", ["PS"], "types"))

    def placed(document: Json) -> None:
        (reaction,) = document["reaction_sets"][0]["reactions"]
        reaction["stoichiometry"]["CaCO3@solid"] = reaction["stoichiometry"].pop("CaCO3")

    def size(document: Json) -> None:
        target = {"derived": "psd.d50", "version": "1.0.0", "stream": "U", "substream": "solid"}
        document["specifications"][0]["target"] = target

    def bare(document: Json) -> None:
        size(document)
        del document["specifications"][0]["target"]["substream"]

    def method_set(document: Json) -> None:
        sets = {"mixed": "cubic.pr-v1", "solid": "x19.solid-v1"}
        document["property_methods"]["default"] = sets

    def point_attribute() -> None:
        liquid = PhaseId("LIQUID", None, 1)
        VariableId(("K",), "a", ("poly.lambda0", "PS"), None, "flash", liquid)

    return {
        "named classes (segment types) in place of edges": edit(poly, named),
        "stoichiometry key CaCO3@solid": edit(solid, placed),
        "derived target with a substream": edit(solid, size),
        "derived target without a substream": edit(solid, bare),
        "method set per substream": edit(solid, method_set),
        "lambda0 of one phase at a state point": attempt(point_attribute),
    }


def copolymer(poly: Case) -> Json:
    """Two segment types as two classes of a numeric grid: the layout gives both one mass."""
    document = copy.deepcopy(poly.today)
    sub = document["materials"]["definitions"][0]["substreams"][0]
    sub["grids"] = [{"id": "t", "quantity_kind": "dimensionless", "edges": [0.5, 1.5, 2.5]}]
    sub["attributes"] = [documents.attribute("poly.segments", ["PS"], "t")]
    revision = parse(document)
    context = with_record_components(later_context(revision), revision, poly.store)
    facts = MaterialFacts(("STY", "PS"), context.components, context.attribute_kinds)
    (layout,) = draft_connection(revision.connection_inputs()[1], facts).substreams
    expect(len(set(layout.molar_masses[1:])) == 1, "both segment types get one molar mass")
    return {"molar_masses": list(layout.molar_masses)}


def own_ids(solid: Case) -> Json:
    """What fits without a new form: crystals under an id of their own (one record, two ids), and
    a kg-basis component in a nonconventional substream."""
    document = copy.deepcopy(solid.today)
    entries = document["component_set"]["components"]
    entries.append({"id": "CaCO3_s", "record": solid.shas["CaCO3"]})
    crystals = document["materials"]["definitions"][1]["substreams"][1]
    crystals["components"] = ["CaCO3_s"]
    crystals["attributes"][0]["components"] = ["CaCO3_s"]
    (reaction,) = document["reaction_sets"][0]["reactions"]
    reaction["stoichiometry"]["CaCO3_s"] = reaction["stoichiometry"].pop("CaCO3")
    found = solid.found(document, later=True)
    expect(found == [], "one record under two ids, the crystals with their own")
    entries.append({"id": "COAL", "record": solid.shas["COAL"]})
    coal = documents.substream("coal", ["COAL"])
    document["materials"]["definitions"][1]["substreams"].append(coal)
    expect(solid.found(document, later=True) == [], "a kg-basis component in a substream")
    revision = parse(document)
    context = with_record_components(later_context(revision), revision, solid.store)
    order = tuple(entry["id"] for entry in entries)
    facts = MaterialFacts(order, context.components, context.attribute_kinds)
    slurry = draft_connection(revision.connection_inputs()[1], facts)
    last = slurry.substreams[-1]
    slot = slurry.slots[last.carried[0]]
    expect((slot.quantity_kind, last.molar_masses) == ("mass_flow", (1.0,)), "coal in kg/s, M = 1")
    return {"validate": found, "coal": [slurry.variable_id(slot), slot.quantity_kind]}


def public_route(store: StoreStack) -> Json:
    """Two sheets of components that a method composes today (the X08 records, feed-valve-sink):
    with a second, solid substream; and with an attribute of a registered kind."""
    decanter = json.loads((ROOT / "benchmarks" / "x08" / "revision.json").read_text())

    def sheet(extra: Json | None, attributes: list[Json], groups: Json | None = None) -> Json:
        found = copy.deepcopy(decanter)
        if groups:  # components in the order of the group ids, as the layout sorts groups
            found["component_set"]["components"].sort(key=lambda entry: entry["id"])
            only = found["materials"]["definitions"][0]["substreams"][0]
            only["components"] = ["H", "W"]
            only["conserved_basis"] = groups
        main = found["materials"]["definitions"][0]
        main["substreams"][0]["attributes"] = attributes
        main["substreams"] += [extra] if extra else []
        p_spec = {"p_spec": documents.known("pressure", 9.0e4)}
        found["instances"] = [
            documents.instance("feed", "std.feed", "feed", parameters=documents.FEED),
            documents.instance("valve", "std.valve", "valve", parameters=p_spec),
            documents.instance("end", "std.sink", "product_sink"),
        ]
        found["connections"] = [
            documents.stream("A", "feed.outlet", "valve.inlet", "sheet"),
            documents.stream("B", "valve.outlet", "end.inlet", "sheet"),
        ]
        targets = {"A@mixed~n[W]": 40.0, "A@mixed~n[H]": 60.0}
        targets |= {"A@solid~n[HO]": 1.0} if extra else {}
        targets |= {f"A@mixed~a[{a['kind']}][W]": 1.0 for a in attributes}
        found["specifications"] = [documents.fixed(t, "molar_flow", v) for t, v in targets.items()]
        return found

    def asked(document: Json) -> Json:
        admission = v2_admission(parse(document), store)

        def compiled() -> Json:
            problem = v2_compiled_run.compile_v2(document, store, F6_COMPILED_V1).problem
            spec = problem.compiled.spec
            return {"variables": len(spec.variable_ids), "rows": len(spec.equation_ids)}

        def solved() -> Json:
            run = v2_compiled_run.run_v2_compiled(document, store, F6_COMPILED_V1)
            status = run.certificate.verification_status if run.certificate else None
            return {"outcome": run.result.outcome, "certificate": status, "state": run.state()}

        return {
            "admission": [admission.outcome, *texts(admission.refusals)],
            "compile": reported(compiled),
            "run": reported(solved),
        }

    found = {
        "one substream": asked(sheet(None, [])),
        "a second, solid substream": asked(sheet(documents.substream("solid", ["HO"]), [])),
    }
    basis = {"preset": "apparent", "species": ["H", "W"], "fast_reactions": None}
    plain = [{"id": "H", "content": {"H": 1}}, {"id": "W", "content": {"W": 1}}]
    lumped = [{"id": "H", "content": {"H": 1, "W": 1}}, {"id": "W", "content": {"W": 1}}]
    for name, groups in (("each its component", plain), ("H counts H and W", lumped)):
        found[f"a group basis, {name}"] = asked(sheet(None, [], {**basis, "groups": groups}))
    # Group H = H + W and group W = W, so b = (60, 40) means n = (20, 40): the right mass flow is
    # m = 20 M_H + 40 M_W. The run divides the enthalpy of n = (60, 40) by it, so its h is the
    # plain one times (60 M_H + 40 M_W) / m. Judged at 1e-12: 1e4 above rounding, 1e-12 of the gap.
    kept = {c["id"]: store.record(c["record"]) for c in decanter["component_set"]["components"]}
    m_h, m_w = (record_component_facts(c, kept[c]).molar_mass or 0.0 for c in ("H", "W"))
    h_plain, h_lumped = (
        found[f"a group basis, {n}"]["run"]["state"]["A~h"]
        for n in ("each its component", "H counts H and W")
    )
    factor = (60.0 * m_h + 40.0 * m_w) / (20.0 * m_h + 40.0 * m_w)
    expect(factor > 2.4, "the two readings differ by more than a factor 2.4")
    expect(
        abs(h_lumped / (h_plain * factor) - 1.0) < 1e-12,
        "a group amount goes to the method as the amount of the component of that name",
    )
    try:
        for module in (v2_findings, v2_compiled_run):
            module.revision_context = later_context
        moment = [documents.attribute("poly.lambda0", ["W"], None)]
        found["an attribute of a registered kind"] = asked(sheet(None, moment))
    finally:
        for module in (v2_findings, v2_compiled_run):
            module.revision_context = revision_context
    return found


def build() -> dict[str, Any]:
    store = StoreStack(RecordStore.in_memory(), LegacyStore(available_records))
    solid, poly, amine = (
        Case(b, store) for b in (documents.solids, documents.polymer, documents.electrolyte)
    )
    records = {name: documents.record(name) for name in documents.SPECIES}
    output: Json = {"records": {}, "documents": {}}
    for name, record in records.items():
        output["records"][name] = schema_errors("record-v2.schema.json", record)
    states = {"solids": solid_values(), "polymer": polymer_values(), "electrolyte": amine_values()}
    sides = {"solids": ["F S", "S OU"], "polymer": ["F P"], "electrolyte": ["F VL"]}
    main = {"solids": "slurry", "polymer": "melt", "electrolyte": "amine"}
    for name, case in (("solids", solid), ("polymer", poly), ("electrolyte", amine)):
        ids, masses = case.layout(states[name])
        for pair in sides[name]:
            closes(masses, *pair.split())
        output["documents"][name] = {
            "schema, as written": schema_errors(REVISION, case.document),
            "schema, in the quantity kinds of today": schema_errors(REVISION, case.today),
            "validate, registry of today": case.found(case.today, later=False),
            "validate, units and kinds of X19 and X20 registered": case.found(
                case.today, later=True
            ),
            "variables of the second connection": ids["ids"],
            "mass flows, kg/s": {c: round(m, 12) for c, m in masses.items()},
            "compile feed-valve-sink, registry of today": case.compiled(main[name], later=False),
            "compile feed-valve-sink, kinds registered": case.compiled(main[name], later=True),
        }
    output["grammar"] = grammar(solid, poly)
    output["copolymer as two classes of a numeric grid"] = copolymer(poly)
    output["crystals and coal under ids of their own"] = own_ids(solid)
    output["admitted today, two readings later"] = silent(solid, amine)
    output["public route, the records of X08"] = public_route(store)
    output["results"] = results()
    output["identity"] = identity()
    return {
        "records.json": records,
        "solids.json": solid.document,
        "polymer.json": poly.document,
        "electrolyte.json": amine.document,
        "output.json": output,
    }


def main() -> int:
    texts_ = {
        name: json.dumps(value, indent=1, ensure_ascii=False) + "\n"
        for name, value in build().items()
    }
    if "--write" in sys.argv[1:]:
        for name, text in texts_.items():
            (HERE / name).write_text(text, encoding="utf-8")
        print(f"fit.py: {len(texts_)} files written")
        return 0
    stale = [n for n, t in texts_.items() if (HERE / n).read_text(encoding="utf-8") != t]
    print(f"fit.py: {'stale: ' + ', '.join(stale) if stale else 'every file as committed'}")
    return 1 if stale else 0


if __name__ == "__main__":
    raise SystemExit(main())
