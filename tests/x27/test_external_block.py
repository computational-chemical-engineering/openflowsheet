"""The block of an external unit: names, cache, refusals, zero flow, ranges and differences (X27,
WO3; `docs/design/X27-external-models.md` sections 4.3, 5.2 (refusals), 5.4 and 7; gate G20)."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import numpy as np
import pytest
from external_sheets import (
    AT,
    CUT,
    FEED,
    GASES,
    SETS,
    STATE,
    C,
    Shift,
    conserved,
    filled,
    reactor,
    shift_block,
)

from openflowsheet.compile.spec import DomainError
from openflowsheet.registry.external import input_names
from openflowsheet.units_v2.external_block import (
    ExternalAnswer,
    ExternalAnswerError,
    ExternalBlock,
    ExternalCalls,
    ExternalInterface,
    ExternalPort,
    ExternalRefusal,
    Movable,
    Range,
)

AIR = ("O2", "N2")


class Linear:
    """Two feeds `a` and `b` of O2 and N2 into `one` and `two`, a duty and a parameter `s`: the
    share s of everything leaves by `two`. Keeps the questions; `say` replaces the answer."""

    def __init__(self, say: Any = None, slope: Any = None) -> None:
        self.say, self.slope = say, slope
        self.asked: list[tuple[Any, str]] = []

    def __call__(self, question: Any, purpose: str) -> ExternalAnswer:
        self.asked.append((question, purpose))
        if self.say is not None:
            return self.say(question, purpose)
        a, t_a, _, b, t_b, p_two, q, s = self.parts(question)
        n = a + b
        t = ((a.sum() * (t_a or 0.0) + b.sum() * (t_b or 0.0)) + 0.01 * q) / n.sum()
        y = [*(n * (1 - s)), t, *(n * s), t, p_two + 1e4 * s, p_two - 5.0]
        j = None if self.slope is None else self.slope(question)
        return ExternalAnswer("ok", y, j if purpose == "jacobian" else None)

    @staticmethod
    def parts(u: Any) -> Any:
        return np.array(u[:2]), u[2], u[3], np.array(u[4:6]), u[6], *u[7:10]


def linear(model: Any = None, **options: Any) -> ExternalBlock:
    """Inputs: a.n, a.T, a.P, b.n, b.T, two.P, Q, s; `b` and `one` return their pressures."""
    given: dict[str, Any] = {
        "unit": "R1",
        "ports": (
            ExternalPort("a", True, 2.0),
            ExternalPort("one", False, 2.0, pressure_given=False),
            ExternalPort("b", True, 5.0, pressure_given=False),
            ExternalPort("two", False, 2.0),
        ),
        "conserved": conserved([[1, 0], [0, 1]], AIR, "ON"),
        "parameters": (Movable("s", 0.25, 0.0, 1.0),),
        "duty": True,
        "linearizes": False,
    }
    interface = ExternalInterface(**given | options)
    return ExternalBlock("R1#ext", interface, ExternalCalls(model or Linear()))


U = [0.2, 0.8, 300.0, 2e5, 0.3, 0.7, 400.0, 1e5, 50.0, 0.25]


def refusal(block: ExternalBlock, u: Sequence[float]) -> ExternalRefusal:
    with pytest.raises(DomainError) as caught:
        block.values(u)
    assert isinstance(caught.value, ExternalRefusal)
    return caught.value


# -- names and the cache -----


def test_the_names_are_those_of_the_description() -> None:
    """u in the order of `registry.external.input_names`, y as section 4.2."""
    block = linear()
    ports = [
        {
            "name": port.name,
            "kind": "material",
            "direction": "inlet" if port.inlet else "outlet",
            "pressure": "given" if port.pressure_given else "returned",
        }
        for port in block.interface.ports
    ]
    document = {
        "components": [{"name": c} for c in AIR],
        "ports": ports,
        "duty_input": True,
        "parameters": [{"name": "s", "movable": True}, {"name": "fixed", "movable": False}],
    }
    assert list(block.input_ids) == input_names(document)
    assert block.output_ids == (
        *("one.n.O2", "one.n.N2", "one.T", "two.n.O2", "two.n.N2", "two.T"),
        *("one.P", "b.P"),
    )
    assert block.block_id == "R1#ext"
    assert block.jacobian_pattern() == tuple((i, j) for i in range(8) for j in range(10))


def test_values_of_a_closed_answer_are_the_models() -> None:
    assert linear().values(U) == pytest.approx(
        [0.375, 1.125, 350.25, 0.125, 0.375, 350.25, 102500.0, 99995.0], rel=1e-15
    )


def test_one_call_per_distinct_state() -> None:
    """The cache is exact: the next number is another state, -0.0 is 0.0."""
    model = Linear()
    block = linear(model)
    first = block.values(U)
    assert block.values(list(U)) == first
    assert len(model.asked) == 1
    block.values([np.nextafter(U[0], 1.0), *U[1:]])
    assert len(model.asked) == 2
    block.values([0.0, *U[1:]])
    block.values([-0.0, *U[1:]])
    assert len(model.asked) == 3
    assert [call.purpose for call in block.calls.made] == ["trial"] * 3
    assert block.calls.made[0].question == tuple(U)


def test_the_cache_belongs_to_the_calls() -> None:
    """Ruling 1: blocks of one run share answers; a verifier's own calls do not."""
    model = Linear()
    block = linear(model)
    ExternalBlock("R1#ext", block.interface, block.calls).values(U)
    block.values(U)
    assert len(model.asked) == 1
    ExternalBlock("R1#ext", block.interface, ExternalCalls(model)).values(U)
    assert len(model.asked) == 2


