"""F7-WO5 group 3: the binder of a dynamic document (note F7-refresh 3.7; ADR 0066 A-3b)."""

from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
from dataclasses import replace
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent))

from document_support import (  # type: ignore[import-not-found]  # noqa: E402
    REVISION,
    ROOT,
    SCENARIO,
    bound,
    changed,
    loaded,
    open_points,
    stack,
)

from openflowsheet.application import v2_compiled_run as route  # noqa: E402
from openflowsheet.application.v2_dynamic_units import with_manifest_forms  # noqa: E402
from openflowsheet.application.v2_scenario import DynamicRefusedError  # noqa: E402
from openflowsheet.canonical import constants_sha256, document_sha256  # noqa: E402
from openflowsheet.compile import casadi_backend  # noqa: E402
from openflowsheet.compiled import EvaluationContext  # noqa: E402
from openflowsheet.dynamic.functional import FunctionalProblem  # noqa: E402
from openflowsheet.dynamic.opening import OpeningRefusedError, open_run  # noqa: E402
from openflowsheet.material.point_eval import evaluate_state  # noqa: E402
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1  # noqa: E402
from openflowsheet.orchestrator.dynamic_policy import F7_DYNAMIC_V1  # noqa: E402
from openflowsheet.registry import Registry, discovery  # noqa: E402
from openflowsheet.std import flash_dynamic, pid_dynamic  # noqa: E402
from openflowsheet.units_v2.holdups import unavailable  # noqa: E402
from openflowsheet.units_v2.types import (  # noqa: E402
    ContributionV2,
    DiscreteState,
    EventAction,
    HoldupDecl,
)

HELD = ("drum@mixed#cv~N[H2O]", "drum#cv~U", "lic~r[i]")
REFUSALS = loaded("dynamic-refusals.json")
#: The program `timer`, one output `clock`, that the refusals' events name.
PROGRAMS = {"timer": REFUSALS["program"]}
IDENTITY = """
import hashlib, json, sys
sys.path.insert(0, "tests/f7")
from document_support import REVISION, SCENARIO, bound
from openflowsheet.canonical import canonical_json, document_sha256
from openflowsheet.revision_v2 import content_hash
b = bound()
meta = b.problem.backend.metadata
print(json.dumps([content_hash(REVISION), document_sha256(SCENARIO), meta.model_version,
    meta.constants_sha256, b.data_lock_sha256, repr(b.spec.differential_map),
    hashlib.sha256(canonical_json(b.policy.as_document())).hexdigest()]))
"""


def _boiling(pressure: float) -> float:
    """The boiling temperature of water at `pressure`, by the example's method."""
    model = bound().problem.model
    (key,) = {p.composition.key for p in model._points.values()}
    provider = model.composition(key).provider
    context = EvaluationContext("m@" + "0" * 64, "0" * 64)
    low = provider.describe().domain["T"][0]
    found = evaluate_state(provider, "VAPOR", (1.0,), low, pressure, ("Tsat",), context)
    return float(found.values["Tsat"])


def test_the_example_binds() -> None:
    assert SCENARIO["record"] == "every_step"  # so that the first run can be `VERIFIED`
    found = bound(scenario={**SCENARIO, "record": {"interval_s": 10.0}})
    spec, problem = found.spec, found.problem
    assert tuple(pair.column for pair in spec.differential_map) == HELD
    assert len(problem.variable_ids) == len(problem.row_ids) == 21
    assert problem.timed == ("n_feed~p",)
    assert problem.values == {"n_feed~p": 100.0}
    assert spec.initial_condition.kind == "steady_at_t0"
    assert (spec.horizon.t0, spec.horizon.t_end, spec.horizon.interval) == (0.0, 1800.0, 10.0)
    assert [v.volume for v in spec.holdups["drum"]] == ["drum~p[volume]"]
    assert problem.model.entering
    assert found.notices == ()


