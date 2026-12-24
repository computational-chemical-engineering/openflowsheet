"""F6-WO3: E-F6-12, expression documents (ADR 0065 D12).

1. Round trip: every valid fixture (`tests/f6/fixtures/expression/valid/`, canonical bytes) parses,
   canonicalises and re-serialises byte-identical; its SHA is unchanged under at least 50
   distinct key orders, and moves when two operands swap (the SHA pins the evaluation order).
2. Dimension refusals: one test per clause (an `exp` and a `log` argument, `add` and `sub`
   operands, the body against `quantity_kind`, `regime` cases), each
   `expression_dimension_mismatch` at its pointer; and the rules DECISION F6-WO3-3 adds.
3. A compiled expression row equals the hand-written row bit for bit, value and every Jacobian
   entry (`float.hex`), at 100 generated states: `std.heater`'s `htr_energy` through
   `compile_problem` (CasADi), `std.pump`'s incompressible `mch_work` (reads `o` and `p`) and an
   every-operator row through the backend's MX graph as `compile_problem` builds it, and each
   through `FloatAlgebra`.
4. `evaluate` agrees with the compiled value within 1e-14 relative at the same states.
5. `log` and `sqrt` of a negative are an invalid trial on the compiled path (`invalid_trial_state`)
   and on the evaluator's (`ExpressionDomainError`).
6. `expressions.evaluate` loads neither `openflowsheet.compile` nor `expressions.compile`.

F6-WO3b: L07-SPEC1 section 6, EX.1 to EX.5 (`test_ex1_` to `test_ex5_`), ADR 0001 D1.3's two
undefined temperature operations refused `expression_kind_mismatch`.
"""

from __future__ import annotations

import ast
import json
import random
import subprocess
import sys
from collections.abc import Callable, Iterator, Mapping, Sequence
from pathlib import Path
from typing import Any, Final

import casadi as ca
import numpy as np
import pytest
from sheet_method import COMPONENTS, Sheet

from openflowsheet.canonical import document_sha256
from openflowsheet.compile.casadi_backend import _CasadiAlgebra, compile_problem
from openflowsheet.compile.reference import FloatAlgebra
from openflowsheet.compile.spec import EquationSpec, ProblemSpec
from openflowsheet.compiled import EvaluationContext
from openflowsheet.expressions import dimensions
from openflowsheet.expressions.canonical import canonical_bytes, expression_sha256
from openflowsheet.expressions.compile import RowNames, compile_row
from openflowsheet.expressions.dimensions import Scope, check
from openflowsheet.expressions.evaluate import ExpressionDomainError, Values, evaluate
from openflowsheet.expressions.grammar import Document, ExpressionRefusedError, parse
from openflowsheet.messages.catalogue import CATALOGUE
from openflowsheet.phase.contract import ZERO_FLOW_VALUES
from openflowsheet.std import stream
from openflowsheet.std.heater import Heater
from openflowsheet.std.machines import Pump
from openflowsheet.units_v2.points import BoundPoint, PointOutputs, handle

ROOT: Final = Path(__file__).resolve().parents[2]
VALID: Final = sorted((Path(__file__).parent / "fixtures" / "expression" / "valid").glob("*.json"))
STATES: Final = 100
SLOTS: Final = ("LIQUID", "VAPOR")
#: Every kind the fixtures name, and `zero_flow_form`'s values (ADR 0065 D7).
SCOPE: Final = Scope(
    variables={
        "Q[duty]": "heat_rate",
        "W[work]": "power",
        "h[inlet]": "specific_enthalpy",
        "h[outlet]": "specific_enthalpy",
        "P[inlet]": "pressure",
        "P[outlet]": "pressure",
        **{f"n_{side}[{c}]": "molar_flow" for side in ("in", "out") for c in COMPONENTS},
    },
    parameters={"eta": "dimensionless", "x[a]": "dimensionless", "T_ref": "temperature"}
    | {f"M[{c}]": "molar_mass" for c in COMPONENTS},
    outputs={("in", "v"): "molar_volume", ("in", "T"): "temperature", ("in", "x"): "mole_fraction"},
    amounts={"in": "molar_flow"},
    regimes={"zero_flow_form": frozenset(ZERO_FLOW_VALUES)},
)