def test_a_derivative_is_asked_once_and_after_the_value() -> None:
    model = Shift(reactor)
    block = shift_block(model)
    block.jacobian([*FEED, *STATE])
    block.jacobian([*FEED, *STATE])
    assert [call.purpose for call in block.calls.made] == ["trial", "jacobian"]


# -- zero flow -----


def test_a_port_without_flow_has_no_temperature() -> None:
    """R3: `None` for its T, whose column of the derivative is 0 without a call."""
    model = Linear()
    block = linear(model)
    u = [*U[:4], 0.0, 0.0, 400.0, *U[7:]]
    block.values(u)
    assert model.asked[0][0] == (*U[:4], 0.0, 0.0, None, *U[7:])
    block.values([*u[:6], 0.0, *u[7:]])  # its T has no meaning, so this is the same question
    assert len(model.asked) == 1


def test_all_inlets_at_zero() -> None:
    """Section 5.4: no call; outlet 1 carries the feed, T and P are the first inlet's."""
    model = Linear()
    block = linear(model, call=(Range("a.n_total", 0.1, 5.0),))
    u = [0.0, 0.0, 300.0, 2e5, 0.0, -0.0, 400.0, 1e5, 50.0, 0.25]
    assert block.values(u) == (0.0, 0.0, 300.0, 0.0, 0.0, 300.0, 2e5, 2e5)
    j = np.zeros((8, 10))
    j[0, [0, 4]] = j[1, [1, 5]] = 1.0
    j[[2, 5], 2] = 1.0
    j[[6, 7], 3] = 1.0
    assert np.array_equal(filled(block, u), j)
    assert block.checked(u) is None
    assert block.data_left(u) == ()
    assert model.asked == []


@pytest.mark.parametrize("linearizes", [True, False])
def test_an_outlet_without_flow_may_have_no_temperature(linearizes: bool) -> None:
    """X27-WO3-1: it gets that of the first inlet with flow, so its row has a number. Its ranges are
    not judged."""

    def say(question: Any, purpose: str) -> ExternalAnswer:
        y = list(Linear()(question, purpose).y or ())
        y[5] = None
        j: list[list[Any]] = _exact_linear([*question[:2], 0.0, *question[3:]]).tolist()
        j[5] = [None] * 10
        return ExternalAnswer("ok", y, j if purpose == "jacobian" else None)

    u = [0.0, 0.0, 0.0, 2e5, *U[4:9], 0.0]
    limits = (Range("two.T", 0.0, 1.0),)
    block = linear(Linear(say), linearizes=linearizes, call=limits, data=limits)
    values = block.values(u)
    assert values[3:6] == (0.0, 0.0, 400.0)
    assert values[2] == 400.5
    assert filled(block, u)[5].tolist() == [float(i == 6) for i in range(10)]
    assert block.data_left(u) == ()