def test_its_identities_are_the_same_in_two_processes() -> None:
    def identity(seed: str) -> str:
        environment = {**os.environ, "PYTHONHASHSEED": seed}
        done = subprocess.run(
            [sys.executable, "-c", IDENTITY],
            cwd=ROOT,
            env=environment,
            capture_output=True,
            text=True,
            check=True,
        )
        return done.stdout

    first = identity("1")
    assert len(json.loads(first)) == 7
    assert identity("2") == first


@pytest.mark.parametrize("case", REFUSALS["cases"], ids=lambda case: case["name"])
def test_each_refusal_has_its_code_and_pointer(case: dict[str, Any]) -> None:
    revision = changed(REVISION, case["revision"])
    scenario = changed({**SCENARIO, "programs": PROGRAMS}, case["scenario"])
    if case["code"] == "fill_undetermined":
        scenario = {**scenario, "initial_condition": _fill(_boiling(1.0e6), 1.0e6)}
    with pytest.raises(DynamicRefusedError) as refused:
        bound(revision, scenario)
    (found,) = refused.value.refusals
    assert (found.coded.code, found.document, found.pointer) == (
        case["code"],
        case["document"],
        case["pointer"],
    )
    assert case["params"].items() <= found.coded.params.items()


def test_the_revision_in_a_steady_run(monkeypatch: pytest.MonkeyPatch) -> None:
    """`mode_unsupported(steady, <instance>)`, before anything is compiled."""
    monkeypatch.setattr(route, "compile_units", lambda *a, **k: pytest.fail("compiled"))
    with pytest.raises(route.V2RunRefusedError) as refused:
        route.compile_v2(REVISION, stack(), F6_COMPILED_V1)
    assert [(c.code, dict(c.params)) for c in refused.value.refusals] == [
        ("mode_unsupported", {"mode": "steady", "instance": name}) for name in ("drum", "lic")
    ]


# -- a steady revision studied in time -------------------------------------------------------------

DRUM = REVISION["instances"][1]
PRESSURE_DROP = {**DRUM["parameters"]["dp_nominal"], "value": 0.0}
#: The example's flowsheet with the steady flash: no controller, no probe.
STEADY = changed(
    {
        **REVISION,
        "instances": [i for i in REVISION["instances"] if i["id"] != "lic"],
        "connections": [c for c in REVISION["connections"] if c["kind"] == "material"],
    },
    [
        ("/instances/1/model/id", "std.flash"),
        ("/instances/1/parameters", {"pressure_drop": PRESSURE_DROP}),
    ],
)


#: A quantity of another kind than the drum's `volume` (FINDING LINE08-KIND).
WRONG_KIND: Final = {**DRUM["parameters"]["volume"], "kind": "temperature", "unit": "K"} | {
    "dimension": [0, 0, 0, 1, 0, 0, 0]
}


def _variant(**members: Any) -> dict[str, Any]:
    given = {"variant_parameters": {"drum": DRUM["parameters"]}, **members}
    return {**SCENARIO, **given}


def test_a_steady_revision_takes_the_variant() -> None:
    for variants in ({}, {"drum": "std.flash.dynamic"}):
        found = bound(STEADY, _variant(variants=variants))
        assert [(c.code, dict(c.params)) for c in found.notices] == [
            ("variant_parameter_unused", {"instance": "drum", "parameter": "pressure_drop"})
        ]
        drum = found.revision.document["instances"][1]
        assert drum["model"]["id"] == "std.flash.dynamic"
        assert drum["parameters"] == DRUM["parameters"]


