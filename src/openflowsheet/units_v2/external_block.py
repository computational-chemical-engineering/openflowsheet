"""The block of an external unit (ADR 0084; `docs/design/X27-external-models.md`, sections 5.2,
5.4 and 7): it asks a model, closes the answer on the conserved rows, and gives the derivative of
that closed answer.

`ExternalBlock` is a `compile.spec.PropertyBlock` over an `ExternalInterface` (names, order, ranges
and bounds of the connected unit) and an `ExternalCalls` (the model with its cache). The model is a
callable `(question, purpose) -> ExternalAnswer`: no process, file or environment is known here. The
question is u (design note 4.2) with `None` for the temperature of a port without flow; with the
purpose `jacobian` the answer also holds dy/du.

**One function.** Answers are kept under the exact question, in the `ExternalCalls`, never rounded.
Two units, or a solver and a verifier, that must not share answers get an `ExternalCalls` each.

**The projection** (`project`, `project_derivative`; the steps 0 to 3 of 5.2). A flow below
`ROUNDOFF` of the answer's total is exactly 0 and so is its derivative; each other flow n_jc is
f_jc (1 + a_c . lambda), so that the outlets carry A n of the inlets, and its derivative dp has
A sum_j dp_j = A dn for any df. An input by which nothing that enters is let out passes to the
outlet with the largest flow. `judge` forms the three tests of a call.

**Refusals** are `ExternalRefusal`, a `DomainError`, so a refused trial: a state outside a `call`
range, an answer that is not `ok`, a negative flow, one of the three tests. An answer that breaks
the contract (a wrong length, a number that is not finite) is an `ExternalAnswerError`, an
`ExternalFault`: a fault of the model's side, which ends the run and is no refused trial.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from functools import cached_property
from typing import Final, Literal, NamedTuple, NoReturn

import numpy as np
import numpy.typing as npt

from openflowsheet.compile.spec import BlockFailedError, DomainError
from openflowsheet.registry.tokens import Coded

__all__ = [
    "BalanceTest",
    "BalanceTests",
    "Checked",
    "Conserved",
    "ExternalAnswer",
    "ExternalAnswerError",
    "ExternalBlock",
    "ExternalCall",
    "ExternalCalls",
    "ExternalFault",
    "ExternalInterface",
    "ExternalModel",
    "ExternalPort",
    "ExternalRefusal",
    "Inputs",
    "Movable",
    "Projected",
    "Range",
    "RangeLeft",
    "judge",
    "project",
    "project_derivative",
]

Array = npt.NDArray[np.float64]
Mask = npt.NDArray[np.bool_]
Question = tuple[float | None, ...]
Purpose = Literal["trial", "difference", "jacobian"]

#: d of section 5.2: the roundoff that a model may have, as a share of its total outlet flow.
ROUNDOFF: Final = 1e-13
#: The largest relative correction of a flow, and the one from which the user is told.
CORRECTION_LIMIT: Final = 0.1
CORRECTION_NOTICE: Final = 1e-3
#: What the projection may leave open: mol/s, and as a share of the row's own flow.
OPEN_FLOW: Final = 3.1e-10
OPEN_SHARE: Final = 1e-14
#: Step 3: what a column of the derivative may leave open before it is replaced.
OPEN_COLUMN: Final = 1e-12
#: The cut-off of the pseudo-inverse, on rows of norm 1.
RANK_CUT: Final = 1e-12
#: Section 7: the smallest repeatability that a difference step is made for, and the typical values.
LEAST_REPEATABILITY: Final = 1e-8
TYPICAL_TEMPERATURE: Final = 300.0
TYPICAL_PRESSURE: Final = 1e3
TYPICAL_MOLAR_HEAT: Final = 1e3
PORT_SHARE: Final = 0.1
NOMINAL_SHARE: Final = 0.01


class ExternalRefusal(DomainError):  # noqa: N818 - a refused trial, as `DomainError`
    """A state that the unit does not take. `coded` is the typed reason where there is one; `left`
    the range that the state leaves."""

    def __init__(
        self, message: str, *, coded: Coded | None = None, left: RangeLeft | None = None
    ) -> None:
        super().__init__(message)
        self.coded = coded
        self.left = left


class ExternalFault(BlockFailedError):  # noqa: N818 - named for what it is, as its kin
    """The model's side has failed, and no other state can help."""

    def __init__(self, coded: Coded, words: str) -> None:
        super().__init__(coded, f"{_call_text(coded)}: {words}")


class ExternalAnswerError(ExternalFault):
    """An answer that is no answer of the contract (section 4.2); `reason` is a short name."""

    def __init__(self, unit: str, reason: str, words: str) -> None:
        super().__init__(Coded("external_answer_invalid", {"unit": unit, "reason": reason}), words)


# ---------------------------------------------------------------------------------------------
# The projection


