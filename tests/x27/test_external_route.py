"""The external unit on the compiled route (X27-WO5a; the design note, sections 5.3, 5.5, 6, 9 and
13; review 2, rulings (a) and (c)). The 240 runs of G3 and of G16 are in `external_gates.py`."""

from __future__ import annotations

import json
import sys
import time
from collections.abc import Callable, Iterator, Mapping
from pathlib import Path
from typing import Any, Final

import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests" / "x27"))

import external_flow as flow  # type: ignore[import-not-found]  # noqa: E402
import external_gates as gates  # type: ignore[import-not-found]  # noqa: E402

import openflowsheet.registry as registry_module  # noqa: E402
from openflowsheet.adapters.external.session import CallBudget, ExternalSession  # noqa: E402
from openflowsheet.application import v2_compiled_run as route  # noqa: E402
from openflowsheet.application import v2_external  # noqa: E402
from openflowsheet.units_v2 import external_unit  # noqa: E402

x13 = flow.x13
Opened = list[ExternalSession]
MODEL: Final = "example.shift"


class Plant:
    """Packages of a test, all in the process's registry."""

    def __init__(self, root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        self.root, self.patch, self.places = root, monkeypatch, dict[str, Path]()

    def add(self, name: str = "shift", **options: Any) -> dict[str, Any]:
        """The reactor's instance on a new package."""
        self.places[name] = flow.package(self.root, name, **options)
        self.register()
        return dict(flow.reactor(f"example.{name}"))

    def register(self) -> None:
        found = flow.registry(self.root, self.places.values())
        self.patch.setattr(registry_module, "_process_registry", found)


@pytest.fixture
def plant(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Plant:
    return Plant(tmp_path, monkeypatch)


@pytest.fixture
def opened(monkeypatch: pytest.MonkeyPatch) -> Iterator[Opened]:
    """The sessions that start; at the end none of their children lives."""
    found: Opened = []

    class Recorded(ExternalSession):
        def __init__(self, *given: Any) -> None:
            super().__init__(*given)
            found.append(self)

    monkeypatch.setattr(v2_external, "ExternalSession", Recorded)
    yield found
    assert all(session._child.process.poll() is not None for session in found)  # noqa: SLF001


def status(run: Any) -> str:
    return str(run.certificate.as_document()["verification_status"])


def check(run: Any, identifier: str) -> Mapping[str, Any]:
    checks = run.certificate.as_document()["checks"]
    return next(dict(c) for c in checks if c["id"] == identifier)


def version(document: Mapping[str, Any]) -> tuple[str, str]:
    found = compiled(document).problem.backend.metadata
    return found.model_version, found.constants_sha256


def compiled(document: Mapping[str, Any]) -> Any:
    return route.compile_v2(document, x13_store(), x13.F6_COMPILED_V1)


def x13_store() -> Any:
    return x13.StoreStack(x13.RecordStore.in_memory(), x13.LegacyStore(x13.available_records))


# -- the run --------------------------------------------------------------------------------------


@pytest.mark.parametrize("purge", [0.5, 0.05, 0.005])
def test_g2_the_recycle_against_a_successive_substitution(plant: Plant, purge: float) -> None:
    """G2 from a hint of 20 passes. From the prototype's start, two passes, purge 0.005 ends
    `BOUND_BLOCKED` at the first step (the log, X27-WO5a): a miss of G2, kept in the gate script."""
    unit = plant.add()
    run = x13.run(flow.recycle(unit, purge, given=flow.passes(purge, 20)))
    found = gates.judged(run, purge)
    assert (found["outcome"], found["status"]) == ("CONVERGED", "VERIFIED")
    assert found["iterations"] <= 8
    assert found["flow_error"] <= 1e-7
    assert found["element"] <= 3.1e-8 and found["element_relative"] <= 1e-10


def test_the_verifiers_answer_comes_from_a_fresh_child(plant: Plant, opened: Opened) -> None:
    run = x13.run(flow.alone(plant.add()))
    assert status(run) == "VERIFIED"
    solver, verifier = opened
    assert solver.pid != verifier.pid
    assert verifier.seconds and solver.seconds
    assert solver.limits.calls is not verifier.limits.calls  # ruling (c)
    assert solver.limits.calls.limit == verifier.limits.calls.limit


def test_a_flowsheet_without_an_external_unit_starts_no_child(opened: Opened) -> None:
    gas = [flow.sink("k1")]
    joined = [flow.joined("F", ("f", "outlet"), ("k1", "inlet"))]
    run = x13.run(flow.sheet(gas, joined, {"f": (flow.FEED, flow.T_FEED)}))
    assert status(run) == "VERIFIED"
    assert opened == []


def test_the_budget_of_the_run_ends_exactly_at_convergence(
    plant: Plant, opened: Opened, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Ruling (c)."""
    unit = plant.add()
    document = flow.recycle(unit, 0.5)
    x13.run(document)
    used = opened[0].limits.calls.used
    monkeypatch.setattr(v2_external, "CallBudget", lambda: CallBudget(used))
    run = x13.run(document)
    assert (run.result.outcome, status(run)) == ("CONVERGED", "VERIFIED")
    monkeypatch.setattr(v2_external, "CallBudget", lambda: CallBudget(used - 1))
    run = x13.run(document)
    assert run.result.outcome == "EVALUATION_ERROR"
    assert [n.code for n in run.notices] == ["external_call_limit"]


def test_two_units_in_series_have_their_own_children_and_one_budget(
    plant: Plant, opened: Opened
) -> None:
    """The retentate of the first is the feed of the second; the result is the closed form's."""
    first = plant.add()
    second = {**flow.reactor(MODEL, volume=0.5), "id": "R2"}
    document = flow.alone(first)
    document["instances"] += [second, flow.sink("k3")]
    next(c for c in document["connections"] if c["id"] == "RET")["to"] = {
        "instance": "R2",
        "port": "feed",
    }
    document["connections"] += [
        flow.joined("RET2", ("R2", "retentate"), ("k1", "inlet")),
        flow.joined("PER2", ("R2", "permeate"), ("k3", "inlet")),
    ]
    run = x13.run(document)
    assert status(run) == "VERIFIED"
    assert len(opened) == 4
    assert len({id(session.limits.calls) for session in opened}) == 2
    one = flow.law(flow.T_FEED, flow.P_IN, flow.FEED)
    into = [one[f"retentate.n.{c}"] for c in flow.GASES]
    two = flow.law(one["retentate.T"], one["retentate.P"], into, 0.5)
    at = [run.state()[flow.amount("RET2", c)] for c in flow.GASES]
    assert at == pytest.approx([two[f"retentate.n.{c}"] for c in flow.GASES], rel=1e-8)


# -- zero flows (G5) ------------------------------------------------------------------------------


def test_g5_zero_flows(plant: Plant) -> None:
    unit = plant.add(sweep=True)
    nothing = [0.0] * len(flow.GASES)
    given = {
        "no sweep": flow.alone(unit),
        "zero sweep": flow.alone(unit, sweep=nothing),
        "sweep": flow.alone(unit, sweep=[0, 0, 0, 0, 0.5, 0]),
        "no feed": flow.alone(unit, feed=nothing, sweep=nothing),
    }
    runs = {name: x13.run(document) for name, document in given.items()}
    assert {n: (r.result.outcome, status(r)) for n, r in runs.items()} == dict.fromkeys(
        given, ("CONVERGED", "VERIFIED")
    )
    versions = {n: r.problem.backend.metadata.model_version for n, r in runs.items()}
    assert versions["no sweep"] != versions["zero sweep"] == versions["sweep"]
    flows = [flow.amount(s, c) for s in ("RET", "PER") for c in flow.GASES]
    at = {n: [r.state()[v] for v in flows] for n, r in runs.items()}
    assert at["no sweep"] == pytest.approx(at["zero sweep"], rel=1e-12, abs=1e-15)
    assert set(at["no feed"]) == {0.0}


# -- the two thermal modes (G6) -------------------------------------------------------------------


def test_g6_the_duty_and_the_shift_against_a_hand_calculation(plant: Plant) -> None:
    """The model's heat of reaction is 41.2 kJ/mol at a constant heat capacity: some per cent off
    the flowsheet's method. In mode `duty` with Q = 0 one shift of both outlet temperatures closes
    the energy balance; in mode `temperature` the duty does."""
    plant.add("given")
    plant.add("closed", thermal="duty")
    out = flow.law(flow.T_FEED, flow.P_IN, flow.FEED)
    into = gates.enthalpy_flow(flow.FEED, flow.T_FEED, flow.P_IN)

    def leaves(shift: float) -> float:
        return sum(
            gates.enthalpy_flow(
                [max(out[f"{j}.n.{c}"], 0.0) for c in flow.GASES],
                out[f"{j}.T"] + shift,
                out[f"{j}.P"],
            )
            for j in ("retentate", "permeate")
        )

    duty = leaves(0.0) - into
    run = x13.run(flow.alone(flow.reactor("example.given")))
    assert status(run) == "VERIFIED"
    assert abs(duty) > 100.0
    assert run.state()[f"{flow.UNIT}~Q[duty]"] == pytest.approx(duty, rel=1e-6)

    low, high = -60.0, 60.0
    below = leaves(low) - into
    for _ in range(12):  # the secant
        above = leaves(high) - into
        if abs(high - low) < 1e-9 or above == below:
            break
        low, below, high = high, above, high - above * (high - low) / (above - below)
    fixed = x13.specification("q", {"variable": f"{flow.UNIT}~Q[duty]"}, "heat_rate", "W", 0.0)
    run = x13.run(flow.alone(flow.reactor("example.closed"), specifications=[fixed]))
    assert status(run) == "VERIFIED"
    assert abs(run.state()[f"{flow.UNIT}~Q[duty]"]) <= 1e-6
    assert run.state()[f"{flow.UNIT}~x[shift]"] == pytest.approx(high, abs=1e-6)
    assert abs(high) > 0.5
    print("G6", duty, high, run.state()[f"{flow.UNIT}~x[shift]"])


# -- a product absent from an outlet (G16, one feed of each) ---------------------------------------


@pytest.mark.parametrize("name", ["second", "first", "empty"])
def test_g16_a_product_absent_from_an_outlet(plant: Plant, name: str) -> None:
    options = dict(gates.G16)[name]
    unit = plant.add("made", eps=1e-6, **options)
    found = gates.absent(x13.run(flow.alone(unit, gates.feeds(1)[0])), name == "empty")
    assert found == {"outcome": "CONVERGED", "status": "VERIFIED", "zero": True, "form": True}


# -- refusals -------------------------------------------------------------------------------------


def test_a_required_port_without_a_stream_is_refused_at_validation(
    plant: Plant, opened: Opened
) -> None:
    """N1."""
    document = flow.alone(plant.add())
    document["connections"] = [c for c in document["connections"] if c["id"] != "PER"]
    document["instances"] = [i for i in document["instances"] if i["id"] != "k2"]
    assert x13.refusals(document) == [("port_unconnected", {"instance": "R", "port": "permeate"})]
    assert opened == []


def test_a_component_that_the_model_does_not_know_is_refused(plant: Plant) -> None:
    known = [
        c for c in json.loads((flow.SHIFT / "external-unit.json").read_text("utf-8"))["components"]
    ]
    plant.add(components=[{**c, "name": {"H2S": "argon"}.get(c["name"], c["name"])} for c in known])
    codes = x13.refusals(flow.alone(flow.reactor(MODEL)))
    assert codes == [("external_component_unknown", {"unit": "R", "c": "Ar"})]


def test_a_parameter_outside_its_range_is_refused(plant: Plant, opened: Opened) -> None:
    plant.add()
    document = flow.alone(flow.reactor(MODEL, volume=20.0))
    params = {"unit": "R", "parameter": "volume", "value": "20", "limit": "10"}
    assert x13.refusals(document) == [("external_parameter_out_of_range", params)]
    assert opened == []


def test_a_description_changed_since_its_registration_is_refused(plant: Plant) -> None:
    unit = plant.add()
    place = plant.places["shift"] / "external-unit.json"
    place.write_text(place.read_text("utf-8") + " ", "utf-8")
    assert x13.refusals(flow.alone(unit)) == [("external_environment_changed", {})]


@pytest.mark.parametrize("how", ["exit", "hang"])
def test_a_model_that_does_not_open_is_a_refusal(
    plant: Plant, opened: Opened, monkeypatch: pytest.MonkeyPatch, how: str
) -> None:
    """Ruling (a) 1: no bundle, as the run has no result."""
    words = "os._exit(3)" if how == "exit" else "time.sleep(600)"
    unit = plant.add(tail=f"import os, time\n{words}\n# {{options}}")
    limits = v2_external.SessionLimits
    monkeypatch.setattr(v2_external, "SessionLimits", lambda **k: limits(start_s=2.0, **k))
    ((code, params),) = x13.refusals(flow.alone(unit))
    assert code in ("external_crashed", "external_timeout")
    assert params["unit"] == "R"


def test_a_reopened_bundle_is_refused_until_the_record_answers(plant: Plant) -> None:
    (found,) = v2_external.opening_refusals(flow.alone(plant.add()))
    assert found.params == {"construct": "external_record", "foundation": "X27-WO6"}


# -- a fault within the run (ruling (a), 5) --------------------------------------------------------

CASES: Final = {
    "call 1": {"in": ["calculate", "linearize"], "at": 1},
    "call 4": {"in": ["calculate"], "at": 2},
    "a jacobian": {"in": ["linearize"], "at": 2},
}


@pytest.mark.parametrize("how", ["exit", "hang"])
@pytest.mark.parametrize("case", [*CASES, "the second start", "the verifier"])
def test_a_fault_ends_the_run_with_its_code(
    plant: Plant, opened: Opened, monkeypatch: pytest.MonkeyPatch, case: str, how: str
) -> None:
    fault = {**CASES.get(case, CASES["call 1"]), "how": how, "verifier": case == "the verifier"}
    purge = 0.5
    if case == "the second start":
        purge, flag = 0.05, plant.root / "flag"
        fault["flag"] = str(flag)
        starts: list[int] = []
        start: Callable[..., Any] = route._start  # noqa: SLF001

        def starting(*given: Any) -> Any:
            starts.append(1)
            if len(starts) == 2:
                flag.touch()
            return start(*given)

        monkeypatch.setattr(route, "_start", starting)
    unit = plant.add(fault=fault, time={"typical_s": 0.01, "limit_s": 2.0})
    began = time.monotonic()
    run = x13.run(flow.recycle(unit, purge, given=flow.passes(purge, 1)))
    code = {"exit": "external_crashed", "hang": "external_timeout"}[how]
    assert [n.code for n in run.notices].count(code) == 1
    assert "solution-certificate.json" in run.artifacts
    document = run.certificate.as_document()
    if case == "the verifier":
        assert (run.result.outcome, status(run)) == ("CONVERGED", "UNVERIFIED")
        assert len(opened) == 2
        assert check(run, "residual.all")["reason"] == f"fresh residual: {code}(R)"
        # without the name of its state the bundle of this run would read as tampered
        state = json.loads(run.artifacts["solution-state.json"])
        assert document["target_state_sha256"] == state["state_sha256"] != ""
    else:
        assert run.result.outcome == "EVALUATION_ERROR"
        assert run.result.message.startswith(code)
        assert status(run) != "VERIFIED"
        assert len(opened) == 1
        assert bool(run.result.attempts) == (case == "the second start")
    assert document.get("false_success", False) is False
    assert time.monotonic() - began < 90.0


def test_s8_a_verifier_without_derivatives_keeps_its_rows(plant: Plant) -> None:
    """Ruling (a) 4: the residual answers, the Jacobian does not."""
    fault = {"in": ["linearize"], "at": 1, "how": "exit", "verifier": True}
    run = x13.run(flow.alone(plant.add(fault=fault)))
    document = run.certificate.as_document()
    assert (run.result.outcome, status(run)) == ("CONVERGED", "UNVERIFIED")
    rows = [c for c in document["checks"] if c["id"].startswith("residual.R.ext_n")]
    assert len(rows) == 12 and {c["result"] for c in rows} == {"pass"}
    assert "fresh_jacobian_unavailable" in json.dumps(document)


# -- identity (section 13, (a) to (e)) ------------------------------------------------------------


def test_two_compiles_are_the_same(plant: Plant) -> None:
    """(e): tolerances and block inputs are equal too."""
    document = flow.recycle(plant.add(), 0.5)
    one, two = compiled(document), compiled(document)
    assert one.problem.backend.metadata == two.problem.backend.metadata
    assert one.problem.declared_tolerance == two.problem.declared_tolerance
    inputs = [found.problem.compiled.spec.block_inputs for found in (one, two)]
    assert inputs[0] == inputs[1] and inputs[0]


@pytest.mark.parametrize("name", ["external-unit.json", "model.py", "ofs_unit.py"])
def test_a_byte_of_the_package_moves_the_model_version(plant: Plant, name: str) -> None:
    """(a)."""
    unit = plant.add()
    before = version(flow.alone(unit))
    place = plant.places["shift"] / name
    text = place.read_text("utf-8")
    title = (
        text.replace("Water-gas shift", "Water-gas Shift") if name.endswith("json") else text + "\n"
    )
    place.write_text(title, "utf-8")
    plant.register()
    assert version(flow.alone(unit)) != before


@pytest.mark.parametrize(
    "name", ["registry/external.py", "units_v2/external_block.py", "units_v2/external_unit.py"]
)
def test_a_byte_of_the_core_moves_the_model_version(
    plant: Plant, monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    """(b)."""
    unit = plant.add()
    before = version(flow.alone(unit))
    read = Path.read_bytes

    def changed(path: Path) -> bytes:
        return read(path) + (b"\n" if path.as_posix().endswith(f"openflowsheet/{name}") else b"")

    external_unit.core_sha256.cache_clear()
    monkeypatch.setattr(Path, "read_bytes", changed)
    try:
        assert version(flow.alone(unit)) != before
    finally:
        external_unit.core_sha256.cache_clear()


def test_a_setting_and_the_constant_set_move_the_model_version(plant: Plant) -> None:
    """(c) and (d)."""
    misfit = {"measure": "rmse", "value": 0.1, "unit": "1", "data": "d"}
    sets = [{"id": i, "note": "", "misfit": misfit, "file": "model.py"} for i in ("a", "b")]
    plant.add(constant_sets=sets)

    def found(seed: int, constants: str) -> tuple[str, str]:
        unit = flow.reactor(MODEL, seed=seed)
        unit["parameters"]["constants"] = constants
        return version(flow.alone(unit))

    assert len({found(0, "a"), found(1, "a"), found(0, "b")}) == 3