@pytest.mark.parametrize(
    ("members", "code", "pointer"),
    [
        ({"variant_parameters": {}}, "parameter_missing", "/instances/1/parameters"),
        (
            {"variant_parameters": {"drum": {**DRUM["parameters"], "area": "a"}}},
            "parameter_unknown",
            "/variant_parameters/drum/area",
        ),
        (
            {"variant_parameters": {"drum": {**DRUM["parameters"], "pressure_drop": "a"}}},
            "parameter_unknown",
            "/variant_parameters/drum/pressure_drop",
        ),
        ({"variants": {"drum": "std.valve"}}, "mode_unsupported", "/variants/drum"),
        (
            {"variant_parameters": {"drum": {**DRUM["parameters"], "volume": WRONG_KIND}}},
            "parameter_quantity_invalid",
            "/variant_parameters/drum/volume",
        ),
        (
            {"variant_parameters": {}, "quasi_steady": ["drum"]},
            "mode_unsupported",
            "/instances",
        ),
    ],
)
def test_the_variants_refusals(members: dict[str, Any], code: str, pointer: str) -> None:
    with pytest.raises(DynamicRefusedError) as refused:
        bound(STEADY, _variant(**members))
    assert {(r.coded.code, r.pointer) for r in refused.value.refusals} == {(code, pointer)}


def test_two_variants_need_a_choice() -> None:
    tables = discovery.builtin_tables()
    tables["std"] = [*tables["std"], {**flash_dynamic.DESCRIPTOR, "id": "std.flash.rigid"}]
    registry = Registry.build(builtin_tables=tables, packages=[])
    assert registry.quarantined == ()
    with pytest.raises(DynamicRefusedError) as refused:
        bound(STEADY, _variant(), registry=registry)
    (found,) = refused.value.refusals
    assert (found.coded.code, found.pointer) == ("dynamic_variant_ambiguous", "/variants")
    chosen = _variant(variants={"drum": "std.flash.dynamic"})
    assert bound(STEADY, chosen, registry=registry).spec.holdups.keys() == {"drum"}


# -- a start that is given -------------------------------------------------------------------------


def _fill(temperature: float, pressure: float) -> dict[str, Any]:
    contents = {"T": temperature, "P": pressure, "composition": {"H2O": 2.0}}
    return {"kind": "specified", "fills": [{"instance": "drum", "cv": "cv", **contents}]}


def _filled(temperature: float, pressure: float) -> dict[str, Any]:
    return _variant(initial_condition=_fill(temperature, pressure))


def test_a_fill_fills_the_volume() -> None:
    """2 m3 of water at 400 K and 1 MPa: 937.9 kg/m3 (IAPWS-95), so 1.0412e5 mol."""
    found = bound(STEADY, _filled(400.0, 1.0e6))
    amount, energy = (found.spec.initial_condition.values[v] for v in HELD[:2])
    assert amount == pytest.approx(1.0412e5, rel=1e-4)
    problem, guess = found.problem, found.guess
    assert guess["drum~x[p]"] == 1.0e6
    inputs = (amount, guess["drum~x[h]"], guess["drum~x[p]"])
    problem.model.open("drum#contents", inputs)
    at = problem.model.evaluate("drum#contents", inputs)
    ((n,),) = at.phase_amounts
    assert n * at.phase_volumes[0] == pytest.approx(2.0, rel=1e-9)
    assert n * at.phase_enthalpies[0] - 2.0 * 1.0e6 == pytest.approx(energy, rel=1e-9)


# -- the twin --------------------------------------------------------------------------------------