def test_a_port_that_refuses_zero_flow() -> None:
    block = linear(
        ports=(
            ExternalPort("a", True, 2.0),
            ExternalPort("b", True, 5.0, rests=False),
            ExternalPort("one", False, 2.0, pressure_given=False),
            ExternalPort("two", False, 2.0, pressure_given=False),
        )
    )
    left = refusal(block, [*U[:4], 0.0, 0.0, 400.0, 1e5, 50.0, 0.25]).left
    assert left == ("b.n_total", 0.0, 0.0)


# -- ranges -----


@pytest.mark.parametrize(
    ("limits", "left"),
    [
        (Range("a.n_total", 1.5, 5.0), (1.0, 1.5)),
        (Range("a.n_total", 0.1, 0.5), (1.0, 0.5)),
        (Range("a.T", 310.0, 500.0), (300.0, 310.0)),
        (Range("two.P", 0.0, 9e4), (1e5, 9e4)),
        (Range("b.x.O2", 0.0, 0.25), (0.3, 0.25)),
        (Range("a.n.N2/a.n.O2", 4.5, 9.0), (4.0, 4.5)),
        (Range("s", 0.3, 1.0), (0.25, 0.3)),
    ],
)
def test_a_state_outside_the_call_range(limits: Range, left: tuple[float, float]) -> None:
    """R7: refused without a call, and counted once per state for `external_range_limits`."""
    model = Linear()
    block = linear(model, call=(limits,))
    for _ in range(2):
        found = refusal(block, U).left
        assert found is not None
        assert found.quantity == limits.quantity
        assert (found.value, found.limit) == pytest.approx(left, rel=1e-15)
    assert model.asked == []
    assert block.refused_ranges == {(limits.quantity, left[1]): 1}
    moved = [U[0] * 1.001, *U[1:]]
    refusal(block, moved)
    assert block.refused_ranges == {(limits.quantity, left[1]): 2}


def test_a_range_includes_its_ends_and_a_parameter_has_its_own() -> None:
    ends = (Range("a.T", 300.0, 300.0), Range("a.n.N2/a.n.O2", 4.0, 4.0), Range("s", 0.25, 0.5))
    linear(call=ends).values(U)
    left = refusal(linear(), [*U[:-1], 1.5]).left
    assert left == ("s", 1.5, 1.0)


def test_a_ratio_to_an_absent_component() -> None:
    block = linear(call=(Range("a.n.N2/a.n.O2", 0.0, 9.0),))
    left = refusal(block, [0.0, *U[1:]]).left
    assert left == ("a.n.N2/a.n.O2", float("inf"), 9.0)


def test_a_range_of_a_port_without_flow_is_not_judged() -> None:
    names = ("b.n_total", "b.T", "b.x.O2", "b.n.N2/b.n.O2")
    block = linear(call=tuple(Range(name, 1e-3, 2e-3) for name in names))
    block.values([*U[:4], 0.0, 0.0, 0.0, *U[7:]])


def test_a_range_of_an_outlet_is_judged_on_the_answer() -> None:
    model = Linear()
    left = refusal(linear(model, call=(Range("one.T", 0.0, 340.0),)), U).left
    assert left == ("one.T", 350.25, 340.0)
    assert len(model.asked) == 1