@dataclass(frozen=True)
class Conserved:
    """The conserved rows A, of full row rank on the unit's components: `matrix[e, c]`."""

    rows: tuple[str, ...]
    components: tuple[str, ...]
    matrix: Array

    def __post_init__(self) -> None:
        shape = (len(self.rows), len(self.components))
        if self.matrix.shape != shape:
            raise ValueError(f"the conserved rows are not {shape[0]} by {shape[1]}")

    @cached_property
    def size(self) -> Array:
        return np.abs(self.matrix)

    @cached_property
    def row_size(self) -> Array:
        """sum_c |A_ec| of each row."""
        total: Array = self.size.sum(1)
        return total

    @cached_property
    def room(self) -> Array:
        """kappa_c: the largest sum_c' |A_ec'| / |A_ec| over the rows that hold c."""
        ratio = np.divide(
            self.row_size[:, None], self.size, out=np.zeros_like(self.size), where=self.size > 0
        )
        largest: Array = ratio.max(0)
        return largest


class Inputs(NamedTuple):
    """What the projection knows of the k inputs. `feed` (C, k): the change dn of the inlet flows
    with each; `absent` (k): it is a component flow that is 0 now; `typical` (k) > 0."""

    feed: Array
    absent: Mask
    typical: Array


class Projected(NamedTuple):
    """One closed answer. `closed` (m, C): the flows p; `factor` (C): w; `flows` (m, C): the
    model's after step 0; `correction` (C): q; `own` (C): the part of q that step 0 caused;
    `passed` (C): the components of step 0 (c); `total`: the sum of the model's flows; `outlet`:
    the one that takes what passes."""

    closed: Array
    factor: Array
    flows: Array
    correction: Array
    own: Array
    passed: Mask
    total: float
    outlet: int


def _least(matrix: Array, root: Array, right: Array) -> Array:
    """q = s v (C, k) with v the smallest solution of (A diag s) v = right (r, k), in two passes."""
    scaled, root = matrix * root, root[:, None]
    norm = np.linalg.norm(scaled, axis=1)
    norm = np.where(norm > 0, norm, 1.0)
    inverse = np.linalg.pinv(scaled / norm[:, None], rcond=RANK_CUT)
    first = root * (inverse @ (right / norm[:, None]))
    rest = right - matrix @ first
    found: Array = first + root * (inverse @ (rest / norm[:, None]))
    return found


def _ratio(above: Array, below: Array) -> Array:
    """above / below, 0 where `below` is 0."""
    wide = np.broadcast_to(below, above.shape)
    return np.divide(above, wide, out=np.zeros_like(above), where=wide > 0)


def _unclosed(correction: Array, flow: Array) -> npt.NDArray[np.bool_]:
    """The components that would get a flow of 0 or less: each keeps its flow, and the rows stay
    open by its correction, which the limit of a correction holds near the roundoff (X27-DC3)."""
    return (flow > 0) & (correction <= -flow)


def project(conserved: Conserved, answer: Array, feed: Array) -> Projected:
    """The answer f (m, C) closed on the inlet flows n (C): A sum_j p_j = A n (steps 0 and 1),
    but for the components of `_unclosed`."""
    matrix = conserved.matrix
    total = float(answer.sum())
    flows = np.where(np.abs(answer) > ROUNDOFF * total, answer, 0.0)
    outlet = int(np.argmax(flows.sum(1)))
    dust = len(flows) * ROUNDOFF * total
    passed = (flows.sum(0) == 0) & (feed > 0) & (feed <= dust * conserved.room)
    flows[outlet, passed] = feed[passed]
    flow = flows.sum(0)
    # from the differences: A n - A F has the roundoff of the large flows, which a trace then takes
    right = np.column_stack([matrix @ (feed - flow), matrix @ (answer.sum(0) - flow)])
    correction, own = _least(matrix, np.sqrt(flow), right).T
    factor = np.where(_unclosed(correction, flow), 1.0, 1.0 + _ratio(correction, flow))
    return Projected(flows * factor, factor, flows, correction, own, passed, total, outlet)


def _cleaned(got: Projected, change: Array, inputs: Inputs) -> Array:
    """Step 0 (b) and (c) for df: 0 for a flow that is 0, unless an absent input lets it enter;
    a component that passes has the derivative of its inlet flow."""
    enters = inputs.absent & (change * inputs.typical > ROUNDOFF * got.total)
    kept = np.where((got.flows == 0)[:, :, None] & ~enters, 0.0, change)
    kept[:, got.passed] = 0.0
    kept[got.outlet, got.passed] = inputs.feed[got.passed]
    return kept