def test_the_twin_is_the_pinned_problem_and_compiles_once(monkeypatch: pytest.MonkeyPatch) -> None:
    times = [60.0, 120.0, 180.0, 240.0]
    trajectory = {
        "kind": "piecewise_constant",
        "times": times,
        "values": [100.0, 120.0, 90.0, 95.0, 100.0],
    }
    scenario = changed(_filled(400.0, 1.0e6), [("/inputs/0/trajectory", trajectory)])
    found = bound(STEADY, scenario)
    problem = found.problem
    held = found.spec.initial_condition.values
    by_kind = {
        "temperature": 420.0,
        "molar_flow": 50.0,
        "specific_enthalpy": found.guess["drum~x[h]"] + 1.2e6,  # both phases at 1 MPa
        "pressure": found.guess["drum~x[p]"],
    }
    x = np.array(
        [
            held.get(vid, by_kind.get(problem.topology.kinds[vid], 0.5))
            for vid in problem.variable_ids
        ]
    )
    open_points(problem, x)

    pinned = problem.backend.residual(x, problem.context)
    assert pinned.values is not None
    twin = problem._declared_residual(x)
    assert [v.hex() for v in twin] == [v.hex() for v in pinned.values]
    assert problem._csc(x).data == problem.backend.jacobian(x, problem.context).data

    made: list[str] = []
    for name in ("CasadiCompiledProblem", "ParametricTwin"):
        monkeypatch.setattr(casadi_backend, name, lambda *a, _n=name: made.append(_n))
    row = problem.row_ids.index("n_feed#spec")
    seen, constants, versions = [], [], set()
    (given,) = found.spec.time_inputs
    for segment, t in enumerate((0.0, *times)):
        problem.set_values({given.target: given.value(segment, t)})
        seen.append(x[problem.variable_ids.index("I@mixed~n[H2O]")] - problem.residual(x)[row])
        constants.append(constants_sha256(problem.parameters, found.spec.problem.parameter_ids))
        versions.add(problem.backend.metadata.model_version)
    assert seen == pytest.approx(trajectory["values"], rel=1e-12)
    # E-F7-11: another digest per segment, the same for the same value, and one model version
    assert len(set(constants)) == 4 and constants[0] == constants[4]
    assert len(versions) == 1
    assert made == []


# -- events ----------------------------------------------------------------------------------------

EVENT = {
    "id": "trip",
    "function": {"program": "timer", "output": "clock"},
    "direction": "rising",
    "priority": 1,
    "actions": [{"set": {"specification": "q_drum"}, "value": 0.0}],
}
_OPENING = {"instance": "drum", "parameter": "vapor_opening"}
WITH_EVENT = {**SCENARIO, "events": [EVENT], "programs": PROGRAMS}


def test_an_event_is_bound_and_leaves_the_problem_alone() -> None:
    """E-F7-13, on the document."""
    without, found = bound(), bound(scenario=WITH_EVENT)
    (event,) = found.spec.events
    assert (event.id, event.priority) == ("trip", 1)
    assert event.actions == (EventAction("set", "q_drum~p", 0.0),)
    assert [output.id for output in found.spec.functionals] == [event.function]
    assert event.function == f"{document_sha256(REFUSALS['program'])}:clock"
    assert set(found.problem.timed) == {"n_feed~p", "q_drum~p"}
    before, after = (b.problem.backend.metadata for b in (without, found))
    assert after.model_version == before.model_version
    assert after.constants_sha256 == before.constants_sha256


@pytest.mark.parametrize(
    ("target", "name"),
    [
        ({"specification": "q_drum"}, "specification:q_drum"),
        ({"instance": "drum", "parameter": "vapor_opening"}, "drum.vapor_opening"),
    ],
    ids=["specification", "parameter"],
)
def test_one_event_sets_one_target_once(target: dict[str, str], name: str) -> None:
    actions = [{"set": target, "value": 0.0}, {"set": target, "value": 5.0}]
    scenario = {**WITH_EVENT, "events": [{**EVENT, "actions": actions}]}
    with pytest.raises(DynamicRefusedError) as refused:
        bound(scenario=scenario)
    (found,) = refused.value.refusals
    assert (found.coded.code, dict(found.coded.params)) == (
        "event_target_duplicate",
        {"event": "trip", "target": name},
    )
    assert found.pointer == "/events/0/actions/1"


def _reading(kind: str) -> dict[str, Any]:
    form = "openflowsheet-expression-v1"
    return {"expression_format": form, "quantity_kind": kind, "body": {"v": "v"}}


def _gauge(kind: str, variable: str) -> dict[str, Any]:
    """The refusals' program with an output `gauge` of `kind` that reads `variable`."""
    program: dict[str, Any] = copy.deepcopy(REFUSALS["program"])
    program["names"]["variables"] = {"v": variable}
    program["outputs"].append(
        {"id": "gauge", "role": "event", "quantity_kind": kind, "expression": _reading(kind)}
    )
    return program