@pytest.mark.parametrize(("name", "at"), [("a.T", 2), ("a.P", 3)])
@pytest.mark.parametrize("value", [0.0, -1.0])
def test_n5_a_flowing_stream_has_a_temperature_and_a_pressure_above_0(
    name: str, at: int, value: float
) -> None:
    """Refused by the block itself, also without a range: the model is not asked."""
    model = Linear()
    u = [*U[:at], value, *U[at + 1 :]]
    left = refusal(linear(model), u).left
    assert left == (name, value, 0.0)
    assert model.asked == []


def test_the_data_ranges_refuse_nothing() -> None:
    limits = (Range("a.T", 310.0, 500.0), Range("two.x.O2", 0.5, 1.0), Range("one.T", 0.0, 400.0))
    block = linear(data=limits)
    block.values(U)
    found = block.data_left(U)
    assert [(left.quantity, left.limit) for left in found] == [("a.T", 310.0), ("two.x.O2", 0.5)]
    assert block.refused_ranges == {}


def test_a_range_of_an_unknown_name() -> None:
    with pytest.raises(ValueError, match="no input or output 'c.T'"):
        linear(call=(Range("c.T", 0.0, 1.0),))


# -- answers that are refused, and faults -----


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), -1e-20])
def test_an_input_that_no_model_gets(bad: float) -> None:
    model = Linear()
    refusal(linear(model), [bad, *U[1:]])
    assert model.asked == []


def test_an_answer_that_is_not_ok() -> None:
    def out(question: Any, purpose: str) -> ExternalAnswer:
        return ExternalAnswer("out_of_range", quantity="a.T")

    block = linear(Linear(out))
    assert refusal(block, U).left == ("a.T", None, None)
    assert block.refused_ranges == {("a.T", None): 1}
    for status in ("not_converged", "failed"):
        model = Linear(lambda q, p, s=status: ExternalAnswer(s, message="the burner is out"))
        found = refusal(linear(model), U)
        assert str(found) == f"R1: the model is {status}: the burner is out"
        assert (found.left, found.coded) == (None, None)


def _answer(**changes: Any) -> Linear:
    def say(question: Any, purpose: str) -> ExternalAnswer:
        y = list(Linear()(question, purpose).y or ())
        for at, value in changes.items():
            y[int(at[1:])] = value
        return ExternalAnswer("ok", y)

    return Linear(say)


def test_an_answer_that_breaks_the_contract() -> None:
    short = Linear(lambda q, p: ExternalAnswer("ok", [1.0] * 7))
    with pytest.raises(ExternalAnswerError, match="7 numbers for 8 outputs"):
        linear(short).values(U)
    for bad in (float("nan"), float("inf"), None):
        with pytest.raises(ExternalAnswerError, match=r"one.P is not a finite number"):
            linear(_answer(y6=bad)).values(U)
    with pytest.raises(ExternalAnswerError, match=r"two.T is not a finite number"):
        linear(_answer(y5=float("nan"))).values(U)
    with pytest.raises(ExternalAnswerError, match=r"two.T of a stream is null"):
        linear(_answer(y5=None)).values(U)
    assert not issubclass(ExternalAnswerError, DomainError)


def test_a_negative_flow() -> None:
    """R2: below -1e-13 of the total refused, roundoff is 0."""
    coded = refusal(linear(_answer(y3=-3e-13)), U).coded
    assert coded is not None
    assert (coded.code, dict(coded.params)) == (
        "external_negative_flow",
        {"unit": "R1", "outlet": "two", "component": "O2", "value": "-3e-13"},
    )
    block = linear(_answer(y0=0.5, y3=-1.9e-13))  # the total is 2 mol/s
    assert block.values(U)[3] == 0.0


# G20: the wrong models of `refusals`; `measured.txt`, lines H2


def _table(flows: Any, rows: str, components: tuple[str, ...], defect: float) -> ExternalBlock:
    """A model that gives `flows` (m, C) whatever it is asked."""
    flows = np.atleast_2d(flows)
    y = [v for row in flows for v in (*row, 600.0)] + [1e5] * len(flows)
    outlets = (ExternalPort(f"out{j + 1}", False, 1.0, False) for j in range(len(flows)))
    interface = ExternalInterface(
        unit="R1",
        ports=(ExternalPort("feed", True, 1.0), *outlets),
        conserved=conserved(SETS[rows], components),
        defect=defect,
    )
    return ExternalBlock("R1#ext", interface, ExternalCalls(lambda q, p: ExternalAnswer("ok", y)))