def _corrections(conserved: Conserved, flow: Array, entering: Array, right: Array) -> Array:
    """q (C, k) for each input: the weights are the flows, and `entering` for an absent component.
    The inputs by which nothing absent enters share one factorisation."""
    found = np.zeros_like(entering)
    plain = ~entering.any(0)
    if plain.any():
        found[:, plain] = _least(conserved.matrix, np.sqrt(flow), right[:, plain])
    for i in np.flatnonzero(~plain):
        root = np.sqrt(flow + entering[:, i])
        found[:, i] = _least(conserved.matrix, root, right[:, [i]])[:, 0]
    return found


def project_derivative(
    conserved: Conserved,
    got: Projected,
    change: Array,
    inputs: Inputs,
) -> tuple[Array, tuple[int, ...]]:
    """dp (m, C, k) for the model's df `change` (m, C, k), and the inputs that step 3
    replaced."""
    matrix, flow = conserved.matrix, got.flows.sum(0)
    there = flow > 0
    change = _cleaned(got, change, inputs)
    size = np.abs(change).sum(0)
    target = matrix @ inputs.feed
    right = target - matrix @ (got.factor[:, None] * change.sum(0))
    entering = np.where(there[:, None], 0.0, ROUNDOFF * inputs.typical * size)
    correction = _corrections(conserved, flow, entering, right)
    share = np.where(
        there[None, :, None], _ratio(got.flows, flow)[:, :, None], _ratio(np.abs(change), size)
    )
    closed = got.factor[None, :, None] * change + share * correction[None]
    gap = np.abs(matrix @ closed.sum(0) - target).max(0)
    replaced = np.flatnonzero(gap > OPEN_COLUMN * (1.0 + conserved.row_size.max() * size.max(0)))
    closed[:, :, replaced] = 0.0
    closed[got.outlet][:, replaced] = inputs.feed[:, replaced]
    return closed, tuple(int(i) for i in replaced)


class BalanceTest(NamedTuple):
    """One test of a call at the row or component with the largest value over its limit."""

    at: str
    value: float
    limit: float

    @property
    def passes(self) -> bool:
        return self.value <= self.limit


class BalanceTests(NamedTuple):
    """The three tests of section 5.2. `correction` is `None` when no component flows; `noticed`
    holds (component, |q_c| / F_c, |q_c|) of each correction that the user is told about."""

    defect: BalanceTest
    correction: BalanceTest | None
    left_open: BalanceTest
    noticed: tuple[tuple[str, float, float], ...]


def _worst(names: Sequence[str], value: Array, limit: Array) -> BalanceTest:
    beyond = np.divide(
        value, limit, out=np.where(value > 0, np.inf, 0.0), where=np.asarray(limit > 0)
    )
    k = int(np.argmax(beyond))
    return BalanceTest(names[k], float(value[k]), float(limit[k]))


def judge(
    conserved: Conserved,
    answer: Array,
    feed: Array,
    got: Projected,
    defect: float,
) -> BalanceTests:
    """The three tests of the answer f `answer` (m, C) with the model's bound delta `defect`; each
    limit has the allowance for what step 0 can have removed."""
    matrix, size, components = conserved.matrix, conserved.size, conserved.components
    carried = np.maximum(size @ feed, size @ np.abs(answer).sum(0))
    dust = len(answer) * ROUNDOFF * got.total
    allowed = dust * conserved.row_size
    flow, moved = got.flows.sum(0), np.abs(got.correction)
    there = np.flatnonzero(flow > 0)
    spare = np.abs(got.own) + dust
    kept = np.where(_unclosed(got.correction, flow), moved, 0.0)
    named = [components[c] for c in there]
    return BalanceTests(
        _worst(
            conserved.rows,
            np.abs(matrix @ (feed - answer.sum(0))),
            defect * carried + allowed,
        ),
        _worst(named, moved[there], (CORRECTION_LIMIT * flow + spare)[there]) if named else None,
        _worst(
            conserved.rows,
            np.abs(matrix @ (got.closed.sum(0) - feed)),
            np.maximum(OPEN_FLOW, OPEN_SHARE * carried) + allowed + size @ kept,
        ),
        tuple(
            (components[c], float(moved[c] / flow[c]), float(moved[c]))
            for c in there
            if moved[c] > CORRECTION_NOTICE * flow[c] + spare[c]
        ),
    )


# ---------------------------------------------------------------------------------------------
# The interface of a connected unit


class Range(NamedTuple):
    """`quantity` (section 4.1, `ranges`) stays within `low` and `high`, both included."""

    quantity: str
    low: float
    high: float


class RangeLeft(NamedTuple):
    """A quantity outside a range: its value and the limit that it passed (`None`: the model
    itself refused it and gave no number)."""

    quantity: str
    value: float | None
    limit: float | None


@dataclass(frozen=True)
class ExternalPort:
    """A connected material port. `pressure_given`: its P is an input, else an output; `rests`: an
    inlet that may have no flow while another has; `nominal`: its nominal total flow, mol/s."""

    name: str
    inlet: bool
    nominal: float
    pressure_given: bool = True
    rests: bool = True