def _fixture(name: str) -> dict[str, Any]:
    return json.loads((VALID[0].parent / f"{name}.json").read_bytes())


def _op(op: str, *args: Mapping[str, Any]) -> dict[str, Any]:
    return {"op": op, "args": list(args)}


def _doc(body: Mapping[str, Any], kind: str = "dimensionless") -> dict[str, Any]:
    return {"expression_format": "openflowsheet-expression-v1", "quantity_kind": kind, "body": body}


# -- 1. round trip -------------------------------------------------------------------------------


@pytest.mark.parametrize("path", VALID, ids=lambda p: p.stem)
def test_1_round_trip_is_byte_identical(path: Path) -> None:
    raw = path.read_bytes()
    document = parse(json.loads(raw))
    assert canonical_bytes(document) == raw
    assert expression_sha256(document) == document_sha256(json.loads(raw))


def _permuted(item: Any, rng: random.Random) -> Any:
    if isinstance(item, dict):
        keys = list(item)
        rng.shuffle(keys)
        return {key: _permuted(item[key], rng) for key in keys}
    if isinstance(item, list):
        return [_permuted(entry, rng) for entry in item]
    return item


@pytest.mark.parametrize("path", VALID, ids=lambda p: p.stem)
def test_1_sha_is_stable_under_key_order(path: Path) -> None:
    original = json.loads(path.read_bytes())
    sha = document_sha256(original)
    rng = random.Random(f"F6-WO3:{path.stem}")
    orders = set()
    for _ in range(80):
        text = json.dumps(_permuted(original, rng))
        orders.add(text)
        assert expression_sha256(parse(json.loads(text))) == sha
    assert len(orders) >= 50


def test_1_sha_moves_when_operands_swap() -> None:
    original = _fixture("heater-energy")
    swapped = json.loads(json.dumps(original))
    total = swapped["body"]["args"][0]["args"][1]["args"][0]["args"]
    total[0], total[1] = total[1], total[0]
    assert expression_sha256(parse(swapped)) != expression_sha256(parse(original))


@pytest.mark.parametrize("path", VALID, ids=lambda p: p.stem)
def test_1_every_fixture_passes_the_dimension_check(path: Path) -> None:
    check(parse(json.loads(path.read_bytes())), SCOPE)


# -- 2. dimension refusals -----------------------------------------------------------------------


def _refused(document: Mapping[str, Any]) -> tuple[str, str]:
    with pytest.raises(ExpressionRefusedError) as raised:
        check(parse(document), SCOPE)
    return raised.value.coded.code, raised.value.coded.params["pointer"]


MISMATCH: Final = "expression_dimension_mismatch"
P_IN: Final = {"v": "P[inlet]"}
DUTY: Final = {"v": "Q[duty]"}


def test_2_exp_argument_not_dimensionless() -> None:
    assert _refused(_doc(_op("exp", P_IN))) == (MISMATCH, "/body/args/0")


def test_2_log_argument_not_dimensionless() -> None:
    body = _op("log", _op("div", P_IN, {"v": "h[inlet]"}))
    assert _refused(_doc(body)) == (MISMATCH, "/body/args/0")


def test_2_add_operands_unequal() -> None:
    body = _op("add", DUTY, {"v": "W[work]"}, P_IN)
    assert _refused(_doc(body, "heat_rate")) == (MISMATCH, "/body/args/2")


def test_2_sub_operands_unequal() -> None:
    assert _refused(_doc(_op("sub", DUTY, P_IN), "heat_rate")) == (MISMATCH, "/body/args/1")


def test_2_body_not_the_declared_kind() -> None:
    document = _fixture("heater-energy") | {"quantity_kind": "pressure"}
    assert _refused(document) == (MISMATCH, "/body")
    with pytest.raises(ExpressionRefusedError) as raised:
        check(parse(document), SCOPE)
    assert dict(raised.value.coded.params) == {
        "pointer": "/body",
        "expected": "[-1,1,-2,0,0,0,0]",
        "found": "[2,1,-3,0,0,0,0]",
    }


def test_2_regime_cases_unequal() -> None:
    body = {"regime": "zero_flow_form", "cases": {"present": DUTY, "absent": P_IN}}
    assert _refused(_doc(body, "heat_rate")) == (MISMATCH, "/body/cases/absent")