def verdict(block: ExternalBlock, n: Any) -> tuple[str, str]:
    """("accepted", components noticed) or (code, the row or component named)."""
    u = [*n, 600.0, 1e5]
    try:
        block.values(u)
    except ExternalRefusal as refused:
        assert refused.coded is not None
        params = refused.coded.params
        return refused.coded.code, params.get("row", params.get("component", ""))
    checked = block.checked(u)
    assert checked is not None
    return "accepted", " ".join(name for name, _, _ in checked.tests.noticed)


GAS = "CHONS: CO H2O CO2 H2 N2 H2S"


@pytest.mark.parametrize(
    ("trace", "lost", "expected"),
    [
        (0.02, 2e-5, ("external_balance_defect", "N")),
        (1e-6, 1e-4, ("external_balance_defect", "N")),
        (1e-9, 1e-2, ("external_balance_defect", "N")),
        (1e-11, 0.05, ("accepted", "")),  # within what step 0 can have removed
        (1e-12, 0.9, ("external_balance_defect", "N")),
    ],
)
def test_a_model_that_loses_its_inert(trace: float, lost: float, expected: Any) -> None:
    n = FEED.copy()
    n[4] = trace
    f = reactor(n)
    f[:, 4] *= 1 - lost
    assert verdict(_table(f, GAS, GASES, 1e-5), n) == expected


def test_what_no_sum_can_see() -> None:
    """A CO slip 4.5 times too high, and half of the permeate in the retentate: both accepted."""
    exact, half = reactor(FEED), reactor(FEED, rate=1.5)
    assert half[0][0] / exact[0][0] == pytest.approx(4.5, abs=0.05)
    moved = np.array([exact[0] + 0.5 * exact[1], 0.5 * exact[1]])
    for flows in (half, moved):
        assert verdict(_table(flows, GAS, GASES, 1e-5), FEED) == ("accepted", "")


@pytest.mark.parametrize(
    ("total", "trace", "share"),
    [(4.12, 1e-15, 0.0), (4.12, 2e-12, 0.02), (4.12, 2e-12, 0.15), (4.12, 1e-8, 4e-5)]
    + [(1e4, 5e-10, 0.0)],
)
def test_an_exact_model_at_a_trace(total: float, trace: float, share: float) -> None:
    """DC2's 5a."""
    n = FEED * total / 4.12
    n[4] = trace
    f = reactor(n, cut=np.where(np.arange(C) == 4, share, CUT))
    assert verdict(_table(f, GAS, GASES, 1e-5), n) == ("accepted", "")


@pytest.mark.parametrize(
    ("trace", "expected"),
    [(1e-3, ("accepted", "H2")), (1e-4, ("accepted", "H2"))]
    # at 1e-12 the C2H6 that the model made from nothing is what the correction takes away
    + [(1e-5, ("external_correction_limit", "H2")), (1e-12, ("external_correction_limit", "C2H6"))],
)
def test_a_trace_that_takes_the_whole_defect(trace: float, expected: Any) -> None:
    """Olefins with 1e-6 of the hydrogen open, which is within delta (5.2, "How large")."""
    n = np.array([trace, 1.0, 0.5, 0.0])
    lost = 0.5e-6 * float(np.array(SETS["CH: H2 C2H4 C3H6 C2H6"][1]) @ n)
    off = np.array([-lost, 0, 0, 0]) if trace >= 1e-5 else np.array([0, -1, 0, 1]) * lost
    gases = ("H2", "C2H4", "C3H6", "C2H6")
    block = _table(n + off, "CH: H2 C2H4 C3H6 C2H6", gases, 1.0001e-6)
    assert verdict(block, n) == expected
    checked = block.checked([*n, 600.0, 1e5])
    assert checked is not None
    if expected[0] == "accepted":
        (_, relative, amount), *_ = checked.tests.noticed
        assert relative == pytest.approx({1e-3: 3.5e-3, 1e-4: 3.6e-2}[trace], rel=0.02)
        assert amount == pytest.approx(relative * (trace - lost), rel=1e-9)


