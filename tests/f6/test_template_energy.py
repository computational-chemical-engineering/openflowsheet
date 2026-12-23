"""LINE07 F6-MM: energy connections, probes and controllers with templates (ADR 0065 D10, D11, D13).

L07-SPEC1's HD-a and PR-1 (`test_energy_connections`) and Q5.A11 (b) on the compiled route, once
whole in a template (`U`) and once with the energy connection outside, on the exposed `duty` ports
of two template instances (`A`, `B`). Each is compared with its flat twin: the same x bit for bit,
and the same certificate but for the ids `<outer>/<inner>` and the `model_version`. Run with `-s`
for the measured numbers.
"""

from __future__ import annotations

import copy
import dataclasses
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any, Final

import pytest
import test_energy_connections as flat
from sheet_method import RUN_POLICY
from template_support import Library, instance
from test_energy_connections import sheet_route  # noqa: F401
from test_route_c3 import TEMPERATURE, _instance, _quantity
from test_route_c3 import revision as _revision

from openflowsheet.application import v2_compiled_run as route
from openflowsheet.application.revision_replay import reproduce_bundle
from openflowsheet.application.revision_run import run_v2_compiled_session
from openflowsheet.application.v2_compiled_run import run_v2_compiled
from openflowsheet.application.v2_heat_curve import heat_curves
from openflowsheet.application.validation import v2_admission
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1
from openflowsheet.records.importers.legacy import available_records
from openflowsheet.records.stack import LegacyStore, StoreStack
from openflowsheet.records.store import RecordStore
from openflowsheet.revision_v2 import parse
from openflowsheet.units_v2 import energy
from openflowsheet.verify.verdict import CheckPolicy

#: The sheet method on the route.
SHEET: Final = pytest.mark.usefixtures("sheet_route")
HEAT_RATE: Final = [2, 1, -3, 0, 0, 0, 0]


def _stack(library: Library) -> StoreStack:
    return StoreStack(RecordStore.in_memory(), LegacyStore(available_records), library.read)


def _run(document: dict[str, Any], library: Library | None = None, policy: Any = RUN_POLICY) -> Any:
    store = None if library is None else _stack(library)
    return run_v2_compiled(document, store, policy)  # type: ignore[arg-type]


def _within(document: dict[str, Any], library: Library, *path: str) -> dict[str, Any]:
    """`document` whole in a template, one level per name of `path`, the outermost first."""
    for name in reversed(path):
        outer = _revision([instance(name, library.add(document), {}, {})], [], [])
        document = outer
    return document


def _part(k: int, t_feed: float, specifications: list[dict[str, Any]]) -> dict[str, Any]:
    """Train `k` of `test_energy_connections` alone, as a template revision."""
    instances, connections, amounts = flat._train(k, t_feed)
    return _revision(instances, connections, [*amounts, *specifications])


def _heater(ident: str, k: int, library: Library, part: dict[str, Any]) -> dict[str, Any]:
    return instance(ident, library.add(part), {"heat": f"E-10{k}.duty"}, {})


def _outside(library: Library, ends: tuple[str, str] = ("A.heat", "B.heat")) -> dict[str, Any]:
    """HD-a with each train in a template and `Q1` between their exposed ports."""
    donor = _part(1, 340.0, [flat._t("T_1", "O1", flat.HD_T)])
    instances = [_heater("A", 1, library, donor), _heater("B", 2, library, _part(2, 300.0, []))]
    return _revision(instances, [flat._energy("Q1", *ends)], [])


def _outside_twin(ends: tuple[str, str] = flat.FORWARD) -> dict[str, Any]:
    """`_outside` written flat, in the flattened order (DECISION F6-WO8-6), without prefixes."""
    donor = _part(1, 340.0, [flat._t("T_1", "O1", flat.HD_T)])
    receiver = _part(2, 300.0, [])
    return _revision(
        [*donor["instances"], *receiver["instances"]],
        [flat._energy("Q1", *ends), *donor["connections"], *receiver["connections"]],
        [*donor["specifications"], *receiver["specifications"]],
    )


