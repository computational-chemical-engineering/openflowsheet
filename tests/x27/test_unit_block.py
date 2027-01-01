"""X27-WO2: a unit's own block in the v2 compiler, and a tolerance per row
(`docs/design/X27-external-models.md` sections 5.3 and 5.5).

`x.toy_sieve` (`toy_sieve`) behind a feed, alone and in a recycle with a purge, through
`LocalApplication`; the expected flows are a scalar equation solved here.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Callable, Iterator
from dataclasses import replace
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest
from scipy.optimize import brentq

ROOT: Final = Path(__file__).resolve().parents[2]
for place in ("scripts", "tests/tx", "tests/f6", "tests/x27", "tests"):
    sys.path.insert(0, str(ROOT / place))

import coverage_matrix as cm  # type: ignore[import-not-found]  # noqa: E402
import test_cycle_start as cycle  # type: ignore[import-not-found]  # noqa: E402
import test_energy_connections as energy_tests  # type: ignore[import-not-found]  # noqa: E402
import toy_sieve  # type: ignore[import-not-found]  # noqa: E402
from public_support import commit, refusals, solve  # type: ignore[import-not-found]  # noqa: E402

import openflowsheet.registry as registry_module  # noqa: E402
from openflowsheet.application import v2_compiled_run as route  # noqa: E402
from openflowsheet.application.local import LocalApplication  # noqa: E402
from openflowsheet.compile.spec import DomainError  # noqa: E402
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1  # noqa: E402
from openflowsheet.registry.tokens import Coded  # noqa: E402
from openflowsheet.std.feed import Feed  # noqa: E402
from openflowsheet.std.heater import Heater  # noqa: E402
from openflowsheet.std.sink import Sink  # noqa: E402
from openflowsheet.units_v2 import binding  # noqa: E402
from openflowsheet.units_v2.energy import connected  # noqa: E402
from openflowsheet.units_v2.types import ContributionV2, OwnedVariable, algebraic_row  # noqa: E402
from openflowsheet.verify.v2_certificate import certify  # noqa: E402

VERIFIED: Final = ("CONVERGED", "VERIFIED", "v2_compiled")
CAPACITY: Final = 0.8
RETURNED: Final = 0.9
Connection = tuple[str, tuple[str, str], tuple[str, str]]


@pytest.fixture(autouse=True)
def toy(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setattr(registry_module, "_process_registry", toy_sieve.registry())
    yield


@pytest.fixture(scope="module")
def app(tmp_path_factory: pytest.TempPathFactory) -> Iterator[LocalApplication]:
    root = tmp_path_factory.mktemp("x27") / "p"
    with LocalApplication.create(root, project_id="x27-wo2") as found:
        yield found


@pytest.fixture
def admitted(monkeypatch: pytest.MonkeyPatch) -> None:
    """Admission lets an external unit pass, as it will with X27-WO5."""
    monkeypatch.setattr(binding, "_external_refusals", lambda *_: [])


# -- the flowsheets -------------------------------------------------------------------------------


def _sieve(name: str, capacity: float = CAPACITY, **given: float) -> dict[str, Any]:
    values = {"capacity": capacity, "noise": 0.0, "tolerance": 0.0, **given}
    return _toy(toy_sieve.MODEL_ID, name, values)


def _external(name: str, capacity: float = CAPACITY, **given: float) -> dict[str, Any]:
    values = {"capacity": capacity, "noise": 0.0, "tolerance": 0.0, **given}
    return _toy(toy_sieve.EXTERNAL_ID, name, values)


def _toy(identifier: str, name: str, values: dict[str, float]) -> dict[str, Any]:
    model = toy_sieve.registry().resolve("unit_model", identifier)
    parameters = {k: cm._quantity("dimensionless", "1", v, k) for k, v in values.items()}  # noqa: SLF001
    return cm._instance(name, model, parameters)  # type: ignore[no-any-return]  # noqa: SLF001


def _connected(document: dict[str, Any], given: list[Connection]) -> None:
    document["connections"] = [cm._connection(*entry) for entry in given]  # noqa: SLF001


def _named(document: dict[str, Any], name: str) -> dict[str, Any]:
    (found,) = (i for i in document["instances"] if i["id"] == name)
    return dict(found)


def _alone(sieve: dict[str, Any]) -> dict[str, Any]:
    """Feed -> the sieve -> two sinks."""
    document = cycle._loop(hinted=False)  # noqa: SLF001
    feed, sink = _named(document, "f"), _named(document, "k")
    document["instances"] = [feed, sieve, sink, {**sink, "id": "k2"}]
    a = sieve["id"]
    _connected(
        document,
        [
            ("s1", ("f", "outlet"), (a, "inlet")),
            ("p1", (a, "outlet"), ("k", "inlet")),
            ("r1", (a, "outlet"), ("k2", "inlet")),
        ],
    )
    return document


def _recycle(*sieves: dict[str, Any], hinted: bool = True) -> dict[str, Any]:
    """Feed and recycle -> mixer -> A; A's second outlet -> splitter, `RETURNED` of it back by a
    valve. A's first outlet to a sink or, with B, to B and then to two sinks. The sieves are in the
    plan in the order given."""
    document = cycle._loop(hinted=False)  # noqa: SLF001
    sink = _named(document, "k")
    document["instances"] = [
        *(i for i in document["instances"] if i["id"] != "k"),
        *sieves,
        sink,
        {**sink, "id": "k2"},
    ]
    splitter = next(i for i in document["instances"] if i["id"] == "sp")
    splitter["parameters"]["split_fraction"]["value"] = RETURNED
    found: list[Connection] = [
        ("s1", ("f", "outlet"), ("m", "inlet")),
        ("s2", ("m", "outlet"), ("A", "inlet")),
        ("p1", ("A", "outlet"), ("k", "inlet")),
        ("r1", ("A", "outlet"), ("sp", "inlet")),
        ("s4a", ("sp", "outlet"), ("v", "inlet")),
        ("s3", ("sp", "outlet"), ("k2", "inlet")),
        ("s4", ("v", "outlet"), ("m", "inlet")),
    ]
    if len(sieves) == 2:
        document["instances"].append({**sink, "id": "k3"})
        found[2] = ("p1", ("A", "outlet"), ("B", "inlet"))
        found += [("p2", ("B", "outlet"), ("k", "inlet")), ("r2", ("B", "outlet"), ("k3", "inlet"))]
    _connected(document, found)
    if hinted:
        (tear,) = (c for c in document["connections"] if c["id"] == "s4")
        tear["initialization_hint"] = cycle._hint()  # noqa: SLF001
    return document


def _passed(total: float, capacity: float) -> float:
    return total * capacity / (capacity + total)  # at P = P0


def _expected(capacity_b: float | None = None) -> dict[str, float]:
    """The recycle's total flows by stream, from the balance around the mixer."""

    def open_part(total: float) -> float:
        return total - cycle.F - RETURNED * (total - _passed(total, CAPACITY))

    total = brentq(open_part, cycle.F, 100.0, xtol=1e-14, rtol=1e-14)
    left = total - _passed(total, CAPACITY)
    found = {"s2": total, "p1": total - left, "r1": left, "s4": RETURNED * left}
    if capacity_b is not None:
        found["p2"] = _passed(found["p1"], capacity_b)
        found["r2"] = found["p1"] - found["p2"]
    return found