@pytest.mark.parametrize("trace", [1e-14, 0.0])
def test_a_defect_that_a_passed_or_absent_trace_cannot_take(trace: float) -> None:
    n = np.array([trace, 1.0, 0.5, 0.0])
    lost = 0.5e-6 * 7.0
    gases = ("H2", "C2H4", "C3H6", "C2H6")
    flows = n + np.array([0, -1, 0, 1]) * lost
    block = _table(flows, "CH: H2 C2H4 C3H6 C2H6", gases, 1.0001e-6)
    assert verdict(block, n)[0] == "external_correction_limit"


def test_a_row_that_is_zero_in_the_feed() -> None:
    """The row CO2 - H2 of a shift reactor: the defect is taken over the larger of both sides."""
    rows, n = "shift only: CO H2O CO2 H2", np.array([1.0, 3.0, 0.05, 0.05])
    f = (n + 0.9 * np.array([-1, -1, 1, 1])) * (1 + 1e-6 * np.array([0, 0, 1, -1]))
    block = _table(f, rows, ("CO", "H2O", "CO2", "H2"), 1.0001e-6)
    assert verdict(block, n) == ("accepted", "")


def test_what_the_projection_cannot_close() -> None:
    """A component that the model makes vanish, above the dust: the row stays open. A defect bound
    of 1 lets it reach the third test."""
    interface_rows = conserved([[1, 0], [0, 1]], AIR, "ON")
    block = linear(_answer(y1=0.0, y4=0.0), conserved=interface_rows, defect=1.0)
    coded = refusal(block, U).coded
    assert coded is not None
    assert dict(coded.params) == {"unit": "R1", "row": "N", "value": "1.5 mol/s"}
    checked = block.checked(U)
    assert checked is not None
    assert checked.tests.defect.passes
    assert checked.tests.left_open == ("N", 1.5, pytest.approx(3.1e-10, rel=1e-3))


# -- differences and typical values -----


def _exact_linear(u: Any) -> Any:
    """d(y)/du of `Linear` at U, by hand."""
    a, t_a, _, b, t_b, _, q, s = Linear.parts(u)
    total = float(a.sum() + b.sum())
    t = (a.sum() * t_a + b.sum() * t_b + 0.01 * q) / total
    j = np.zeros((8, 10))
    j[[0, 1], [0, 1]] = j[[0, 1], [4, 5]] = 1 - s
    j[[3, 4], [0, 1]] = j[[3, 4], [4, 5]] = s
    j[:2, 9], j[3:5, 9] = -(a + b), a + b
    for row in (2, 5):
        j[row, [0, 1]], j[row, [4, 5]] = (t_a - t) / total, (t_b - t) / total
        j[row, 2], j[row, 6] = a.sum() / total, b.sum() / total
        j[row, 8] = 0.01 / total
    j[6, [7, 9]], j[7, 7] = (1.0, 1e4), 1.0
    return j


def test_differences_where_the_model_gives_no_derivative() -> None:
    """Forward steps 2 sqrt(eps') max(|u_i|, typical_i), with the typical values of section 7."""
    model = Linear()
    block = linear(model, repeatability=1e-6)
    got = filled(block, U)
    exact = _exact_linear(U)
    nominal = np.array([1, 1, 300, 1, 1, 300, 1e5, 1e5])
    size = np.array([1, 1, 300, 1e5, 1, 1, 300, 1e5, 1e3, 1])
    assert np.abs((got - exact) * size / nominal[:, None]).max() < 2e-3
    steps = [q[i] - U[i] for i, (q, _) in enumerate(model.asked[1:])]
    typical = [0.1, 0.1, 300.0, 2e5, 0.1, 0.1, 400.0, 1e5, 7e3, 0.25]
    moved = [max(abs(u), t) for u, t in zip(U, typical, strict=True)]
    assert steps == pytest.approx([2e-3 * v for v in moved], rel=1e-9)
    assert [p for _, p in model.asked] == ["trial"] + ["difference"] * 10