@dataclass(frozen=True)
class Movable:
    """A parameter that is an input: its default and its `call` range."""

    name: str
    default: float | None
    low: float
    high: float


@dataclass(frozen=True)
class ExternalInterface:
    """What the block knows of its unit. `ports`: the connected material ports in the description's
    order; `duty`: the model takes Q; `typical`: the description's own typical values by input;
    `repeatability`: epsilon; `defect`: delta; `linearizes`: the model gives derivatives."""

    unit: str
    ports: tuple[ExternalPort, ...]
    conserved: Conserved
    parameters: tuple[Movable, ...] = ()
    duty: bool = False
    typical: Mapping[str, float] = field(default_factory=dict)
    call: tuple[Range, ...] = ()
    data: tuple[Range, ...] = ()
    repeatability: float = 0.0
    defect: float = 1e-5
    linearizes: bool = True

    def __post_init__(self) -> None:
        if not self.inlets or not self.outlets:
            raise ValueError(f"{self.unit}: an external unit has an inlet and an outlet")
        if not any(port.pressure_given for port in self.ports):
            raise ValueError(f"{self.unit}: no port has a given pressure")
        low = [name for name, value in self.fixed_typical.items() if not value > 0]
        if low:
            raise ValueError(f"{self.unit}: no typical value above 0 for {', '.join(low)}")

    @property
    def components(self) -> tuple[str, ...]:
        return self.conserved.components

    @cached_property
    def inlets(self) -> tuple[ExternalPort, ...]:
        return tuple(port for port in self.ports if port.inlet)

    @cached_property
    def outlets(self) -> tuple[ExternalPort, ...]:
        return tuple(port for port in self.ports if not port.inlet)

    def _flow_names(self, port: ExternalPort) -> list[str]:
        return [*(f"{port.name}.n.{c}" for c in self.components), f"{port.name}.T"]

    @cached_property
    def input_ids(self) -> tuple[str, ...]:
        """u: per inlet n by component, T and a given P; an outlet's given P; Q; parameters."""
        found: list[str] = []
        for port in self.inlets:
            found += self._flow_names(port) + [f"{port.name}.P"] * port.pressure_given
        found += [f"{port.name}.P" for port in self.outlets if port.pressure_given]
        return (*found, *["Q"] * self.duty, *(p.name for p in self.parameters))

    @cached_property
    def output_ids(self) -> tuple[str, ...]:
        """y: per outlet n by component and T; then each returned pressure, in the ports' order."""
        found = [name for port in self.outlets for name in self._flow_names(port)]
        return (*found, *(f"{p.name}.P" for p in self.ports if not p.pressure_given))

    @cached_property
    def fixed_typical(self) -> dict[str, float]:
        """typical_i of section 7 where it does not depend on the state."""
        found = {f"{port.name}.T": TYPICAL_TEMPERATURE for port in self.inlets}
        for p in self.parameters:
            found[p.name] = max(abs(p.default or 0.0), NOMINAL_SHARE * (p.high - p.low))
        for port in self.inlets:
            found[f"{port.name}.n"] = NOMINAL_SHARE * port.nominal
        return found | dict(self.typical)


class _Measure(NamedTuple):
    """How a range reads its quantity: the input or output `name`, or (above . n) / (below . n) of
    the port's flows (`below` is `None` for a total)."""

    limits: Range
    port: str
    above: Array | None
    below: Array | None


def _measure(limits: Range, interface: ExternalInterface) -> _Measure:
    """`<port>.n_total`, `<port>.x.<c>` and `<port>.n.<a>/<port>.n.<b>`; else a name of u or y."""
    name = limits.quantity
    unit = np.eye(len(interface.components))
    one: dict[str, Array] = {c: unit[i] for i, c in enumerate(interface.components)}
    every: Array = np.ones(len(one))
    if name.endswith(".n_total"):
        return _Measure(limits, name.removesuffix(".n_total"), every, None)
    if "/" in name:
        (port, a), (_, b) = (part.split(".n.") for part in name.split("/"))
        return _Measure(limits, port, one[a], one[b])
    if ".x." in name:
        port, c = name.split(".x.")
        return _Measure(limits, port, one[c], every)
    if name not in (*interface.input_ids, *interface.output_ids):
        raise ValueError(f"{interface.unit}: no input or output {name!r} for a range")
    return _Measure(limits, "", None, None)