def _pr_1_outside(library: Library) -> tuple[dict[str, Any], dict[str, Any]]:
    """PR-1 with E-101 and E-102 in templates; `Q1`, its specification `{energy: Q1}`, the probe of
    it and E-103 outside. The document, and its flat twin in the flattened order."""
    whole, parts = flat._pr_1(), [_part(k, t, []) for k, t in ((1, 340.0), (2, 300.0))]
    inner = {e["id"] for p in parts for m in ("instances", "connections") for e in p[m]}
    inner |= {s["id"] for p in parts for s in p["specifications"]}
    kept = {
        m: [e for e in whole[m] if e["id"] not in inner]
        for m in ("instances", "connections", "specifications")
    }
    twin = _revision(
        [*(i for p in parts for i in p["instances"]), *kept["instances"]],
        [*kept["connections"], *(c for p in parts for c in p["connections"])],
        [*kept["specifications"], *(s for p in parts for s in p["specifications"])],
    )
    templates = [_heater("A", 1, library, parts[0]), _heater("B", 2, library, parts[1])]
    ends = {"from": {"instance": "A", "port": "heat"}, "to": {"instance": "B", "port": "heat"}}
    connections = [{**c, **ends} if c["id"] == "Q1" else c for c in kept["connections"]]
    document = _revision([*templates, *kept["instances"]], connections, kept["specifications"])
    return document, twin


def _q5_a11_b() -> dict[str, Any]:
    """Q5.A11 (b): E-101 fed at 300 K, its duty set by `tic` (reverse, sp 320 K, 0 to 3000 W)."""
    instances, connections, amounts = flat._train(1, 300.0)
    parameters = {
        "sp": _quantity("temperature", "K", 320.0, TEMPERATURE),
        "out_min": _quantity("heat_rate", "W", 0.0, HEAT_RATE),
        "out_max": _quantity("heat_rate", "W", 3000.0, HEAT_RATE),
        "action": "reverse",
        "law": "pi",
        "gain": _quantity("dimensionless", "1", 1.0, [0] * 7),
    }
    instances.append({**_instance("tic", "std.pid", parameters), "semantic_role": "controller"})
    signal = {"kind": "signal", "definition": "signal-v1"}
    connections += [
        {
            **signal,
            "id": "C1",
            "from": {"probe": {"derived": "T", "version": "1.0.0", "stream": "O1"}},
            "to": {"instance": "tic", "port": "pv"},
            "quantity_kind": "temperature",
        },
        {
            **signal,
            "id": "C2",
            "from": {"instance": "tic", "port": "out"},
            "to": {"specification": "q"},
            "quantity_kind": "heat_rate",
        },
    ]
    duty = flat._spec("q", {"variable": "E-101~Q[duty]"}, "heat_rate", "W", 0.0)
    return _revision(instances, connections, [*amounts, duty])


def _bare(value: Any, prefixes: tuple[str, ...]) -> Any:
    """`value` through JSON with `prefixes` taken out of every id."""
    text = json.dumps(value)
    for prefix in prefixes:
        text = text.replace(prefix, "")
    return json.loads(text)


def _checks(run: Any) -> dict[str, dict[str, Any]]:
    found = run.artifacts["solution-certificate.json"]["checks"]
    checks = {c["id"]: c for c in found}
    assert len(checks) == len(found)
    return checks


def _signatures(run: Any, prefixes: tuple[str, ...]) -> list[list[Any]]:
    return [
        sorted(_bare([list(entry) for entry in a.signature], prefixes)) for a in run.result.attempts
    ]


def _twins(ours: Any, theirs: Any, *prefixes: str) -> None:
    """The template run is VERIFIED and its flat twin, bit for bit, but for `prefixes`."""
    for run in (ours, theirs):
        assert (run.result.outcome, run.certificate.verification_status) == (
            "CONVERGED",
            "VERIFIED",
        )
    ids = ours.problem.variable_ids
    assert tuple(_bare(list(ids), prefixes)) == theirs.problem.variable_ids
    x, x_flat = ([float(v).hex() for v in r.result.x] for r in (ours, theirs))
    assert x == x_flat
    assert _signatures(ours, prefixes) == _signatures(theirs, prefixes)
    bare = {c["id"]: c for c in _bare(list(_checks(ours).values()), prefixes)}
    assert bare == _checks(theirs)