@pytest.mark.parametrize(
    ("kind", "variable", "target", "name"),
    [
        ("heat_rate", "drum~Q[duty]", {"specification": "q_drum"}, None),
        ("pressure", "drum~x[p]", {"specification": "q_drum"}, "specification:q_drum"),
        ("dimensionless", "drum~x[level]", _OPENING, None),
        ("pressure", "drum~x[p]", _OPENING, "drum.vapor_opening"),
    ],
)
def test_an_events_value_is_of_its_targets_kind(
    kind: str, variable: str, target: dict[str, str], name: str | None
) -> None:
    program = _gauge(kind, variable)
    own = {"program": "own", "output": "clock"}
    value = {**own, "output": "gauge"}
    event = {**EVENT, "function": own, "actions": [{"set": target, "value": value}]}
    scenario = {**SCENARIO, "events": [event], "programs": {"own": program}}
    if name is None:
        (made,) = bound(scenario=scenario).spec.events
        assert made.actions[0].value == f"{document_sha256(program)}:gauge"
        return
    with pytest.raises(DynamicRefusedError) as refused:
        bound(scenario=scenario)
    (found,) = refused.value.refusals
    assert (found.coded.code, dict(found.coded.params), found.document, found.pointer) == (
        "quantity_kind_mismatch",
        {"event": "trip", "target": name},
        "scenario",
        "/events/0/actions/0/value",
    )


def test_a_parameter_left_out_takes_the_one_its_default_names() -> None:
    """A-11: tau_t is tau_i where the document has none; it is a parameter like any other else."""
    where = "/instances/2/parameters"
    assert "tau_t" not in REVISION["instances"][2]["parameters"]
    left_out = bound().problem.parameters
    assert left_out["lic~p[tau_t]"] == left_out["lic~p[tau_i]"] == 200.0
    entry = {**REVISION["instances"][2]["parameters"]["tau_i"], "value": 50.0}
    given = bound(changed(REVISION, [(f"{where}/tau_t", entry)])).problem.parameters
    assert (given["lic~p[tau_t]"], given["lic~p[tau_i]"]) == (50.0, 200.0)
    with pytest.raises(DynamicRefusedError) as refused:
        bound(changed(REVISION, [(f"{where}/tau_i", None)]))
    (found,) = refused.value.refusals
    assert found.coded.code == "parameter_missing" and found.coded.params["parameter"] == "tau_i"


def limits(limit: Any, variable: str = "drum~x[p]") -> dict[str, Any]:
    """Programs with the one output `over`, of `variable` less `limit` (TX-design 14.2)."""
    body = {"op": "sub", "args": [{"v": "P"}, {"p": "high"}]}
    kind = "pressure"
    expression = {**_reading(kind), "body": body}
    program = {
        **REFUSALS["program"],
        "names": {"variables": {"P": variable}, "parameters": {"high": limit}},
        "outputs": [
            {"id": "over", "role": "event", "quantity_kind": kind, "expression": expression}
        ],
    }
    return {"limits": program}


BAR_24_5 = {"kind": "pressure", "value": 24.5e5}
WHERE = "/programs/limits"
IN_BODY = "/outputs/0/expression/body"
INVALID = "functional_program_invalid"
FAULTS: dict[str, tuple[Any, str, str]] = {
    "kind": (
        {"kind": "temperature", "value": 1.0},
        "expression_dimension_mismatch",
        f"{IN_BODY}/args/1",
    ),
    "unknown kind": ({"kind": "presure", "value": 1.0}, INVALID, "/names/parameters/high"),
    "unknown parameter": ("drum~p[limit]", INVALID, "/names/parameters/high"),
    "no value": ({"kind": "pressure"}, INVALID, "/names/parameters/high"),
    "not finite": (
        {"kind": "pressure", "value": float("nan")},
        INVALID,
        "/names/parameters/high/value",
    ),
}


def _faulty(programs: Any, code: str, pointer: str, events: Any = ()) -> None:
    with pytest.raises(DynamicRefusedError) as refused:
        bound(scenario={**SCENARIO, "programs": programs, "events": list(events)})
    (found,) = refused.value.refusals
    assert (found.coded.code, found.document) == (code, "scenario")
    assert found.pointer == found.coded.params["pointer"] == WHERE + pointer