def test_typical_values_off_the_feed() -> None:
    """A small port counts by its nominal flow, the description's own value comes first, a
    parameter without a default by its range; the repeatability is at least 1e-8."""
    model = Linear()
    options = {
        "typical": {"a.n.O2": 0.5, "a.T": 7000.0, "two.P": 9e5},
        "parameters": (Movable("s", None, 0.0, 40.0),),
    }
    u = [1e-4, 2e-4, 300.0, 10.0, 1.0, 1.0, 200.0, 1e5, 0.0, 0.0]
    filled(linear(model, **options), u)
    steps = [q[i] - u[i] for i, (q, _) in enumerate(model.asked[1:])]
    typical = [0.5, 0.02, 7000.0, 1e3, 1.0, 1.0, 300.0, 9e5, 7e3, 0.4]
    assert steps == pytest.approx([2e-4 * v for v in typical], rel=1e-6)


def test_the_typical_duty_is_at_least_the_duty_itself() -> None:
    """Section 7: max(|Q|, 1e3 J/mol times the nominal flow of the inlets)."""
    for duty, expected in ((50.0, 7e3), (-7e3, 7e3), (-2e6, 2e6)):
        u = np.array([*U[:8], duty, U[9]])
        assert linear()._typical(u)[8] == expected  # noqa: SLF001


def test_a_difference_turns_round_at_the_end_of_a_range() -> None:
    model = Linear()
    block = linear(model, parameters=(Movable("s", 0.25, 0.0, 0.25),))
    got = filled(block, U)
    assert got[0, 9] == pytest.approx(-0.5, rel=1e-9)
    assert model.asked[-1][0][9] == pytest.approx(0.25 * (1 - 2e-4), rel=1e-12)
    assert block.refused_ranges == {}  # no trial of the solver


def test_a_difference_without_room() -> None:
    block = linear(call=(Range("a.T", 300.0, 300.0),))
    block.values(U)
    with pytest.raises(ExternalRefusal, match=r"a.T = 300.06 is outside"):
        block.jacobian(U)


@pytest.mark.parametrize(
    ("label", "limits", "expected"),
    [(0.0, None, 300.0), (350.0, None, 350.0), (0.0, (400.0, 500.0), 400.0)]
    + [(0.0, (200.0, 250.0), 250.0)],
)
def test_a_difference_that_starts_a_stream(label: float, limits: Any, expected: float) -> None:
    """X27-WO3-2: the stream that the step makes gets a temperature that the model takes."""
    model = Linear()
    block = linear(model, call=() if limits is None else (Range("b.T", *limits),))
    u = [*U[:4], 0.0, 0.0, label, *U[7:]]
    got = filled(block, u)
    step = 2e-4 * 0.01 * 5.0  # of the port's nominal flow
    assert [q[6] for q, _ in model.asked if q[4] or q[5]] == [expected, expected]
    assert model.asked[5][0][4] == pytest.approx(step, rel=1e-12)
    assert got[[0, 3], 4] == pytest.approx([0.75, 0.25], rel=1e-6)


def test_a_stream_that_no_small_step_can_start() -> None:
    """X27-WO3-2: below 0.1 mol/s of `b` the model is not called, so there is no derivative. The
    projection closes the balance: O2 leaves as the O2 of `a` does, and N2, absent, passes on."""
    block = linear(call=(Range("b.n_total", 0.1, 5.0),))
    u = [1.0, 0.0, *U[2:4], 0.0, 0.0, 0.0, *U[7:]]
    got = filled(block, u)
    expected = np.array([[0.75, 0], [0, 1], [0.25, 0], [0, 0]])
    assert got[[0, 1, 3, 4]][:, [4, 5]] == pytest.approx(expected, rel=1e-12)
    assert block.replaced_columns(u) == ("b.n.N2",)
    assert not got[[2, 5, 6, 7]][:, [4, 5]].any()