def _row(run: Any, check: str) -> tuple[str, Any]:
    found = _checks(run)[check]
    return found["result"], found["value"]


def _failed(run: Any) -> set[str]:
    return {i for i, c in _checks(run).items() if c["result"] == "fail"}


@SHEET
@pytest.mark.parametrize("path", [("U",), ("U", "V")], ids=["one-level", "nested"])
def test_hd_a_in_a_template(path: tuple[str, ...]) -> None:
    library, at = Library(), "/".join(path) + "/"
    ours, theirs = _run(_within(flat._hd_a(), library, *path), library), _run(flat._hd_a())
    _twins(ours, theirs, at)
    assert f"{at}Q1~Q" in ours.problem.variable_ids
    assert _row(ours, f"heat_direction.{at}Q1") == _row(theirs, "heat_direction.Q1")
    assert _row(ours, f"heat_direction.{at}Q1")[0] == "pass"
    curves, plain = (repr(heat_curves(r)) for r in (ours, theirs))
    assert "curve" in plain.lower()
    assert curves.replace(at, "") == plain
    print(f"\nHD-a in {at}: {at}Q1~Q {ours.state()[f'{at}Q1~Q']!r} W")


@SHEET
@pytest.mark.parametrize("forward", [True, False], ids=["forward", "reversed"])
def test_hd_a_between_two_templates(forward: bool) -> None:
    library = Library()
    ends = ("A.heat", "B.heat") if forward else ("B.heat", "A.heat")
    ours = _run(_outside(library, ends), library)
    theirs = _run(_outside_twin(flat.FORWARD if forward else flat.REVERSED))
    _twins(ours, theirs, "A/", "B/")
    duty = ours.state()["Q1~Q"]
    assert abs(duty - (flat.HD_Q if forward else -flat.HD_Q)) <= flat.Q_BOUND
    assert not [v for v in ours.problem.variable_ids if "~Q[" in v]
    assert _row(ours, "heat_direction.Q1") == _row(theirs, "heat_direction.Q1")
    assert _row(ours, "heat_direction.Q1")[0] == "pass"


@SHEET
def test_pr_1_in_a_template() -> None:
    """The heat specification `{energy: Q1}` and the probe of `Q1` are the template's own."""
    library = Library()
    ours, theirs = _run(_within(flat._pr_1(), library, "U"), library), _run(flat._pr_1())
    _twins(ours, theirs, "U/")
    assert {"U/Q1~Q", "U/C1~s", "U/E-103~Q[duty]"} <= set(ours.problem.variable_ids)
    for check in ("signal.{}C1", "heat_direction.{}Q1", "specification.{}Q_1"):
        assert _row(ours, check.format("U/")) == _row(theirs, check.format(""))
        assert _row(ours, check.format("U/"))[0] == "pass"


@SHEET
def test_pr_1_between_two_templates() -> None:
    library = Library()
    document, twin = _pr_1_outside(library)
    ours, theirs = _run(document, library), _run(twin)
    _twins(ours, theirs, "A/", "B/")
    state = ours.state()
    assert abs(state["C1~s"] - flat.HD_Q) <= flat.Q_BOUND
    for check in ("signal.C1", "heat_direction.Q1", "specification.Q_1"):
        assert _row(ours, check) == _row(theirs, check)
        assert _row(ours, check)[0] == "pass"