def _flows(values: dict[str, float], expected: dict[str, float]) -> float:
    """The largest relative difference of a component flow from z times `expected`."""
    return max(
        abs(values[f"{stream}@{cm.SUBSTREAM}~n[{c}]"] / (z * total) - 1.0)
        for stream, total in expected.items()
        for c, z in zip(cycle.COMPONENTS, cycle.Z, strict=True)
    )


def _solved(app: LocalApplication, document: dict[str, Any]) -> tuple[Any, dict[str, float]]:
    run = solve(app, document)
    return run, run.artifact("solution-state.json")["variables"]


def _run(document: dict[str, Any]) -> Any:
    return cycle._run(document)  # noqa: SLF001


# -- the block ------------------------------------------------------------------------------------


def test_alone(app: LocalApplication) -> None:
    run, x = _solved(app, _alone(_sieve("A")))
    assert run.verdict == VERIFIED
    passed = _passed(cycle.F, CAPACITY)
    assert _flows(x, {"p1": passed, "r1": cycle.F - passed}) <= 1e-9


def test_in_a_recycle_and_replayed(app: LocalApplication) -> None:
    run, x = _solved(app, _recycle(_sieve("A")))
    assert run.verdict == VERIFIED
    assert _flows(x, _expected()) <= 1e-9
    assert run.replay()[1:] == ("MATCH", ())