@pytest.mark.parametrize(
    ("body", "pointer"),
    [
        (_op("sqrt", P_IN), "/body/args/0"),
        (_op("pow", {"c": 2.0}, P_IN), "/body/args/1"),
        (_op("pow", P_IN, {"p": "eta"}), "/body/args/0"),
        (_op("pow", P_IN, {"c": 0.5}), "/body/args/0"),
    ],
    ids=["sqrt-odd", "pow-exponent", "pow-base-symbolic-exponent", "pow-nonintegral"],
)
def test_2_sqrt_and_pow_keep_integral_exponents(body: dict[str, Any], pointer: str) -> None:
    """DECISION F6-WO3-3: D1.2's exponent vectors are integral."""
    assert _refused(_doc(body, "pressure")) == (MISMATCH, pointer)


def test_2_sqrt_and_pow_infer_their_dimension() -> None:
    squared = _op("pow", P_IN, {"c": 2.0})
    assert check(parse(_doc(_op("sqrt", squared), "pressure")), SCOPE)["/body"].dimension == (
        -1,
        1,
        -2,
        0,
        0,
        0,
        0,
    )


@pytest.mark.parametrize(
    ("document", "pointer"),
    [
        (_doc(_op("neg", P_IN, P_IN)), "/body"),
        (_doc(_op("add", P_IN)), "/body"),
        (_doc({"v": "unbound"}), "/body"),
        (_doc({"c": 1.0}, "furlongs"), "/quantity_kind"),
        (_doc({"regime": "controller_regime", "cases": {"a": {"c": 1.0}}}), "/body"),
        (
            _doc({"regime": "zero_flow_form", "cases": {"dormant": {"c": 1.0}}}),
            "/body/cases/dormant",
        ),
        (_doc({"q": "v", "at": "in", "weighted": True}), "/body"),
        (_doc({"c": float("nan")}), "/body/c"),
    ],
    ids=[
        "arity",
        "nary-one",
        "unbound",
        "kind",
        "coordinate",
        "value",
        "weighted-no-phase",
        "nan",
    ],
)
def test_2_invalid_documents_are_expression_invalid(document: dict[str, Any], pointer: str) -> None:
    assert _refused(document) == ("expression_invalid", pointer)


# -- F6-WO3b: ADR 0001 D1.3's undefined temperature operations (L07-SPEC1 EX.1 to EX.5) ----------


T1: Final = {"v": "T[1]"}
T2: Final = {"v": "T[2]"}
DT: Final = {"p": "dT"}
Q: Final = {"v": "Q[duty]"}
W: Final = {"v": "W[work]"}
KINDS: Final = Scope(
    variables={
        "T[1]": "temperature",
        "T[2]": "temperature",
        "Q[duty]": "heat_rate",
        "W[work]": "power",
    },
    parameters={"dT": "temperature_difference"},
    outputs={},
    amounts={},
    regimes={},
)
UNDEFINED: Final = {
    "T+T": (_op("add", T1, T2), "/body/args/1"),
    "T+dT+T": (_op("add", T1, DT, T2), "/body/args/2"),
    "dT-T": (_op("sub", DT, T1), "/body/args/1"),
}
#: The fixtures' `document_sha256` at F6-WO3, before the kind rule (EX.3).
FIXTURE_SHA256: Final = {
    "all-operators": "a03461dfcca3adacb1bc77f1bfaf9de90fe8778a8af788181d684d04eb0262bc",
    "heater-energy": "46c861a6c798028f2a7894e26d632dd8ed932f9a2a45f852b023a68d6b4072aa",
    "pump-work-incompressible": "00f205e16505265a1740d4bdc8cf8ee0b5a350fcd623a90afd1a0b84b4c3cc18",
}


@pytest.mark.parametrize(("body", "pointer"), UNDEFINED.values(), ids=UNDEFINED)
def test_ex1_undefined_temperature_operations_are_refused(
    body: dict[str, Any], pointer: str
) -> None:
    with pytest.raises(ExpressionRefusedError) as raised:
        check(parse(_doc(body, "temperature")), KINDS)
    assert raised.value.coded.code == "expression_kind_mismatch"
    assert dict(raised.value.coded.params) == {
        "pointer": pointer,
        "expected": "temperature_difference",
        "found": "temperature",
    }