@SHEET
def test_a_shaft_between_two_templates_compiles_as_its_twin(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`work-v1` on exposed `work` ports: the compiled problem is the flat one (the case fixes both
    machines, so S1.4 compiles it only)."""
    problems: list[Any] = []

    def stopped(problem: Any) -> Any:
        problems.append(problem)
        raise flat._StopError

    monkeypatch.setattr(route, "_start", stopped)
    library, whole = Library(), flat._shaft(True)
    (shaft,) = (c for c in whole["connections"] if c["kind"] == "energy")
    parts = [
        _revision(
            whole["instances"][3 * k : 3 * k + 3],
            [c for c in whole["connections"] if c["id"] in (f"I{k + 1}", f"O{k + 1}")],
            [s for s in whole["specifications"] if s["id"].endswith(f"_{k + 1}")],
        )
        for k in range(2)
    ]
    twin = _revision(
        whole["instances"],
        [shaft, *(c for p in parts for c in p["connections"])],
        [s for p in parts for s in p["specifications"]],
    )
    outer = _revision(
        [
            instance(name, library.add(part), {"shaft": f"E-10{k}.work"}, {})
            for k, (name, part) in enumerate(zip("AB", parts, strict=True), start=1)
        ],
        [flat._energy("W1", "A.shaft", "B.shaft", "work-v1")],
        [],
    )
    for document, store in ((outer, library), (twin, None)):
        with pytest.raises(flat._StopError):
            _run(document, store, flat.POLICY)
    ours, theirs = problems
    assert "W1~W" in ours.variable_ids
    assert tuple(_bare(list(ours.variable_ids), ("A/", "B/"))) == theirs.variable_ids
    field = {"P": 1.0e5, "h": 1.5e5, "x[feed_t]": 450.0, "W": -8000.0}  # S1.4's vapour near 450 K
    values = {v: field.get(v.partition("~")[2], 1.0) for v in theirs.variable_ids}
    values["I1~P"] = 5.0e5
    found = []
    for problem in problems:
        state = {v: values[_bare(v, ("A/", "B/"))] for v in problem.variable_ids}
        for pid, bound in problem.compiled.points.items():
            problem.model.open(pid, tuple(state[v] for v in (*bound.amounts, *bound.spec_inputs)))
        jacobian = flat._jacobian(problem, state)
        found.append({tuple(_bare(list(k), ("A/", "B/"))): v.hex() for k, v in jacobian.items()})
    assert found[0] == found[1]
    assert found[0]["E-101.mch_work", "W1~W"] != found[0]["E-102.mch_work", "W1~W"]


# -- planted faults ------------------------------------------------------------------------------


@SHEET
def test_a_by_port_reading_in_a_template_is_not_verified(monkeypatch: pytest.MonkeyPatch) -> None:
    """F6-WO7c's fault: both inlet ports read +`~Q`."""
    monkeypatch.setattr(energy, "sigma", lambda _, port: 1.0 if port == "inlet" else -1.0)
    library = Library()
    inside = _run(_within(flat._hd_a(), library, "U"), library)
    outside = _run(_outside(library), library)
    plain = _run(flat._hd_a())
    for run, unit, connection in ((inside, "U/E-101", "U/Q1"), (outside, "A/E-101", "Q1")):
        print(f"\nby port: {run.certificate.verification_status} {sorted(_failed(run))}")
        assert run.result.outcome == "CONVERGED"
        assert run.certificate.verification_status == "FAILED"
        assert f"energy_balance.{unit}" in _failed(run)
        assert f"heat_direction.{connection}" in _checks(run)
    assert set(_bare(sorted(_failed(inside)), ("U/",))) == _failed(plain)


def _negated(original: Callable[[Any], Any]) -> Callable[[Any], Any]:
    def negated(signal: Any) -> Any:
        found, target = original(signal), signal.probed.target

        def probe(x: Any, o: Any, p: Any, a: Any) -> Any:
            return x[signal.variable] + x[target]

        return dataclasses.replace(found, equation=dataclasses.replace(found.equation, build=probe))

    return negated


@SHEET
def test_a_negated_probe_in_a_template_is_not_verified(monkeypatch: pytest.MonkeyPatch) -> None:
    """F6-WO7e's fault, the probe inside the template and outside it."""
    from openflowsheet.units_v2 import compile as compiler

    monkeypatch.setattr(compiler, "_probe_row", _negated(compiler._probe_row))
    library = Library()
    inside = _run(_within(flat._pr_1(), library, "U"), library)
    outside = _run(_pr_1_outside(library)[0], library)
    for run, row in ((inside, "signal.U/C1"), (outside, "signal.C1")):
        assert run.result.outcome == "CONVERGED"
        assert run.certificate.verification_status == "FAILED"
        assert _failed(run) == {row}
        assert abs(_row(run, row)[1] + 2 * flat.HD_Q) <= 2 * flat.Q_BOUND


# -- a controller --------------------------------------------------------------------------------


def _regimes(run: Any) -> list[tuple[str, str]]:
    return [
        (subject, regime)
        for attempt in run.result.attempts
        for name, subject, regime in attempt.signature
        if name == "controller_regime"
    ]


@SHEET
def test_q5_a11_b_in_a_template() -> None:
    library = Library()
    ours = _run(_within(_q5_a11_b(), library, "U"), library)
    theirs = _run(_q5_a11_b())
    _twins(ours, theirs, "U/")
    print(f"\nQ5.A11 (b) in U/: {_regimes(ours)}, flat {_regimes(theirs)}")
    assert [("U/" + s, r) for s, r in _regimes(theirs)] == _regimes(ours)
    assert _regimes(ours)[-1] == ("U/tic", "saturated_high")
    assert abs(ours.state()["U/E-101~Q[duty]"] - 3000.0) <= flat.Q_BOUND
    check = "phase_admissibility.{}tic.controller_regime"
    assert _row(ours, check.format("U/")) == _row(theirs, check.format(""))


# -- admission and replay on a registered method ---------------------------------------------------


def _registered(library: Library, *extra: dict[str, Any]) -> dict[str, Any]:
    """The coverage matrix's two heaters, joined, in a template that exposes `unit`'s duty."""
    ends = ("unit.duty", "unit2.duty")
    probe = flat._registered_pair(ends, flat._q1(0.0))
    (t_feed,) = {
        float(i["parameters"]["t_spec"]["value"])
        for i in probe["instances"]
        if i["model"]["id"] == "std.feed"
    }
    raised = flat._t("T_1", flat._outlet_of(probe, "unit"), t_feed + 5.0)
    body = flat._registered_pair(ends, raised)
    outer = copy.deepcopy(body)
    outer.update(revision_id="outer", specifications=[], connections=list(extra))
    outer["instances"] = [instance("U", library.add(body), {"heat": "unit.duty"}, {})]
    return outer


def _refusals(document: dict[str, Any], library: Library) -> list[str]:
    found = v2_admission(parse(document), _stack(library)).refusals
    return [flat._spelled(r) for r in found]


def test_an_exposed_duty_already_joined_inside_is_refused() -> None:
    """The flattened document has two connections on `U/unit`'s duty (DECISION F6-WO7c-2)."""
    library = Library()
    assert _refusals(_registered(library), library) == []
    other = _registered(library, flat._energy("Q2", "U.heat", "V.heat"))
    other["instances"].append({**other["instances"][0], "id": "V"})
    assert {
        "port_multiplicity_unsupported(U/Q1, U/unit.duty)",
        "port_multiplicity_unsupported(V/Q1, V/unit.duty)",
    } <= set(_refusals(other, library))


def test_an_outer_target_cannot_name_a_connection_inside() -> None:
    library = Library()
    outer = _registered(library)
    outer["specifications"] = [flat._spec("q", {"energy": "U/Q1"}, "heat_rate", "W", 1.0)]
    with pytest.raises(ValueError, match=r"schema_invalid\(/specifications/0/target\)"):
        parse(outer)


def test_the_joined_heaters_in_a_template_replay_match(tmp_path: Path) -> None:
    library = Library()
    recorded = run_v2_compiled_session(
        _registered(library),
        tmp_path / "run",
        run_id="mm",
        store=_stack(library),
        policy=F6_COMPILED_V1,
        check_policy=CheckPolicy(),
        policy_requested=F6_COMPILED_V1.policy_id,
    )
    assert recorded.verification_status == "VERIFIED"
    again = reproduce_bundle(
        tmp_path / "run",
        rerun=True,
        rerun_directory=tmp_path / "rerun",
        run_id="mm-rerun",
        store=_stack(library),
    )
    assert again.report.verdict == "MATCH", again.report
    for name in ("solution-certificate.json", "solution-state.json"):
        first, second = ((tmp_path / r / "artifacts" / name).read_bytes() for r in ("run", "rerun"))
        assert first == second
        assert b"U/Q1" in first