@pytest.mark.parametrize("name", FAULTS)
def test_a_limit_that_is_wrong_is_refused_where_it_stands(name: str) -> None:
    """14.2: also in a program that no event names; an event that does adds no refusal."""
    limit, code, pointer = FAULTS[name]
    _faulty(limits(limit), code, pointer)
    over = {**EVENT, "function": {"program": "limits", "output": "over"}}
    _faulty(limits(limit), code, pointer, [over])


def test_a_program_that_is_wrong_is_refused_where_it_is() -> None:
    _faulty(limits(BAR_24_5, "drum~x[q]"), INVALID, "/names/variables/P")
    good = limits(BAR_24_5)
    _faulty(changed(good, [("/limits/outputs/0/python", "1")]), INVALID, "/outputs/0")
    _faulty(changed(good, [("/limits/outputs/0/expression", "0" * 64)]), INVALID, IN_BODY[:-5])
    source = [{"document_kind": "economics", "sha256": "0" * 64}]
    later = {**SCENARIO, "programs": changed(good, [("/limits/parameters_from", source)])}
    with pytest.raises(DynamicRefusedError) as refused:
        bound(scenario=later)
    (found,) = refused.value.refusals
    assert (found.coded.code, found.pointer) == (
        "construct_unavailable",
        f"{WHERE}/parameters_from",
    )
    assert bound(scenario={**SCENARIO, "programs": good}).spec.functionals == ()


def test_a_condition_of_the_scenario_is_linear() -> None:
    """TX-design 2.6: P less a value reads one column, with the slope 1."""
    over = {**EVENT, "function": {"program": "limits", "output": "over"}}
    found = bound(scenario={**SCENARIO, "programs": limits(BAR_24_5), "events": [over]})
    problem, name = found.problem, found.spec.events[0].function
    x = np.ones(len(problem.variable_ids))
    functional = FunctionalProblem(found.spec.problem, found.spec.functionals)
    column = problem.variable_ids.index("drum~x[p]")
    assert functional.slopes(x, 0.0, problem.parameters)[name] == {column: 1.0}
    assert functional.values(x, 0.0, problem.parameters)[name] == 1.0 - 24.5e5


def test_two_events_may_set_one_target() -> None:
    """They stay ordered by (priority, id)."""
    events = [EVENT, {**EVENT, "id": "again", "priority": 2}]
    found = bound(scenario={**WITH_EVENT, "events": events})
    assert [e.id for e in found.spec.events] == ["trip", "again"]


def test_an_event_of_a_kind_without_a_floor() -> None:
    policy = replace(F7_DYNAMIC_V1, event_floors={})
    with pytest.raises(DynamicRefusedError) as refused:
        bound(scenario=WITH_EVENT, policy=policy)
    (found,) = refused.value.refusals
    assert found.coded.code == "event_floor_unregistered"
    assert found.coded.params == {"quantity_kind": "time"}
    assert found.pointer == "/events/0/function"


# -- what a unit declares --------------------------------------------------------------------------


def _unit_refusal(monkeypatch: pytest.MonkeyPatch, change: Any) -> tuple[str, dict[str, str]]:
    drum = flash_dynamic.FlashDynamic
    contribute = drum.contribute
    monkeypatch.setattr(drum, "contribute", lambda *a: change(contribute(*a)))
    with pytest.raises(DynamicRefusedError) as refused:
        bound()
    (found,) = refused.value.refusals
    return found.coded.code, dict(found.coded.params)