@pytest.mark.parametrize("body", [body for body, _ in UNDEFINED.values()], ids=UNDEFINED)
def test_ex1_control_only_the_kind_rule_refuses(
    body: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    """EX.1's documents break no other rule: with the kind rule removed each is admitted."""
    monkeypatch.setattr(dimensions, "_UNDEFINED", frozenset())
    check(parse(_doc(body, "temperature")), KINDS)


@pytest.mark.parametrize(
    ("body", "declared", "kind"),
    [
        (_op("sub", T1, T2), "temperature_difference", "temperature_difference"),
        (_op("add", T1, DT), "temperature", "temperature"),
        (_op("add", DT, T1), "temperature", "temperature"),
        (_op("sub", T1, DT), "temperature", "temperature"),
        (_op("add", DT, DT), "temperature_difference", "temperature_difference"),
        (_op("add", Q, W), "heat_rate", None),
        (_op("add", T1, _op("neg", T2)), "temperature_difference", None),
        # EX-R2: `neg` of an absolute temperature has no kind, of any other kind keeps it; the
        # body is compared with the declared kind on dimension only.
        (_op("neg", T1), "temperature", None),
        (_op("neg", DT), "temperature_difference", "temperature_difference"),
        (_op("sub", T1, T2), "temperature", "temperature_difference"),
    ],
    ids=["T-T", "T+dT", "dT+T", "T-dT", "dT+dT", "Q+W", "T+(-T)", "-T", "-dT", "T-T-row"],
)
def test_ex2_defined_operations_are_admitted_with_their_kind(
    body: dict[str, Any], declared: str, kind: str | None
) -> None:
    assert check(parse(_doc(body, declared)), KINDS)["/body"].kind == kind


def test_ex3_the_fixtures_are_admitted_with_unchanged_shas() -> None:
    """Their values and Jacobians: `test_3_4_*`, unchanged."""
    documents = {path.stem: parse(json.loads(path.read_bytes())) for path in VALID}
    for document in documents.values():
        check(document, SCOPE)
    assert {name: expression_sha256(d) for name, d in documents.items()} == FIXTURE_SHA256


def test_ex4_the_catalogue_holds_the_code() -> None:
    entry = CATALOGUE.entry("expression_kind_mismatch")
    assert entry is not None and entry.complete
    assert list(entry.args) == ["pointer", "expected", "found"]


def test_ex5_a_constant_with_a_unit_stays_a_schema_refusal() -> None:
    body = _op("add", DT, {"c": 1.0, "unit": "K"})
    with pytest.raises(ExpressionRefusedError) as raised:
        parse(_doc(body, "temperature_difference"))
    assert raised.value.coded.code == "expression_invalid"
    assert dict(raised.value.coded.params) == {"pointer": "/body"}


# -- 3, 4. compiled rows against hand-written rows -----------------------------------------------


def _hex(value: Any) -> str:
    return float(value).hex()


def _rng(tag: str) -> random.Random:
    return random.Random(f"F6-WO3:{tag}")


def _contribution(model: Any, instance: str) -> tuple[Sheet, Any, Any]:
    sheet = Sheet()
    sheet.add(model, instance, {"inlet": ["S1"], "outlet": ["S2"]})
    unit, _ = sheet.units[0]
    decl = unit.model.declare(unit.binding)
    return sheet, decl, unit.model.contribute(decl, unit.wiring, None, "steady")


def _row(contribution: Any, row: str) -> Any:
    (found,) = (r.equation.build for r in contribution.rows if r.equation.equation_id == row)
    return found


def _heater() -> tuple[Callable[..., Any], dict[str, str], dict[str, float]]:
    """`std.heater`'s `htr_energy` builder, the fixture's names bound to its ids, and the
    molar-mass parameters (the hand-written row's constants, ADR D12 has no dimensioned
    constant: DECISION F6-WO3-3)."""
    sheet, _, contribution = _contribution(Heater(), "H1")
    into, out = stream(sheet.connections["S1"]), stream(sheet.connections["S2"])
    (duty,) = (v.vid for v in contribution.owned_variables)
    names = {"Q[duty]": duty, "h[inlet]": into.h, "h[outlet]": out.h}
    for side, view in (("in", into), ("out", out)):
        names.update(
            {f"n_{side}[{c}]": vid for c, vid in zip(COMPONENTS, view.amounts, strict=True)}
        )
    masses = {f"M[{c}]": m for c, m in zip(COMPONENTS, into.molar_masses, strict=True)}
    return _row(contribution, "htr_energy"), names, masses


def _heater_state(names: Mapping[str, str], rng: random.Random) -> dict[str, float]:
    state = {vid: rng.uniform(1e-3, 10.0) for name, vid in names.items() if name.startswith("n_")}
    state[names["Q[duty]"]] = rng.uniform(-1e6, 1e6)
    state[names["h[inlet]"]] = rng.uniform(-3e6, 3e6)
    state[names["h[outlet]"]] = rng.uniform(-3e6, 3e6)
    return state


def _jacobian_rows(problem: Any, x: np.ndarray, context: EvaluationContext) -> list[dict[int, str]]:
    jacobian = problem.jacobian(x, context)
    assert jacobian.status == "ok"
    rows: list[dict[int, str]] = [{} for _ in jacobian.row_ids]
    for column in range(len(jacobian.col_ids)):
        for offset in range(jacobian.indptr[column], jacobian.indptr[column + 1]):
            rows[jacobian.indices[offset]][column] = _hex(jacobian.data[offset])
    return rows


def test_3_4_heater_energy_row_bitwise_through_compile_problem() -> None:
    hand, names, masses = _heater()
    parameters = {f"expr~{name}": value for name, value in masses.items()}
    document = parse(_fixture("heater-energy"))
    built = compile_row(document, RowNames(names, {n: f"expr~{n}" for n in masses}, {}))
    variable_ids = tuple(sorted(names.values()))
    spec = ProblemSpec(
        label="f6wo3-heater",
        variable_ids=variable_ids,
        equations=(
            EquationSpec("hand", hand, "algebraic"),
            EquationSpec("expr", built, "algebraic"),
        ),
        parameter_ids=tuple(parameters),
        parameters=parameters,
    )
    problem = compile_problem(spec)
    context = EvaluationContext(
        model_version=problem.metadata.model_version,
        constants_sha256=problem.metadata.constants_sha256,
    )
    rng, deviation = _rng("heater"), 0.0
    for _ in range(STATES):
        state = _heater_state(names, rng)
        x = np.array([state[v] for v in variable_ids])
        residual = problem.residual(x, context)
        assert residual.status == "ok"
        hand_value, expr_value = residual.values
        assert _hex(expr_value) == _hex(hand_value)
        hand_row, expr_row = _jacobian_rows(problem, x, context)
        assert expr_row == hand_row and len(hand_row) == len(variable_ids)
        floats = hand(state, {}, {}, FloatAlgebra()), built(state, {}, parameters, FloatAlgebra())
        assert _hex(floats[1]) == _hex(floats[0])
        local = Values({n: state[v] for n, v in names.items()}, masses, {}, {}, {})
        deviation = max(deviation, abs(evaluate(document, local) - expr_value) / abs(expr_value))
    assert deviation <= 1e-14


def _point(amounts: Sequence[str], active: Sequence[str]) -> BoundPoint:
    symbols = {"T": "in.T", **{f"{s}.{q}": f"in.{s}.{q}" for s in SLOTS for q in ("v", "T", "x")}}
    return BoundPoint("in", SLOTS, frozenset(active), tuple(amounts), symbols)


class _Graph:
    """Two rows on the backend's MX graph as `compile_problem` builds it: a symbol per variable and
    per block output, the rows by `build(symbols, outputs, parameters, _CasadiAlgebra())`, value
    and Jacobian as `ca.Function`s of all symbols."""

    def __init__(
        self,
        builders: Sequence[Callable[..., Any]],
        variables: Sequence[str],
        point: BoundPoint,
        parameters: Mapping[str, float],
    ) -> None:
        self.variables = tuple(variables)
        self.outputs = tuple(sorted(set(point.symbols.values())))
        symbols = {name: ca.MX.sym(name) for name in self.variables}
        outputs = {name: ca.MX.sym(name) for name in self.outputs}
        o = PointOutputs(outputs, symbols, {"in": point})
        rows = ca.vertcat(*[b(symbols, o, parameters, _CasadiAlgebra()) for b in builders])
        argument = ca.vertcat(*symbols.values(), *outputs.values())
        self.value = ca.Function("value", [argument], [rows])
        self.jacobian = ca.Function("jacobian", [argument], [ca.jacobian(rows, argument)])
        self.point = point

    def compare(self, state: Mapping[str, float]) -> float:
        """Assert the two rows equal bit for bit, value and Jacobian; return the expression row's
        value."""
        argument = [state[n] for n in self.variables + self.outputs]
        value = np.asarray(self.value(argument)).ravel()
        jacobian = self.jacobian(argument)
        assert _hex(value[1]) == _hex(value[0])
        dense = np.asarray(ca.DM(jacobian).full())
        assert [_hex(v) for v in dense[1]] == [_hex(v) for v in dense[0]]
        rows, columns = ca.DM(jacobian).sparsity().get_triplet()
        stored = [{c for r, c in zip(rows, columns, strict=True) if r == k} for k in (0, 1)]
        assert stored[1] == stored[0]
        return float(value[1])

    def floats(self, state: Mapping[str, float]) -> tuple[Mapping[str, float], PointOutputs]:
        x = {n: state[n] for n in self.variables}
        return x, PointOutputs({n: state[n] for n in self.outputs}, x, {"in": self.point})


def _values(
    graph: _Graph, state: Mapping[str, float], names: Mapping[str, str], **extra: Any
) -> Values:
    """The evaluator's floats: raw outputs, and each slot's `n_p` as the handle computes it
    (`+0.0` at an inactive slot, whose outputs are labels)."""
    x, o = graph.floats(state)
    point = handle(o, "in")
    outputs: dict[tuple[str, str, str | None], float] = {("in", "T", None): state["in.T"]}
    amounts: dict[tuple[str, str], float] = {}
    for slot in SLOTS:
        amounts["in", slot] = float(point.amount(slot))
        for q in ("v", "T", "x"):
            outputs["in", q, slot] = state[f"in.{slot}.{q}"] if slot in graph.point.active else 0.0
    return Values(
        {n: x[v] for n, v in names.items()},
        extra.get("parameters", {}),
        outputs,
        amounts,
        extra.get("regimes", {}),
    )


def _point_state(graph: _Graph, rng: random.Random) -> dict[str, float]:
    state = {name: rng.uniform(1e-3, 10.0) for name in graph.variables}
    state.update({name: rng.uniform(0.05, 0.95) for name in graph.outputs})
    return state


@pytest.mark.parametrize("active", [SLOTS, SLOTS[:1]], ids=["both", "liquid-only"])
def test_3_4_pump_work_row_reads_o_and_p_bitwise(active: tuple[str, ...]) -> None:
    sheet, decl, contribution = _contribution(Pump(2.0e6, 0.75, "incompressible"), "P1")
    into, out = stream(sheet.connections["S1"]), stream(sheet.connections["S2"])
    (work,) = (v.vid for v in contribution.owned_variables)
    _, eta = decl.parameters
    names = {"W[work]": work, "P[inlet]": into.pressure, "P[outlet]": out.pressure}
    document = parse(_fixture("pump-work-incompressible"))
    built = compile_row(document, RowNames(names, {"eta": eta}, {}))
    parameters = dict(contribution.parameters)
    point = _point(into.amounts, active)
    graph = _Graph(
        (_row(contribution, "mch_work"), built), (*names.values(), *into.amounts), point, parameters
    )
    rng, deviation = _rng(f"pump:{active}"), 0.0
    for _ in range(STATES):
        state = _point_state(graph, rng)
        expr_value = graph.compare(state)
        x, o = graph.floats(state)
        hand, mine = (
            _row(contribution, "mch_work")(x, o, parameters, FloatAlgebra()),
            built(x, o, parameters, FloatAlgebra()),
        )
        assert _hex(mine) == _hex(hand)
        local = _values(graph, state, names, parameters={"eta": parameters[eta]})
        deviation = max(deviation, abs(evaluate(document, local) - expr_value) / abs(expr_value))
    assert deviation <= 1e-14


def _operators_by_hand(regime: str) -> Callable[..., Any]:
    """The `all-operators` fixture written as a row builder, in the document's operation order."""

    def row(x: Mapping[str, Any], o: Mapping[str, Any], p: Mapping[str, Any], a: Any) -> Any:
        point = handle(o, "in")
        first = a.exp(a.log(x["P_out"] / x["P_in"]) * 0.5)
        second = -(a.sqrt(p["x_a"]) ** 2.5)
        third = ((point.point_output("T") / p["T_ref"]) * -0.375) * point.raw("x", "LIQUID")
        fourth = point.raw("T", "VAPOR") / point.point_output("T") if regime == "present" else 1.0
        return ((first + second) + third) + fourth

    return row


@pytest.mark.parametrize("regime", ZERO_FLOW_VALUES)
def test_3_4_every_operator_bitwise(regime: str) -> None:
    names = {"P[inlet]": "P_in", "P[outlet]": "P_out"}
    document = parse(_fixture("all-operators"))
    built = compile_row(
        document, RowNames(names, {"x[a]": "x_a", "T_ref": "T_ref"}, {"zero_flow_form": regime})
    )
    rng, deviation = _rng(f"operators:{regime}"), 0.0
    for _ in range(STATES):
        parameters = {"x_a": rng.uniform(0.1, 4.0), "T_ref": rng.uniform(250.0, 500.0)}
        graph = _Graph(
            (_operators_by_hand(regime), built),
            ("P_in", "P_out"),
            _point(("P_in",), SLOTS),
            parameters,
        )
        state = _point_state(graph, rng)
        expr_value = graph.compare(state)
        x, o = graph.floats(state)
        floats = (
            _operators_by_hand(regime)(x, o, parameters, FloatAlgebra()),
            built(x, o, parameters, FloatAlgebra()),
        )
        assert _hex(floats[1]) == _hex(floats[0])
        local = _values(
            graph,
            state,
            names,
            parameters={"x[a]": parameters["x_a"], "T_ref": parameters["T_ref"]},
            regimes={"zero_flow_form": regime},
        )
        deviation = max(deviation, abs(evaluate(document, local) - expr_value) / abs(expr_value))
    assert deviation <= 1e-14


# -- 5. domain -----------------------------------------------------------------------------------


@pytest.mark.parametrize("op", ["log", "sqrt"])
def test_5_negative_argument_is_an_invalid_trial(op: str) -> None:
    document = parse(_doc(_op(op, {"v": "x[u]"})))
    built = compile_row(document, RowNames({"x[u]": "u"}, {}, {}))
    spec = ProblemSpec(
        label=f"f6wo3-{op}",
        variable_ids=("u",),
        equations=(EquationSpec("expr", built, "algebraic"),),
        parameter_ids=(),
        parameters={},
    )
    problem = compile_problem(spec)
    context = EvaluationContext(
        model_version=problem.metadata.model_version,
        constants_sha256=problem.metadata.constants_sha256,
    )
    assert problem.residual(np.array([2.0]), context).status == "ok"
    assert problem.residual(np.array([-2.0]), context).status == "invalid_trial_state"
    with pytest.raises(ValueError):
        built({"u": -2.0}, {}, {}, FloatAlgebra())
    with pytest.raises(ExpressionDomainError) as raised:
        evaluate(document, Values({"x[u]": -2.0}, {}, {}, {}, {}))
    assert raised.value.status == "invalid_trial_state"
    assert str(raised.value).startswith("/body:")


# -- 6. the evaluator's imports ------------------------------------------------------------------


def _imports(path: Path) -> Iterator[str]:
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            yield node.module or ""


def test_6_the_evaluator_imports_no_compiler() -> None:
    source = ROOT / "src" / "openflowsheet" / "expressions" / "evaluate.py"
    named = set(_imports(source))
    assert not {m for m in named if m.startswith("openflowsheet.compile")}
    assert "openflowsheet.expressions.compile" not in named
    probe = (
        "import sys, openflowsheet.expressions.evaluate\n"
        "print(sorted(m for m in sys.modules if m.startswith(('openflowsheet.compile', "
        "'openflowsheet.expressions.compile', 'casadi'))))"
    )
    loaded = subprocess.run(
        [sys.executable, "-c", probe], capture_output=True, text=True, check=True, cwd=ROOT
    )
    assert loaded.stdout.strip() == "[]"


def test_documents_are_frozen() -> None:
    document = parse(_fixture("pump-work-incompressible"))
    assert isinstance(document, Document)
    with pytest.raises(AttributeError):
        document.body = document.body  # type: ignore[misc]