@pytest.mark.parametrize("order", ["AB", "BA"])
def test_two_units_in_both_plan_orders(app: LocalApplication, order: str) -> None:
    given = {"A": _sieve("A"), "B": _sieve("B", 0.3)}
    document = _recycle(*(given[name] for name in order))
    run, x = _solved(app, document)
    assert run.verdict == VERIFIED
    assert _flows(x, _expected(0.3)) <= 1e-9
    problem = route.compile_v2(document, cm._store(), F6_COMPILED_V1).problem  # noqa: SLF001
    blocks = [block.block_id for block in problem.compiled.spec.blocks]
    assert blocks == ["statepoints0", *(f"{name}#ext" for name in order)]
    assert set(problem.compiled.spec.block_inputs) == set(blocks)


def test_the_jacobian_is_the_complex_step() -> None:
    run = _run(_recycle(_sieve("A")))
    spec, x = run.problem.compiled.spec, run.state()
    (block,) = (b for b in spec.blocks if b.block_id == "A#ext")
    rows = [e for e in spec.equations if e.equation_id.startswith("A.")]
    matrix = run.problem.jacobian(run.result.x).toarray()
    at = {row: k for k, row in enumerate(run.problem.row_ids)}
    step, entries = 1e-30, 0
    for column, vid in enumerate(spec.variable_ids):
        moved = {v: complex(value, step if v == vid else 0.0) for v, value in x.items()}
        found = block.values([moved[v] for v in spec.block_inputs[block.block_id]])
        outputs = {f"A#ext.{o}": value for o, value in zip(block.output_ids, found, strict=True)}
        for row in rows:
            exact = row.build(moved, outputs, spec.parameters, None).imag / step
            assert abs(matrix[at[row.equation_id], column] - exact) <= 1e-14 * max(1.0, abs(exact))
            entries += exact != 0.0
    assert entries == 3 * 5 + 3 * 3 + 4 * 2