def test_null_columns_are_filled_by_differences() -> None:
    """Section 7: the model offers the duty and the parameter only."""

    def slope(u: Any) -> Any:
        given: list[list[Any]] = _exact_linear(u).tolist()
        return [[v if i >= 8 else None for i, v in enumerate(row)] for row in given]

    model = Linear(slope=slope)
    got = filled(linear(model, linearizes=True), U)
    exact = _exact_linear(U)
    assert np.array_equal(got[[2, 5, 6, 7]][:, 8:], exact[[2, 5, 6, 7]][:, 8:])
    size = np.array([1, 1, 300, 1e5, 1, 1, 300, 1e5, 1e3, 1])
    nominal = np.array([1, 1, 300, 1, 1, 300, 1e5, 1e5])
    assert np.abs((got - exact) * size / nominal[:, None]).max() < 2e-4
    assert [p for _, p in model.asked] == ["trial", "jacobian"] + ["difference"] * 8


@pytest.mark.parametrize("row", [2, 5])
def test_an_outlet_that_flows_has_a_derivative_of_its_temperature(row: int) -> None:
    """Review 2, N2: `null` there was read as 0."""

    def slope(u: Any) -> Any:
        given: list[list[Any]] = _exact_linear(u).tolist()
        given[row][1] = None
        return given

    with pytest.raises(ExternalAnswerError, match="a derivative is not finite") as found:
        linear(Linear(slope=slope), linearizes=True).jacobian(U)
    assert dict(found.value.coded.params)["reason"] == "j_not_finite"


@pytest.mark.parametrize(
    ("given", "words"),
    [
        ([[0.0] * 10] * 7, "the derivative is not"),
        ([[0.0] * 10] * 7 + [[None] + [0.0] * 9], "a derivative is not finite"),
        ([[0.0] * 10] * 7 + [[float("nan")] + [0.0] * 9], "a derivative is not finite"),
    ],
)
def test_a_derivative_that_breaks_the_contract(given: Any, words: str) -> None:
    with pytest.raises(ExternalAnswerError, match=words):
        linear(Linear(slope=lambda u: given), linearizes=True).jacobian(U)


def test_the_derivative_of_a_refused_state_is_refused() -> None:
    with pytest.raises(ExternalRefusal):
        linear(_answer(y1=0.0, y4=0.0)).jacobian(U)


def test_replaced_columns_are_named() -> None:
    """Step 3: N2 enters by `a` and the model's derivative lets none of it out."""

    class Deaf(Shift):
        def slope(self, n: Any) -> Any:
            df = super().slope(n)
            df[:, 4, 4] = 0.0
            return df

    u = [*(FEED * (np.arange(C) != 4)), *STATE]
    block = shift_block(Deaf(reactor))
    assert block.replaced_columns(u) == ("feed.n.N2",)
    column = filled(block, u)[AT, 4].reshape(2, C)
    assert column.tolist() == [[0, 0, 0, 0, 1.0, 0], [0] * C]
    assert shift_block(Shift(reactor)).replaced_columns(u) == ()


@pytest.mark.parametrize(
    ("options", "words"),
    [
        ({"ports": (ExternalPort("a", True, 1.0),)}, "an inlet and an outlet"),
        ({"parameters": (Movable("s", None, 1.0, 1.0),)}, "no typical value above 0 for s"),
        ({"typical": {"a.T": 0.0}}, "no typical value above 0 for a.T"),
    ],
)
def test_an_interface_that_is_not_one(options: dict[str, Any], words: str) -> None:
    with pytest.raises(ValueError, match=words):
        linear(**options)


def test_rows_that_do_not_fit_the_components() -> None:
    with pytest.raises(ValueError, match="the conserved rows are not 1 by 2"):
        conserved([[1, 0, 0]], AIR, "O")