def test_a_volume_that_does_not_hold_what_the_inlet_carries(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Q1.R7 (FINDING F7-WO2b-3)."""

    def twice(found: Any) -> Any:
        (volume,) = found.holdups
        return replace(found, holdups=(replace(volume, amounts=volume.amounts * 2),))

    refusal = _unit_refusal(monkeypatch, twice)
    assert refusal == ("differential_map_invalid", {"reason": "holdup_layout", "instance": "drum"})


def test_the_states_a_unit_may_declare(monkeypatch: pytest.MonkeyPatch) -> None:
    def with_state(values: Any, name: str, initial: float) -> Any:
        state = DiscreteState(name, "drum", values, initial)
        return lambda found: replace(found, discrete_states=(state,))

    with monkeypatch.context() as patch:
        code, params = _unit_refusal(patch, with_state((0, 1), "drum~z[mode]", 0))
        assert (code, params["construct"]) == (
            "construct_unavailable",
            "discrete_state:drum~z[mode]",
        )
    with monkeypatch.context() as patch:
        refusal = _unit_refusal(patch, with_state(None, "drum~p[volume]", 3.0))
        assert refusal == (
            "differential_map_invalid",
            {"reason": "discrete_state", "instance": "drum"},
        )


def test_the_manifests_zero_holdup_form_reaches_the_volume() -> None:
    manifest = flash_dynamic.MANIFEST
    volume = {**manifest["control_volumes"][0], "zero_holdup_form": "emptied"}
    contribution = ContributionV2(holdups=(HoldupDecl("cv", "main", "mixed", ()),))
    found = with_manifest_forms(contribution, {**manifest, "control_volumes": [volume]})
    assert found.holdups[0].zero_holdup_form == "emptied"
    assert unavailable("drum", found) == ["zero_holdup_form:drum:cv"]
    assert with_manifest_forms(contribution, pid_dynamic.MANIFEST) is contribution


# -- the drum without its level controller ---------------------------------------------------------


def test_a_level_nobody_controls_has_no_steady_start() -> None:
    """Note 3.7's refusal, at the half-full drum the two valves would hold at 10 bar: every row
    is one of the pressure and the flows, and none says how much the drum holds."""
    pressure, volume = 1.0e6, 2.0
    boiling = _boiling(pressure)

    def phase(temperature: float, p: float = pressure) -> tuple[float, float]:
        """h (J/kg) and v (m3/mol) of one phase."""
        found = bound(STEADY, _filled(temperature, p))
        return found.guess["drum~x[h]"], volume / found.spec.initial_condition.values[HELD[0]]

    (h_l, v_l), (h_v, v_v) = phase(boiling - 1e-3), phase(boiling + 1e-3)
    found = bound(STEADY, _variant())
    problem = found.problem
    (mass,) = problem.layouts["I"].substreams[0].molar_masses
    n_l, n_v = 0.5 * volume / v_l, 0.5 * volume / v_v
    enthalpy = mass * (n_l * h_l + n_v * h_v)
    state = {
        **{"I@mixed~n[H2O]": 100.0, "I~h": phase(420.0, 2.0e6)[0], "I~P": 2.0e6},
        **{"V@mixed~n[H2O]": 40.0, "V~h": h_v, "V~P": 5.0e5},
        **{"L@mixed~n[H2O]": 60.0, "L~h": h_l, "L~P": 5.0e5},
        **{HELD[0]: n_l + n_v, HELD[1]: enthalpy - pressure * volume},
        **{"drum~x[h]": enthalpy / (mass * (n_l + n_v)), "drum~x[p]": pressure},
        **{"drum~x[level]": 0.5, "drum~x[flow_vapor]": 40.0, "drum~x[flow_liquid]": 60.0},
        "drum~Q[duty]": 1.7e6,
    }
    start = np.array([state.get(v, 420.0) for v in problem.variable_ids])
    with pytest.raises(OpeningRefusedError) as refused:
        open_run(problem, found.spec.differential_map, found.policy.solve, start)
    # the solve on the singular set fails, so the rank there names a possible cause only
    assert refused.value.coded.code == "initial_solve_not_converged"
    assert refused.value.coded.params["outcome"] == "LINE_SEARCH_FAILED"
    assert HELD[0] in refused.value.coded.params["columns"].split(", ")
    assert refused.value.record.no_derivative == ()