def test_a_block_that_refuses_its_inputs_is_a_refused_trial(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    run = _run(_alone(_sieve("A")))

    def refusing(*_: Any) -> Any:
        raise DomainError("outside its range")

    monkeypatch.setattr(toy_sieve.SieveBlock, "values", refusing)
    with pytest.raises(DomainError, match="A#ext: outside its range"):
        run.problem.residual(np.array(run.result.x))


# -- the tolerance --------------------------------------------------------------------------------


def test_a_row_tolerance_converges_where_the_kinds_cannot(admitted: None) -> None:
    kind = route._tolerance(F6_COMPILED_V1, "molar_flow")  # noqa: SLF001
    nominal = route._nominal(F6_COMPILED_V1, "molar_flow")  # noqa: SLF001
    assert not _run(_recycle(_sieve("A", noise=1e-6))).result.converged
    run = _run(_recycle(_external("A", noise=1e-6, tolerance=1e-5)))
    assert run.result.converged
    assert _flows(run.state(), _expected()) <= 1e-4
    checks = {c["id"]: c for c in run.certificate.as_document()["checks"]}
    for c in cycle.COMPONENTS:
        row = f"A.toy_n[{c}]"
        assert run.problem.row_tolerance[row] == 1e-5
        assert checks[f"residual.{row}"]["tolerance"] == 1e-5
        assert checks[f"residual.{row}"]["result"] == "pass"
        assert run.problem.scaling.row[row] == nominal * (1e-5 / kind)
        assert run.problem.declared_nominal[row] == nominal
        assert run.problem.row_tolerance[f"A.toy_b[{c}]"] == kind
        assert run.problem.scaling.row[f"A.toy_b[{c}]"] == nominal
    assert run.certificate.as_document()["verification_status"] == "VERIFIED"


def _moved(document: dict[str, Any]) -> dict[str, Any]:
    """The certificate of `document`'s solution moved along the null space of every row but the
    block's: a third of the first outlet's flow is in the second."""
    compilation = route.compile_v2(document, cm._store(), F6_COMPILED_V1)  # noqa: SLF001
    problem = compilation.problem
    result = route._solved_from(problem, route._start(problem))  # noqa: SLF001
    assert result.converged
    x = dict(zip(problem.variable_ids, map(float, result.x), strict=True))
    for c in cycle.COMPONENTS:
        first, second = (f"{s}@{cm.SUBSTREAM}~n[{c}]" for s in ("p1", "r1"))
        part = 0.34 * x[first]
        x[first] -= part
        x[second] += part
    report = route._phase_report(problem, result)  # noqa: SLF001
    evidence = route.evidence_at(
        compilation,
        tuple(x[v] for v in problem.variable_ids),
        report,
        result.outcome,
        route._claimed(result),  # noqa: SLF001
    )
    return dict(certify(evidence).certificate.as_document())


def test_a_state_a_third_off_is_not_verified_without_a_word(admitted: None) -> None:
    """Review X27-R1, M1: the probe. The balance holds and the block's rows are within 1 mol/s."""
    assert _moved(_alone(_external("A")))["verification_status"] == "FAILED"
    found = _moved(_alone(_external("A", tolerance=1.0)))
    assert found["verification_status"] == "VERIFIED"
    assert found["limitations"] == [
        {
            "kind": "row_tolerance_raised",
            "unit": "A",
            "quantity": "molar_flow",
            "tolerance": 1.0,
            "kind_tolerance": 1e-9,
        }
    ]


def test_an_ordinary_unit_may_not_raise_its_tolerance(app: LocalApplication) -> None:
    document = _alone(_sieve("A", tolerance=1.0))
    with pytest.raises(route.V2RunRefusedError) as refused:
        _run(document)
    assert refused.value.refusals == tuple(
        Coded(
            "row_tolerance_unsupported",
            {"row": f"A.toy_n[{c}]", "tolerance": "1.0", "kind_tolerance": "1e-09"},
        )
        for c in cycle.COMPONENTS
    )
    found = app.solve(commit(app, document), "default").as_document()
    assert found["outcome"] not in ("CONVERGED", "internal_error")
    assert "row_tolerance_unsupported" in json.dumps(found)


@pytest.mark.parametrize("tolerance", [1e-9, 1e-10])
def test_a_tolerance_of_the_kind_or_tighter_is_any_units(tolerance: float) -> None:
    found = _run(_alone(_sieve("A", tolerance=tolerance))).certificate.as_document()
    assert (found["verification_status"], found["limitations"]) == ("VERIFIED", [])


def test_the_verifiers_tolerance_is_the_fresh_compiles_own(admitted: None) -> None:
    """Review X27-R1, ruling 3: a solver that hands over another number is not believed."""
    run = _run(_alone(_external("A", tolerance=1e-5)))
    rows = [f"A.toy_n[{c}]" for c in cycle.COMPONENTS]
    wrong = {**run.evidence.row_tolerance, rows[0]: 1e-3, "A.toy_p[1]": 2e-6}
    found = certify(replace(run.evidence, row_tolerance=wrong)).certificate.as_document()
    failed = {c["id"]: c["reason"] for c in found["checks"] if c["result"] == "fail"}
    plain = {c["id"] for c in run.certificate.as_document()["checks"]}
    assert {c["id"] for c in found["checks"]} == plain
    assert any(name.startswith("specification.") for name in plain)
    assert failed == {
        f"residual.{rows[0]}": "row_tolerance_differs(0.001, 1e-05)",
        "residual.A.toy_p[1]": "row_tolerance_differs(2e-06, 1e-06)",
    }
    assert found["verification_status"] == "FAILED"


def test_a_row_keeps_its_own_scale_while_a_form_is_open(admitted: None) -> None:
    document = _recycle(_external("A", tolerance=1e-5))
    problem = route.compile_v2(document, cm._store(), F6_COMPILED_V1).problem  # noqa: SLF001
    closed = (problem.row_ids, problem.row_tolerance, problem.scaling.row)
    row = f"A.toy_n[{cycle.COMPONENTS[0]}]"
    nominal = route._nominal(F6_COMPILED_V1, "molar_flow")  # noqa: SLF001
    (name, form), *_ = problem.compiled.labels
    problem.open_forms(frozenset({f"{name}:{form}"}))
    assert problem.row_ids != closed[0]
    assert problem.row_tolerance[row] == 1e-5
    assert problem.scaling.row[row] == nominal * (1e-5 / 1e-9)
    assert {r: v for r, v in problem.scaling.row.items() if r in closed[2]} == {
        r: v for r, v in closed[2].items() if r in problem.row_ids
    }
    problem.open_forms(frozenset())
    assert (problem.row_ids, problem.row_tolerance, problem.scaling.row) == closed


def test_a_noisy_run_is_public_and_replays(app: LocalApplication, admitted: None) -> None:
    run, _ = _solved(app, _recycle(_external("A", noise=1e-6, tolerance=1e-5)))
    assert run.verdict == VERIFIED
    assert run.replay()[1:] == ("MATCH", ())


@pytest.mark.parametrize("value", [0.0, -1.0, float("nan"), float("inf")])
def test_a_tolerance_is_finite_and_above_0(value: float) -> None:
    with pytest.raises(ValueError, match="row tolerance"):
        algebraic_row("r", None, "molar_flow", (0,) * 7, value)


# -- the refusals ---------------------------------------------------------------------------------


def _invalid(block: str, reason: str, given: str | None = None) -> Coded:
    params = {"block": block, "reason": reason}
    return Coded("unit_block_invalid", params if given is None else {**params, "input": given})


def _fed(change: Callable[[tuple[str, ...]], tuple[str, ...]]) -> Callable[..., ContributionV2]:
    return lambda given: replace(
        given, block_inputs={key: change(fed) for key, fed in given.block_inputs.items()}
    )


def _renamed(name: str) -> Callable[[ContributionV2], ContributionV2]:
    def change(given: ContributionV2) -> ContributionV2:
        (block,), (fed,) = given.blocks, given.block_inputs.values()
        made = toy_sieve.SieveBlock(name, len(fed) - 1, block.capacity, 0.0)
        return replace(given, blocks=(made,), block_inputs={name: fed})

    return change


N1: Final = f"s1@{cm.SUBSTREAM}~n[CH3OH]"
POINT: Final = "statepoints0.f#feed.LIQUID.h"
REFUSED: Final[dict[str, tuple[Callable[..., ContributionV2], tuple[Coded, ...]]]] = {
    "unknown": (
        _fed(lambda fed: ("A~x[no]", *fed[1:])),
        (_invalid("A#ext", "input_unknown", "A~x[no]"),),
    ),
    "input twice": (
        _fed(lambda fed: (fed[0], fed[0], *fed[2:])),
        (_invalid("A#ext", "input_repeated", N1),),
    ),
    "own output": (
        _fed(lambda fed: ("ext.n1", *fed[1:])),
        (_invalid("A#ext", "input_of_block", "ext.n1"),),
    ),
    "a unit's output": (
        _fed(lambda fed: ("A#ext.n1", *fed[1:])),
        (_invalid("A#ext", "input_of_block", "A#ext.n1"),),
    ),
    "a point's output": (
        _fed(lambda fed: (POINT, *fed[1:])),
        (_invalid("A#ext", "input_of_block", POINT),),
    ),
    "block twice": (
        lambda given: replace(given, blocks=given.blocks * 2),
        (_invalid("A#ext", "id_repeated"),),
    ),
    "another unit's id": (_renamed("B#ext"), (_invalid("B#ext", "id_foreign"),)),
    "the model's id": (_renamed("statepoints0"), (_invalid("statepoints0", "id_foreign"),)),
    "inputs of another block": (
        lambda given: replace(given, block_inputs={"statepoints0": ()}),
        (
            _invalid("A#ext", "inputs_missing"),
            _invalid("statepoints0", "inputs_without_block"),
        ),
    ),
}


@pytest.mark.parametrize("case", REFUSED)
def test_a_block_is_refused_typed_at_compile(case: str, monkeypatch: pytest.MonkeyPatch) -> None:
    change, expected = REFUSED[case]
    monkeypatch.setattr(toy_sieve.ToySieve, "altered", staticmethod(change))
    with pytest.raises(route.V2RunRefusedError) as refused:
        _run(_alone(_sieve("A")))
    assert refused.value.refusals == expected


def test_a_block_with_the_name_of_its_units_state_point_is_refused(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    feed = Feed.contribute

    def named(self: Feed, decl: Any, wiring: Any, *given: Any) -> ContributionV2:
        (outlet,) = wiring.material["outlet"]
        fed = tuple(outlet.variable_id(s) for s in outlet.slots)
        block = toy_sieve.SieveBlock("f#feed", len(fed) - 1, CAPACITY, 0.0)
        found = feed(self, decl, wiring, *given)
        return replace(found, blocks=(block,), block_inputs={"f#feed": fed})

    monkeypatch.setattr(Feed, "contribute", named)
    with pytest.raises(route.V2RunRefusedError) as refused:
        _run(_alone(_sieve("A")))
    assert refused.value.refusals == (_invalid("f#feed", "id_repeated"),)


def test_a_registered_external_unit_is_refused_at_admission(app: LocalApplication) -> None:
    """Until X27-WO5 builds it: by the public `validate`, not by a private function."""
    assert refusals(app, commit(app, _alone(_external("A")))) == {
        "construct_unavailable(external_unit, X27-WO5)"
    }


def test_a_faulty_block_ends_the_public_solve_with_its_code(
    app: LocalApplication, monkeypatch: pytest.MonkeyPatch
) -> None:
    change, _ = REFUSED["inputs of another block"]
    monkeypatch.setattr(toy_sieve.ToySieve, "altered", staticmethod(change))
    found = json.dumps(app.solve(commit(app, _alone(_sieve("A"))), "default").as_document())
    assert "unit_block_invalid" in found
    assert "internal_error" not in found


# -- a connected energy port ----------------------------------------------------------------------


@pytest.mark.parametrize("sigma", [1.0, -1.0])
def test_a_block_reads_a_connected_duty_with_its_sign(sigma: float) -> None:
    block = toy_sieve.SieveBlock("A#ext", 1, CAPACITY, 0.0)
    given = ContributionV2(
        owned_variables=(OwnedVariable("A~Q[duty]", "heat_rate", "duty"),),
        blocks=(block,),
        block_inputs={"A#ext": ("A~Q[duty]", "s~P")},
    )
    found = connected(given, {"A~Q[duty]": ("E~Q", sigma)})
    (made,) = found.blocks
    assert found.block_inputs == {"A#ext": ("E~Q", "s~P")}
    assert (made is block) == (sigma > 0.0)
    assert made.values([0.3, 1e5]) == block.values([sigma * 0.3, 1e5])
    slope = (made.values([0.3 + 1e-30j, 1e5])[0]).imag / 1e-30
    assert dict(((i, j), v) for i, j, v in made.jacobian([0.3, 1e5]))[0, 0] == pytest.approx(
        slope, rel=1e-14
    )


class DutyBlock:
    """q = Q, the duty that a heater's balance reads, as a block."""

    input_ids = ("Q",)
    output_ids = ("q",)

    def __init__(self, block_id: str) -> None:
        self.block_id = block_id

    def jacobian_pattern(self) -> tuple[tuple[int, int], ...]:
        return ((0, 0),)

    def values(self, inputs: Any) -> Any:
        return [inputs[0]]

    def jacobian(self, inputs: Any) -> Any:
        return [(0, 0, 1.0)]


@pytest.mark.parametrize("ends", [("unit.duty", "unit2.duty"), ("unit2.duty", "unit.duty")])
def test_two_joined_units_read_their_duty_through_a_block(
    ends: tuple[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Review X27-R1, ruling 1: sigma is -1 at the connection's `from` end. A whole flowsheet, each
    way round, against the heaters without a block."""
    duty = energy_tests._spec("q", {"energy": "Q1"}, "heat_rate", "W", 1000.0)  # noqa: SLF001
    document = energy_tests._registered_pair(ends, duty)  # noqa: SLF001
    plain = _run(document)
    contribute = Heater.contribute

    def through(self: Heater, decl: Any, *given: Any) -> ContributionV2:
        found = contribute(self, decl, *given)
        (owned,) = found.owned_variables
        block = DutyBlock(f"{decl.instance}#ext")
        *others, balance = found.rows
        own = balance.equation.build

        def build(x: Any, o: Any, p: Any, a: Any) -> Any:
            return own({**{v: x[v] for v in x}, owned.vid: 0.0}, o, p, a) + o["ext.q"]

        row = replace(balance, equation=replace(balance.equation, build=build))
        return replace(
            found,
            rows=(*others, row),
            blocks=(block,),
            block_inputs={block.block_id: (owned.vid,)},
        )

    monkeypatch.setattr(Heater, "contribute", through)
    run = _run(document)
    assert {b.block_id for b in run.problem.compiled.spec.blocks} >= {"unit#ext", "unit2#ext"}
    for found in (plain, run):
        assert found.certificate.as_document()["verification_status"] == "VERIFIED"
    assert run.state() == plain.state()
    jacobians = [
        found.problem.jacobian(np.array(plain.result.x)).toarray() for found in (plain, run)
    ]
    assert np.array_equal(*jacobians)
    column = run.problem.variable_ids.index("Q1~Q")
    at = {row: k for k, row in enumerate(run.problem.row_ids)}
    source, target = (end.partition(".")[0] for end in ends)
    assert jacobians[1][at[f"{source}.htr_energy"], column] == -1.0
    assert jacobians[1][at[f"{target}.htr_energy"], column] == 1.0


# -- the other readers ----------------------------------------------------------------------------


def test_a_run_in_time_refuses_a_block_and_a_tolerance(monkeypatch: pytest.MonkeyPatch) -> None:
    import documents  # type: ignore[import-not-found]

    from openflowsheet.application.v2_scenario import DynamicRefusedError

    def sink(self: Sink, decl: Any, wiring: Any, material: Any, mode: str) -> ContributionV2:
        (inlet,) = wiring.material["inlet"]
        fed = [inlet.variable_id(s) for s in inlet.slots]
        block = toy_sieve.SieveBlock(f"{decl.instance}#ext", len(fed) - 1, CAPACITY, 0.0)
        return ContributionV2(blocks=(block,), block_inputs={block.block_id: tuple(fed)})

    feed = Feed.contribute

    def coarse(self: Feed, *given: Any) -> ContributionV2:
        found = feed(self, *given)
        return replace(found, rows=(replace(found.rows[0], tolerance=1e-3), *found.rows[1:]))

    with monkeypatch.context() as patched:
        patched.setattr(Sink, "contribute", sink)
        with pytest.raises(DynamicRefusedError) as refused:
            documents.bound("TX-4")
    assert {r.coded.params["construct"] for r in refused.value.refusals} == {
        "unit_block:sv#ext",
        "unit_block:sl#ext",
    }
    monkeypatch.setattr(Feed, "contribute", coarse)
    with pytest.raises(DynamicRefusedError) as refused:
        documents.bound("TX-4")
    (found,) = refused.value.refusals
    assert found.coded.params["construct"].startswith("row_tolerance:")
    assert found.coded.params["foundation"] == "X26"


def test_the_optimiser_refuses_it_as_every_v2_revision(app: LocalApplication) -> None:
    from openflowsheet.application.revision_routes import REVISION_ROUTES
    from openflowsheet.studies.nlp.request import static_readiness

    document = _recycle(_sieve("A"))
    assert refusals(app, commit(app, document)) == set()
    asked = json.loads((ROOT / "benchmarks/opt/requests/OPT-A1.json").read_bytes())
    plain = cycle._loop(cycle._hint())  # noqa: SLF001
    for given in (document, plain):
        found = static_readiness(asked, given, routes=REVISION_ROUTES)
        assert found.reasons[0].code == "REVISION_UNBOUND"


def test_the_stream_table_recompiles_the_block(app: LocalApplication, admitted: None) -> None:
    run = solve(app, _recycle(_external("A", noise=1e-6, tolerance=1e-5)))
    table = app.get_stream_table(run.result["job_id"]).value
    assert table["verification_status"] == "VERIFIED"
    assert [s["T"] for s in table["streams"]] == [pytest.approx(320.0, abs=0.1)] * 7