def _left(
    measures: Sequence[_Measure], scalars: Mapping[str, float | None], flows: Mapping[str, Array]
) -> Iterator[RangeLeft]:
    """The ranges that a state leaves. A quantity that the state does not have (a stream without
    flow has no temperature or composition) is not judged."""
    for (name, low, high), port, above, below in measures:
        if above is None:
            value, size = scalars.get(name), 1.0
        elif port in flows and flows[port].any():
            value = float(above @ flows[port])
            size = 1.0 if below is None else float(below @ flows[port])
        else:
            continue
        if value is not None and not low * size <= value <= high * size:
            shown = value / size if size > 0 else float("inf")
            yield RangeLeft(name, shown, low if value < low * size else high)


# ---------------------------------------------------------------------------------------------
# The calls


@dataclass(frozen=True)
class ExternalAnswer:
    """What the model says (section 4.2). `jacobian`: rows as the outputs, columns as the inputs,
    a column of `None` for one that is not offered. `quantity`: what was out of range; `message`:
    the model's own sentence."""

    status: Literal["ok", "out_of_range", "not_converged", "failed"]
    y: Sequence[float | None] | None = None
    jacobian: Sequence[Sequence[float | None]] | None = None
    quantity: str | None = None
    message: str | None = None
    reports: Mapping[str, float | None] = field(default_factory=dict)


#: The model as the block sees it: the question u and its purpose give an answer.
ExternalModel = Callable[[Question, Purpose], ExternalAnswer]


class ExternalCall(NamedTuple):
    """One distinct call, as made."""

    purpose: Purpose
    question: Question
    answer: ExternalAnswer


class ExternalCalls:
    """A model behind an exact cache. `made`: the distinct calls in order. The route makes one per
    unit and run, and another for the verifier; compiles of one run may share it."""

    def __init__(self, model: ExternalModel) -> None:
        #: Replaced by the route when it has opened the session: a compile asks nothing.
        self.model = model
        self._known: dict[tuple[Question, bool], ExternalAnswer] = {}
        self.made: list[ExternalCall] = []

    def ask(self, question: Question, purpose: Purpose) -> ExternalAnswer:
        """The answer to exactly `question`; with the purpose `jacobian`, one with derivatives."""
        key = (question, purpose == "jacobian")
        if key not in self._known:
            self._known[key] = self.model(question, purpose)
            self.made.append(ExternalCall(purpose, question, self._known[key]))
        return self._known[key]


# ---------------------------------------------------------------------------------------------
# The block


class Checked(NamedTuple):
    """An answer `y` of the model (NaN for `None`) with its projection and tests."""

    y: Array
    projected: Projected
    tests: BalanceTests


class _Layout:
    """Where the quantities stand in u and y."""

    def __init__(self, interface: ExternalInterface) -> None:
        at = {name: i for i, name in enumerate(interface.input_ids)}
        to = {name: i for i, name in enumerate(interface.output_ids)}
        names = interface.components
        self.inputs, self.outputs = at, to
        self.feed = np.array([[at[f"{p.name}.n.{c}"] for c in names] for p in interface.inlets])
        self.product = np.array([[to[f"{p.name}.n.{c}"] for c in names] for p in interface.outlets])
        self.feed_t = [at[f"{p.name}.T"] for p in interface.inlets]
        self.product_t = [to[f"{p.name}.T"] for p in interface.outlets]
        self.product_p = [to[f"{p.name}.P"] for p in interface.ports if not p.pressure_given]
        #: The first given pressure: an inlet's when one is given, since u starts with the inlets.
        self.given_p = next(i for name, i in at.items() if name.endswith(".P"))
        self.is_flow = np.zeros(len(at), dtype=np.bool_)
        self.is_flow[self.feed] = True
        self.feed_change = np.zeros((len(names), len(at)))
        for row in self.feed:
            self.feed_change[np.arange(len(names)), row] = 1.0

    def feeds(self, question: Question) -> Array:
        """The flows of each inlet (K, C)."""
        given = [[question[i] for i in row] for row in self.feed]
        return np.array(given, dtype=np.float64)


def _listed(vector: Array) -> list[float]:
    return [float(value) for value in vector]


def _by_port(ports: Sequence[ExternalPort], flows: Array) -> dict[str, Array]:
    return {port.name: flows[i] for i, port in enumerate(ports)}


def _call_text(coded: Coded) -> str:
    return f"{coded.code}({', '.join(coded.params.values())})"


class ExternalBlock:
    """The evaluation block of an external unit (module docstring)."""

    def __init__(self, block_id: str, interface: ExternalInterface, calls: ExternalCalls) -> None:
        self._block_id = block_id
        self.interface = interface
        self.calls = calls
        self._at = _Layout(interface)
        bounds = (Range(p.name, p.low, p.high) for p in interface.parameters)
        self._call = [_measure(limits, interface) for limits in (*interface.call, *bounds)]
        self._data = [_measure(limits, interface) for limits in interface.data]
        self._checked: dict[Question, Checked] = {}
        self._refused: dict[tuple[str, float | None], set[tuple[float, ...]]] = {}

    @property
    def block_id(self) -> str:
        return self._block_id

    @property
    def input_ids(self) -> tuple[str, ...]:
        return self.interface.input_ids

    @property
    def output_ids(self) -> tuple[str, ...]:
        return self.interface.output_ids

    def jacobian_pattern(self) -> tuple[tuple[int, int], ...]:
        """Every pair: the projection lets each outlet flow depend on each input."""
        return tuple(
            (row, column)
            for row in range(len(self.output_ids))
            for column in range(len(self.input_ids))
        )

    # -- what the route reads -------------------------------------------------------------------

    @property
    def refused_ranges(self) -> dict[tuple[str, float | None], int]:
        """(quantity, limit): the number of different states refused for it by `values`."""
        return {at: len(states) for at, states in self._refused.items()}

    def checked(self, inputs: Sequence[float]) -> Checked | None:
        """The answer at `inputs` with its tests, passed or not; `None` without any feed."""
        u = self._state(inputs)
        return self._check(self._question(u)) if u[self._at.feed].any() else None

    def data_left(self, inputs: Sequence[float]) -> tuple[RangeLeft, ...]:
        """The `data` ranges that the state leaves, outlets included."""
        u = self._state(inputs)
        if not u[self._at.feed].any():
            return ()
        question = self._question(u)
        scalars, flows = self._inlet_side(question)
        more, products = self._outlet_side(self._check(question))
        return tuple(_left(self._data, scalars | more, flows | products))

    # -- values ---------------------------------------------------------------------------------

    def values(self, inputs: Sequence[float]) -> tuple[float, ...]:
        u = self._state(inputs)
        try:
            return tuple(_listed(self._values(u)))
        except ExternalRefusal as refusal:
            if refusal.left is not None:
                at = (refusal.left.quantity, refusal.left.limit)
                self._refused.setdefault(at, set()).add(tuple(_listed(u)))
            raise

    def _values(self, u: Array) -> Array:
        at = self._at
        if not u[at.feed].any():
            return self._resting(u)[0]
        question = self._question(u)
        got = self._accepted(question)
        found = got.y.copy()
        found[at.product] = got.projected.closed + 0.0  # no -0.0 in a state
        for row, column in self._borrowed(question, got):
            found[row] = u[column]
        return found

    def _resting(self, u: Array) -> tuple[Array, Array]:
        """Section 5.4, all inlets at zero, without a call: the first outlet carries the feed, T
        and P are the first inlet's."""
        at = self._at
        slope = np.zeros((len(self.output_ids), u.size))
        slope[at.product[0]] = at.feed_change
        slope[at.product_t, at.feed_t[0]] = 1.0
        slope[at.product_p, at.given_p] = 1.0
        return slope @ u, slope

    def _state(self, inputs: npt.ArrayLike) -> Array:
        u: Array = np.array(inputs, dtype=np.float64) + 0.0  # -0.0 and 0.0 are one state
        if not np.isfinite(u).all():
            raise ExternalRefusal(f"{self.interface.unit}: an input is not finite")
        if (u[self._at.feed] < 0).any():
            raise ExternalRefusal(f"{self.interface.unit}: an inlet flow is negative")
        return u

    def _question(self, u: Array) -> Question:
        """u as the model gets it: a stream without flow has no temperature."""
        found: list[float | None] = [*_listed(u)]
        for flows, t in zip(self._at.feed, self._at.feed_t, strict=True):
            if not u[flows].any():
                found[t] = None
        return tuple(found)

    def _inlet_side(self, question: Question) -> tuple[dict[str, float | None], dict[str, Array]]:
        return dict(zip(self.input_ids, question, strict=True)), _by_port(
            self.interface.inlets, self._at.feeds(question)
        )

    def _outlet_side(self, got: Checked) -> tuple[dict[str, float | None], dict[str, Array]]:
        scalars: dict[str, float | None] = dict(zip(self.output_ids, _listed(got.y), strict=True))
        for t, flows in zip(self._at.product_t, got.projected.closed, strict=True):
            if not flows.any():
                scalars[self.output_ids[t]] = None
        return scalars, _by_port(self.interface.outlets, got.projected.closed)

    def _leaves(self, left: RangeLeft) -> ExternalRefusal:
        value = "" if left.value is None else f" = {left.value:.6g}"
        limit = "" if left.limit is None else f", limit {left.limit:.6g}"
        return ExternalRefusal(
            f"{self.interface.unit}: {left.quantity}{value} is outside the call range{limit}",
            left=left,
        )

    def _admit(self, question: Question) -> None:
        """Refuse a question that may not be put to the model (R5 and R7)."""
        scalars, flows = self._inlet_side(question)
        for port in self.interface.inlets:
            if not port.rests and not flows[port.name].any():
                raise self._leaves(RangeLeft(f"{port.name}.n_total", 0.0, 0.0))
        for name, value in scalars.items():
            if name.endswith((".T", ".P")) and value is not None and value <= 0.0:
                raise self._leaves(RangeLeft(name, value, 0.0))
        for left in _left(self._call, scalars, flows):
            raise self._leaves(left)

    def _asked(self, question: Question, purpose: Purpose) -> ExternalAnswer:
        self._admit(question)
        answer = self.calls.ask(question, purpose)
        if answer.status == "ok":
            return answer
        if answer.quantity is not None:
            raise self._leaves(RangeLeft(answer.quantity, None, None))
        said = answer.message or "no reason given"
        raise ExternalRefusal(f"{self.interface.unit}: the model is {answer.status}: {said}")

    def _numbers(self, answer: ExternalAnswer) -> Array:
        """y with NaN for `None`, which only the temperature of an outlet may be."""
        y = np.array(answer.y if answer.y is not None else (), dtype=np.float64)
        if y.shape != (len(self.output_ids),):
            words = f"{y.size} numbers for {len(self.output_ids)} outputs"
            raise ExternalAnswerError(self.interface.unit, "y_length", words)
        known = np.isfinite(y)
        known[[t for t in self._at.product_t if answer.y is not None and answer.y[t] is None]] = (
            True
        )
        if not known.all():
            name = self.output_ids[int(np.argmin(known))]
            words = f"{name} is not a finite number"
            raise ExternalAnswerError(self.interface.unit, "y_not_finite", words)
        return y

    def _check(self, question: Question) -> Checked:
        if question not in self._checked:
            y = self._numbers(self._asked(question, "trial"))
            answer, unit = y[self._at.product], self.interface
            self._refuse_negative(answer)
            inlet = self._at.feeds(question).sum(0)
            got = project(unit.conserved, answer, inlet)
            tests = judge(unit.conserved, answer, inlet, got, unit.defect)
            self._checked[question] = Checked(y, got, tests)
        return self._checked[question]

    def _refuse_negative(self, answer: Array) -> None:
        j, c = np.unravel_index(int(np.argmin(answer)), answer.shape)
        if answer[j, c] < -ROUNDOFF * max(float(answer.sum()), 0.0):
            outlet, component = self.interface.outlets[j].name, self.interface.components[c]
            self._refuse(
                "external_negative_flow",
                "the model gave a negative flow",
                outlet=outlet,
                component=component,
                value=f"{answer[j, c]:.3g}",
            )

    def _refuse(self, code: str, words: str, **params: str) -> NoReturn:
        coded = Coded(code, {"unit": self.interface.unit, **params})
        raise ExternalRefusal(f"{_call_text(coded)}: {words}", coded=coded)

    def _accepted(self, question: Question) -> Checked:
        """The answer, refused when a test fails or an outlet leaves a `call` range."""
        got = self._check(question)
        defect, correction, left_open, _ = got.tests
        for test, code, place, words in (
            (defect, "external_balance_defect", "row", "the model's own balance"),
            (correction, "external_correction_limit", "component", "the correction of a flow"),
            (left_open, "external_balance_defect", "row", "left open by the projection"),
        ):
            if test is not None and not test.passes:
                value = f"{test.value:.3g} mol/s"
                words = f"{words}, limit {test.limit:.3g} mol/s"
                self._refuse(code, words, **{place: test.at, "value": value})
        for left in _left(self._call, *self._outlet_side(got)):
            raise self._leaves(left)
        return got

    def _borrowed(self, question: Question, got: Checked) -> Iterator[tuple[int, int]]:
        """(output, input) for each outlet temperature that the model leaves undefined: it is that
        of the first inlet with flow. Only an outlet without flow may have none."""
        for j, row in enumerate(self._at.product_t):
            if not np.isnan(got.y[row]):
                continue
            if got.projected.flows[j].any():
                name = self.output_ids[row]
                words = f"{name} of a stream is null"
                raise ExternalAnswerError(self.interface.unit, "temperature_missing", words)
            yield row, next(t for t in self._at.feed_t if question[t] is not None)

    # -- the derivative -------------------------------------------------------------------------

    def jacobian(self, inputs: Sequence[float]) -> tuple[tuple[int, int, float], ...]:
        slope = self._slope(self._state(inputs))[0]
        return tuple((i, j, float(slope[i, j])) for i, j in self.jacobian_pattern())

    def replaced_columns(self, inputs: Sequence[float]) -> tuple[str, ...]:
        """The inputs whose column of the derivative step 3 replaced."""
        return tuple(self.input_ids[i] for i in self._slope(self._state(inputs))[1])

    def _slope(self, u: Array) -> tuple[Array, tuple[int, ...]]:
        """d(values)/du and the columns that step 3 replaced."""
        at = self._at
        if not u[at.feed].any():
            return self._resting(u)[1], ()
        question = self._question(u)
        got = self._accepted(question)
        typical = self._typical(u)
        slope = self._model_slope(u, question, got, typical)
        slope[at.product], replaced = project_derivative(
            self.interface.conserved,
            got.projected,
            slope[at.product],
            Inputs(at.feed_change, at.is_flow & (u == 0), typical),
        )
        for row, column in self._borrowed(question, got):
            slope[row] = 0.0
            slope[row, column] = 1.0
        return slope, replaced

    def _typical(self, u: Array) -> Array:
        """typical_i of section 7 at the state u."""
        unit, at = self.interface, self._at
        known = unit.fixed_typical
        found: Array = np.maximum(np.abs(u), TYPICAL_PRESSURE)  # right for a pressure
        for port, flows in zip(unit.inlets, at.feed, strict=True):
            found[flows] = max(PORT_SHARE * float(u[flows].sum()), known[f"{port.name}.n"])
        if unit.duty:
            heat = TYPICAL_MOLAR_HEAT * sum(port.nominal for port in unit.inlets)
            found[at.inputs["Q"]] = max(abs(u[at.inputs["Q"]]), heat)
        for name, i in at.inputs.items():
            found[i] = known.get(name, float(found[i]))
        return found

    def _model_slope(self, u: Array, question: Question, got: Checked, typical: Array) -> Array:
        """dy/du of the model itself: its own columns, differences for those it does not give, 0
        for the temperature of a stream without flow."""
        slope = self._offered(question, got)
        slope[:, [t for t in self._at.feed_t if question[t] is None]] = 0.0
        for i in np.flatnonzero(np.isnan(slope).any(0)):
            slope[:, i] = self._difference(u, got.y, int(i), float(typical[i]))
        return slope

    def _offered(self, question: Question, got: Checked) -> Array:
        """The model's derivative, a column of NaN where it offers none."""
        shape = (len(self.output_ids), len(self.input_ids))
        nothing = np.full(shape, np.nan)
        if not self.interface.linearizes:
            return nothing
        given = self._asked(question, "jacobian").jacobian
        if given is None:
            return nothing
        slope = np.array(given, dtype=np.float64)
        if slope.shape != shape:
            words = f"the derivative is not {shape}"
            raise ExternalAnswerError(self.interface.unit, "j_shape", words)
        absent = np.array([[value is None for value in row] for row in given])
        offered = ~absent.all(0)
        # an outlet without flow may have no temperature, and then no derivative of it
        empty = [
            t
            for t, flows in zip(self._at.product_t, got.projected.flows, strict=True)
            if not flows.any()
        ]
        undefined = np.zeros_like(absent)
        undefined[empty] = absent[empty] & offered
        slope[undefined] = 0.0
        if not np.isfinite(slope[:, offered]).all():
            words = "a derivative is not finite"
            raise ExternalAnswerError(self.interface.unit, "j_not_finite", words)
        return slope

    def _difference(self, u: Array, y: Array, i: int, typical: float) -> Array:
        """Column i by a forward difference, by a backward one where the step leaves the range. A
        flow that no step can start, because the model takes no feed as small, has the column 0:
        the projection then lets it out as the rest of its component, or step 3 passes it on."""
        eps = max(self.interface.repeatability, LEAST_REPEATABILITY)
        step = 2.0 * np.sqrt(eps) * max(abs(float(u[i])), typical)
        refusals: list[ExternalRefusal] = []
        for signed in (step, -step):
            moved = self._moved(u, i, signed)
            try:
                answer = self._asked(self._question(self._state(moved)), "difference")
            except ExternalRefusal as refusal:
                refusals.append(refusal)
                continue
            change = (self._numbers(answer) - y) / (moved[i] - u[i])
            return np.where(np.isnan(change), 0.0, change)  # a temperature that is not defined
        if self._starts(u, i) is not None:
            return np.zeros_like(y)
        raise refusals[0]

    def _starts(self, u: Array, i: int) -> int | None:
        """The place in u of the temperature of the inlet of which input i is a flow, when that
        inlet has no flow at u."""
        for flows, t in zip(self._at.feed, self._at.feed_t, strict=True):
            if i in flows and not u[flows].any():
                return t
        return None

    def _moved(self, u: Array, i: int, step: float) -> Array:
        """u with input i moved. A stream that starts to flow needs a temperature: when u has only
        its label 0, the typical one, within the `call` range."""
        moved = u.copy()
        moved[i] += step
        t = self._starts(u, i)
        if t is not None and moved[t] <= 0:
            name = self.input_ids[t]
            moved[t] = self.interface.fixed_typical[name]
            for limits in self.interface.call:
                if limits.quantity == name:
                    moved[t] = min(max(moved[t], limits.low), limits.high)
        return moved
