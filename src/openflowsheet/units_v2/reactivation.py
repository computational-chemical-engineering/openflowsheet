"""Reactivation: the re-seed of an outlet `h` a label wrote, at an opening where it flows again
(ADR 0065 D8, Q1.R6; F6-W4b3b).

**Which outlets.** `labelled` is the set of `h` variables last written by a label row: the
targets of the label rows of every form `present` at the previous opening, or, for a warm start
from a root, at that root (`labelled_at`). At an opening, every labelled target whose connection
flows at the opening's state (D7's exact test: not every carried amount `+0.0`) is re-seeded by
the declared kind of its unit's outlet port, before any state point is evaluated there (the
caller runs `reactivate` on the start vector before the contract opens it; DECISION
F6-W4b3b-1). A labelled target that does not flow keeps its label. Inside the contract every
opening re-seeds each **released** target instead (`V2Problem.reopen`, F6-W4b3b ruling R1: a
labelled target that no `present` form labels there), at the contract's openings: no point is
opened, each seed is unmarked as it is written, and a seed that is not finite or lies below its
variable's lower bound refuses.

**Riders** (ADR 0065 D8's last sentence, LINE07-X08 ruling 1, edit 7-3): a unit's own variable
that one of its points reads as a `{variable}` input and its `unit_code` outlet seed writes
(`ReseedValue.owned`; the turbine's `isen_s`). While the outlet target is labelled the rider holds
the value its tie row gave with every reading point dormant (`riders`: the problem marks it a
label input with its target). At an opening where a point reading it is not dormant, the rider is
released by itself: the unit's `unit_code` seed is computed there and only its `owned` value for
the rider is written, before that point is opened or evaluated, whether or not the outlet is
released at that opening; the outlet keeps its label while it does not flow. A released rider is
no longer a label input (`riders` leaves it out) until its target is seeded; each start opening
(`released` not given) begins the record anew. `_reads_flowing` is the release criterion (G6's
mutation disables it). This supersedes DECISION F6-W4b3c-2's start-seed coupling.

**The kinds** (D8; a unit states them as its manifest's `reactivation` and `t_seed`, the model's
attributes of those names):

- `{kind: copy_inlet, inlet: <port>}`: bitwise the `h` of the port's first connection;
- `{kind: feed_spec}`: `Ḣ(T_spec, P, n)/ṁ` from the unit's own point on the outlet port at the
  opening's inputs (amounts, its spec values), summed as the start sums it (`math.fsum` of
  `n h` over the point's slots, over `ṁ`);
- `{kind: phase_outlet, point}`: the routed phases' `h` from the opening flash: the routed
  point opened at the opening's state, Q4.R13's routing there, `fsum(n h)` over the port's
  phases (by their rendering; a chain's further slot `<family>.<k>` is no output name, as in
  DECISION F6-W4b3a-1 (c), and refuses), over the mass of those phases' own amounts (the
  point's `phase_amounts`, summed from `+0.0` in assignment order; not the port's, which may
  lag; DECISION F6-W5b5-2); no routed mass falls to Q1.R6 (2);
- `{kind: unit_code}`: the unit's `reseed(decl, port, OpeningView)`; its `ReseedValue.owned`
  re-seeds owned variables with it (sheet C6).

A port with no entry, or whose declared seed is refused, falls to Q1.R6 (2) (kind `t_seed` in
`Seeded`): `Ḣ(T_seed, P, n)/ṁ` from a TP point under the outlet's side's method at the outlet's
amounts and P, `T_seed` per the unit's `t_seed`: `{parameter: <name>}` its value;
`"first_flowing_inlet"` the derived T of the unit's first inlet (connection order) that flows and
holds no label (a PH point there); `{specification}` is not built. Both points are framework
points on the problem model's `detached()` sibling, opened there: never compiled into a
declaration, never moving `model_version`, never touching the problem's openings (F6-W4b3d,
finding F6-W4b3b-F2). A unit without `t_seed` leaves such an outlet unseeded.

**A unit that writes its own** (an external unit, ADR 0084). A unit with the method `reopened` has
no rider and no seed per port: at an opening that releases a label of its own or of its outlets it
gives every value at once, from its streams (`StreamStates`) and its model, written together.
Its own labels are the temperatures of its inlets: no outlet need be released when an inlet is.

**Passes.** In plan order (the units' compile order) a seed waits while one of its unit's inlet
`h` is itself labelled, flowing and not yet seeded; passes repeat until one seeds nothing. An
outlet left unseeded refuses the opening `reactivation_seed_unavailable(<connection>)`
(`ReactivationRefusedError`), as does a seed whose point evaluation is refused.
"""

from __future__ import annotations

import math
import weakref
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any, Final, Protocol

import numpy as np
import numpy.typing as npt

from openflowsheet.compile.spec import DomainError
from openflowsheet.material.layout import ConnectionLayout
from openflowsheet.material.model import (
    OutputRequest,
    PhasePolicy,
    PointEvaluation,
    StateInputs,
    StatePointRefusedError,
)
from openflowsheet.material.vid import VariableId
from openflowsheet.registry.tokens import Coded
from openflowsheet.units_v2 import forms as zero_flow
from openflowsheet.units_v2.compile import CompiledUnitsV2, UnitToCompile, unit_methods
from openflowsheet.units_v2.compile import point_id as v2_point
from openflowsheet.units_v2.energy import connection_values, port_reads, port_values
from openflowsheet.units_v2.types import OpeningView, ReseedValue

__all__ = [
    "CODE",
    "KINDS",
    "ReactivationRefusedError",
    "Seeded",
    "StreamStates",
    "labelled_at",
    "reactivate",
    "riders",
]

#: The refusal of an opening that leaves a flowing labelled outlet unseeded (D8).
CODE: Final = "reactivation_seed_unavailable"
#: D8's kinds.
KINDS: Final = frozenset({"copy_inlet", "feed_spec", "phase_outlet", "unit_code"})
#: The riders released at the problem's openings since its start or their target's seed (module
#: docstring, **Riders**); by problem, held weakly (DECISION X08-R1-1).
_RELEASED: Final[weakref.WeakKeyDictionary[Any, set[str]]] = weakref.WeakKeyDictionary()


class ReactivationRefusedError(ValueError):
    """An opening D8 refuses: `reactivation_seed_unavailable(<connection>)` per stream."""

    def __init__(self, refusals: Sequence[Coded]) -> None:
        self.refusals = tuple(refusals)
        super().__init__(", ".join(f"{c.code}({c.params})" for c in self.refusals))


class _Problem(Protocol):
    """What reactivation reads of the v2 route's problem (`V2Problem`)."""

    compiled: CompiledUnitsV2
    model: Any
    variable_ids: tuple[str, ...]

    @property
    def units(self) -> Sequence[UnitToCompile]: ...
    @property
    def layouts(self) -> Mapping[str, ConnectionLayout]: ...
    @property
    def lower_bounds(self) -> Mapping[str, float]: ...
    def zero_flow_form(self, instance: str, x: npt.NDArray[np.float64]) -> str: ...
    def phase_routing(self, instance: str, x: npt.NDArray[np.float64]) -> Any: ...


@dataclass(frozen=True)
class Seeded:
    """One re-seeded outlet: its connection, its `h` variable, the kind and the value."""

    connection: str
    variable: str
    kind: str
    value: float


def labelled_at(problem: _Problem, x: npt.NDArray[np.float64]) -> frozenset[str]:
    """The `h` (or `T`) targets of the label rows of every form `present` at `x`: what a label
    row wrote at a root `x` (the problem's opened points' signatures decide a `phase_inactive`
    trigger, as at the opening)."""
    return frozenset(
        label.target
        for (name, form), rows in problem.compiled.labels.items()
        if problem.zero_flow_form(f"{name}:{form}", x) == zero_flow.PRESENT
        for label in rows
    )


def _field(layout: ConnectionLayout, field: str) -> str | None:
    for slot in layout.slots:
        if slot.field == field:
            return layout.variable_id(slot)
    return None


def _targets(layout: ConnectionLayout) -> list[str]:
    """The variables of an outlet a label row can write: its `h`, its `T`, where it has them."""
    return [vid for field in ("h", "T") if (vid := _field(layout, field)) is not None]


def _carried(layout: ConnectionLayout) -> tuple[str, ...]:
    return tuple(
        layout.variable_id(layout.slots[i]) for sub in layout.substreams for i in sub.carried
    )


def _mass(layout: ConnectionLayout, amounts: Sequence[float]) -> float:
    masses = tuple(m for sub in layout.substreams for m in sub.molar_masses)
    return math.fsum(m * n for m, n in zip(masses, amounts, strict=True))


class _Opening:
    """One opening's state by variable id, the problem, and the points of each unit."""

    def __init__(self, problem: _Problem, x: npt.NDArray[np.float64], *, opens: bool) -> None:
        self.problem = problem
        self.x = np.array(x, dtype=np.float64)
        self.index = {v: i for i, v in enumerate(problem.variable_ids)}
        #: Whether an `equilibrium` point is opened before it is read (never inside the
        #: contract: ruling R1, its openings are the contract's).
        self.opens = opens
        #: Q1.R6 (2)'s points: the problem model's `detached()` sibling, made on first use.
        self._detached: Any = None
        self._registered: set[str] = set()

    def value(self, vid: str) -> float:
        return float(self.x[self.index[vid]])

    def write(self, vid: str, value: float) -> None:
        self.x[self.index[vid]] = value

    def amounts(self, layout: ConnectionLayout) -> tuple[float, ...]:
        return tuple(self.value(v) for v in _carried(layout))

    def flows(self, layout: ConnectionLayout) -> bool:
        return not zero_flow.port_dormant(self.amounts(layout))

    def point(
        self, instance: str, local: str, overrides: Mapping[str, float] | None = None
    ) -> Mapping[str, float]:
        """`instance`'s point `local` at the opening's state with `overrides`, opened first when
        it is `equilibrium` and the opening `opens`; output symbol -> value."""
        return self.evaluation(instance, local, overrides)[0]

    def evaluation(
        self, instance: str, local: str, overrides: Mapping[str, float] | None = None
    ) -> tuple[Mapping[str, float], PointEvaluation]:
        """`point`'s outputs with the evaluation itself (its `phase_amounts`)."""
        pid = v2_point(instance, local)
        bound = self.problem.compiled.points[pid]
        over = overrides or {}
        inputs = tuple(
            over[v] if v in over else self.value(v) for v in (*bound.amounts, *bound.spec_inputs)
        )
        model = self.problem.model
        if bound.discovered and self.opens:
            model.open(pid, inputs)
        found = model.evaluate(pid, inputs)
        return dict(zip(tuple(bound.symbols), found.values, strict=True)), found

    def detached(
        self,
        pid: str,
        amounts: Sequence[str],
        spec: tuple[str, str],
        methods: str,
        inputs: Sequence[float],
        output: str,
    ) -> float:
        """Q1.R6 (2): the mixture `output` of the point `pid` (`spec` T/P or h/P, the method's
        candidates, `equilibrium`, the `state_point` key `methods`: the unit's side, F4-BND
        §4.4) at `inputs` (amounts, then the two spec values), registered and opened on the
        detached model (module docstring)."""
        if self._detached is None:
            self._detached = self.problem.model.detached()
        model = self._detached
        kinds = {"T": "temperature", "P": "pressure", "h": "specific_enthalpy"}
        if pid not in self._registered:
            self._registered.add(pid)
            model.state_point(
                pid,
                StateInputs((tuple(amounts),), (f"{pid}:{spec[0]}", f"{pid}:{spec[1]}")),
                ((spec[0], kinds[spec[0]]), (spec[1], kinds[spec[1]])),
                methods,
                PhasePolicy("method", "equilibrium"),
                OutputRequest(mixture=(output,)),
            )
        model.open(pid, tuple(inputs))
        return float(model.evaluate(pid, tuple(inputs)).values[0])


class StreamStates:
    """The streams of `unit` at an opening, as `reopened` asks for them: framework points on the
    detached model, since a point of the problem that was opened dormant answers nothing yet."""

    def __init__(self, opening: _Opening, unit: UnitToCompile) -> None:
        self._opening, self._unit = opening, unit

    def temperature(self, port: str) -> float:
        """T of the stream on `port` at its n, h and P."""
        layout = self._unit.wiring.material[port][0]
        h = _field(layout, "h")
        assert h is not None
        return self._at(layout, "h", self._opening.value(h), "T")

    def enthalpy(self, port: str, temperature: float) -> float:
        """h of the stream on `port`, J/kg, at its n and P and this temperature."""
        layout = self._unit.wiring.material[port][0]
        flow = self._at(layout, "T", temperature, "enthalpy_flow")
        return flow / _mass(layout, self._opening.amounts(layout))

    def _at(self, layout: ConnectionLayout, spec: str, value: float, output: str) -> float:
        pressure = _field(layout, "P")
        assert pressure is not None
        return self._opening.detached(
            f"{self._unit.binding.instance}#reopened_{spec}:{layout.connection}",
            _carried(layout),
            (spec, "P"),
            unit_methods(self._unit, layout.substreams[0].substream),
            (*self._opening.amounts(layout), value, self._opening.value(pressure)),
            output,
        )


def _writes_its_own(unit: UnitToCompile) -> bool:
    return hasattr(unit.model, "reopened")


def riders(problem: _Problem) -> Mapping[str, frozenset[str]]:
    """Per `unit_code` outlet target, the unit's own variables its points read (the turbine's
    `isen_s`) that no opening has released since the start or the target's seed (module
    docstring, **Riders**): they hold the value their tie row gave with every reading point
    dormant while the target holds its label."""
    released = _RELEASED.get(problem, set())
    found: dict[str, frozenset[str]] = {}
    for unit in problem.units:
        if _writes_its_own(unit):
            continue
        entries = getattr(unit.model, "reactivation", None) or {}
        read = _owned_reads(problem, unit) - released
        for connection in unit.outlets:
            port = _port_of(unit, connection)
            if read and (entries.get(port) or {}).get("kind") == "unit_code":
                found.update(dict.fromkeys(_targets(problem.layouts[connection]), read))
    return found


def _owned_reads(problem: _Problem, unit: UnitToCompile) -> frozenset[str]:
    """The unit's own variables (`<instance>~...`) its points read as inputs."""
    instance = unit.binding.instance
    return frozenset(
        v
        for pid, bound in problem.compiled.points.items()
        if pid.startswith(f"{instance}#")
        for v in bound.spec_inputs
        if v.startswith(f"{instance}~")
    )


def _reads_flowing(opening: _Opening, unit: UnitToCompile, rider: str) -> bool:
    """The rider release criterion (edit 7-3): a point of the unit reading `rider` is not
    dormant at the opening (D7's exact test on its amounts)."""
    return any(
        not zero_flow.port_dormant(opening.value(v) for v in bound.amounts)
        for pid, bound in opening.problem.compiled.points.items()
        if pid.startswith(f"{unit.binding.instance}#") and rider in bound.spec_inputs
    )


def slot_enthalpy_flow(found: PointEvaluation, slots: Iterable[int]) -> float:
    """`Ḣ = fsum(n_p h_p)` over `slots` (signature indices) from the point's channels, never by
    output name (LINE07-X08 ruling 5): n_p is `phase_amounts[k]` summed from +0.0 in component
    order (`<label>.n`'s value), h_p is `phase_enthalpies[k]`."""
    flows = []
    for k in slots:
        n = 0.0
        for amount in found.phase_amounts[k]:
            n += amount
        flows.append(n * found.phase_enthalpies[k])
    return math.fsum(flows)


def point_enthalpy_flow(
    discovered: bool,
    slots: Sequence[str],
    outputs: Mapping[str, float],
    found: PointEvaluation,
) -> float:
    """`Ḣ` of a point's every phase as the start computes it: an opened (`discovered`) point's
    every slot from its channels (`slot_enthalpy_flow`); a declared-phase point, which has no
    channel, its one slot's `<slot>.n`, `<slot>.h` (DECISION X08-R4-1)."""
    if discovered:
        return slot_enthalpy_flow(found, range(len(found.phase_enthalpies)))
    return math.fsum(outputs[f"{slot}.n"] * outputs[f"{slot}.h"] for slot in slots)


def _port_of(unit: UnitToCompile, connection: str) -> str:
    for port, found in unit.wiring.material.items():
        if any(c.connection == connection for c in found):
            return port
    raise ValueError(f"{unit.binding.instance}: no port holds {connection!r}")


def _seed(
    opening: _Opening, unit: UnitToCompile, port: str, layout: ConnectionLayout
) -> tuple[str, ReseedValue] | None:
    """The outlet's re-seed by its port's kind, or `None` when no kind seeds it."""
    entry: Mapping[str, Any] | None = (getattr(unit.model, "reactivation", None) or {}).get(port)
    if entry is None:
        return None  # Q1.R6 (2): `_fallback`
    kind = entry["kind"]
    if kind == "copy_inlet":
        source = _field(unit.wiring.material[entry["inlet"]][0], "h")
        assert source is not None
        return kind, ReseedValue(opening.value(source))
    if kind == "feed_spec":
        return kind, _feed_spec_seed(opening, unit, layout)
    if kind == "phase_outlet":
        routed = _phase_outlet_seed(opening, unit, port, layout)
        return None if routed is None else (kind, routed)
    if kind == "unit_code":
        return kind, _unit_code_seed(opening, unit, port)
    raise ValueError(f"{unit.binding.instance}: reactivation kind {kind!r} is not one of D8's")


def _feed_spec_seed(
    opening: _Opening, unit: UnitToCompile, layout: ConnectionLayout
) -> ReseedValue:
    """`Ḣ(T_spec, P, n)/ṁ` from the unit's own point on the outlet's amounts."""
    instance = unit.binding.instance
    (pid,) = (
        pid
        for pid, bound in opening.problem.compiled.points.items()
        if pid.startswith(f"{instance}#") and tuple(bound.amounts) == _carried(layout)
    )
    bound = opening.problem.compiled.points[pid]
    outputs, found = opening.evaluation(instance, pid.partition("#")[2])
    total = point_enthalpy_flow(bound.discovered, bound.slots, outputs, found)
    return ReseedValue(total / _mass(layout, opening.amounts(layout)))


def _phase_outlet_seed(
    opening: _Opening, unit: UnitToCompile, port: str, layout: ConnectionLayout
) -> ReseedValue | None:
    """The `h` of the phases routed to `port` from the opening flash; `None` when they hold no
    mass there."""
    instance = unit.binding.instance
    pid = opening.problem.compiled.routed[instance].point
    _, found = opening.evaluation(instance, pid.partition("#")[2])
    chosen = opening.problem.phase_routing(instance, opening.x).assignment.port(port)
    # DECISION F6-W5b5-2: the routed phases' own amounts (D8: "its routed phase's h from
    # the opening flash"), summed from +0.0 in assignment order, not the port's
    signature = tuple(opening.problem.model.signature(pid) or ())
    slots = [signature.index(phase) for phase in chosen]
    routed = [0.0] * len(_carried(layout))
    for slot in slots:
        for k, n in enumerate(found.phase_amounts[slot]):
            routed[k] += n
    if _mass(layout, routed) == 0.0:
        return None  # no routed phase mass at the opening: Q1.R6 (2)
    return ReseedValue(slot_enthalpy_flow(found, slots) / _mass(layout, routed))


def _unit_code_seed(opening: _Opening, unit: UnitToCompile, port: str) -> ReseedValue:
    """The unit's own `reseed` over the opening, its `owned` values on the problem's variables."""
    instance = unit.binding.instance
    compiled = opening.problem.compiled
    values = {v: float(opening.x[i]) for v, i in opening.index.items()}
    # ADR 0065 D10: the unit's code reads and writes its connected energy ports' variables
    reads = port_reads(compiled.energies, instance)
    view = OpeningView(
        instance,
        {**values, **port_values(reads, values)},
        lambda local, over: opening.point(instance, local, over),
        unit.wiring.material,
    )
    decl = compiled.contributed[_unit_index(opening.problem, unit)]
    seed: ReseedValue = unit.model.reseed(decl, port, view)  # type: ignore[attr-defined]
    return replace(seed, owned=connection_values(reads, seed.owned))


def _fallback(
    opening: _Opening, unit: UnitToCompile, layout: ConnectionLayout, labelled: frozenset[str]
) -> tuple[str, ReseedValue] | None:
    """Q1.R6 (2): `Ḣ(T_seed, P, n)/ṁ` at the outlet's amounts and P (module docstring); `None`
    when the unit states no `t_seed` or it cannot be read at this opening."""
    t_seed = _t_seed(opening, unit, labelled)
    pressure = _field(layout, "P")
    if t_seed is None or pressure is None or len(layout.substreams) != 1:
        return None
    carried = _carried(layout)
    amounts = opening.amounts(layout)
    mass = _mass(layout, amounts)
    if mass == 0.0:
        return None  # Ḣ/ṁ is undefined where the outlet's amounts still lag (ṁ = 0)
    flow = opening.detached(
        f"{unit.binding.instance}#t_seed:{layout.connection}",
        carried,
        ("T", "P"),
        unit_methods(unit, layout.substreams[0].substream),
        (*amounts, t_seed, opening.value(pressure)),
        "enthalpy_flow",
    )
    return "t_seed", ReseedValue(flow / mass)


def _t_seed(opening: _Opening, unit: UnitToCompile, labelled: frozenset[str]) -> float | None:
    """The unit's `t_seed` at the opening (ADR 0065 D2's grammar), `None` when it states none,
    names `{specification}` (not built) or no inlet qualifies."""
    rule = getattr(unit.model, "t_seed", None)
    instance = unit.binding.instance
    if isinstance(rule, Mapping) and "parameter" in rule:
        name = VariableId(tuple(instance.split("/")), "p", (rule["parameter"],)).render()
        return opening.problem.compiled.spec.parameters.get(name)
    if rule != "first_flowing_inlet":
        return None
    for connection in unit.inlets:
        layout = opening.problem.layouts[connection]
        h, pressure = _field(layout, "h"), _field(layout, "P")
        if h is None or pressure is None or h in labelled or len(layout.substreams) != 1:
            continue
        if not opening.flows(layout):
            continue
        carried = _carried(layout)
        return opening.detached(
            f"{instance}#t_seed_from:{connection}",
            carried,
            ("h", "P"),
            unit_methods(unit, layout.substreams[0].substream),
            (*(opening.value(v) for v in carried), opening.value(h), opening.value(pressure)),
            "T",
        )
    return None


def _admissible(problem: _Problem, written: Iterable[tuple[str, float]]) -> bool:
    """Ruling R1: every value a seed writes is finite and not below its variable's bound."""
    bounds = problem.lower_bounds
    return all(
        math.isfinite(value) and value >= bounds.get(vid, -math.inf) for vid, value in written
    )


def _unit_index(problem: _Problem, unit: UnitToCompile) -> int:
    for k, found in enumerate(problem.units):
        if found is unit:
            return k
    raise ValueError(f"{unit.binding.instance}: not in the plan")


def reactivate(
    problem: _Problem,
    x: npt.NDArray[np.float64],
    labelled: frozenset[str],
    *,
    seeded: list[Seeded] | None = None,
    released: frozenset[str] | None = None,
    unmark: Callable[[str], None] | None = None,
) -> tuple[npt.NDArray[np.float64], frozenset[str]]:
    """D8 at the opening `x` (module docstring): the re-seeded state and the labelled set that
    remains (the targets not seeded). `seeded`, when given, receives each seed in order.
    Inside the contract (`released` given; F6-W4b3b ruling R1) the targets seeded are the
    labelled ones in `released`, whatever their amounts, every point is read at the contract's
    openings (never opened), `unmark` is told each target as it is seeded (before a later seed
    evaluates a point). Raises
    `ReactivationRefusedError`."""
    opening = _Opening(problem, x, opens=released is None)
    if released is None:
        _RELEASED[problem] = set()  # a start: the record begins anew
    passes = _Passes(opening, labelled, released, seeded, unmark)
    passes.run()
    if passes.refusals:
        raise ReactivationRefusedError(sorted(passes.refusals, key=lambda c: str(c.params)))
    return opening.x, frozenset(labelled - passes.done)


@dataclass(frozen=True)
class _Target:
    """A labelled outlet variable of the plan: its unit, the outlet's port and layout."""

    variable: str
    unit: UnitToCompile
    port: str
    layout: ConnectionLayout


def _labelled_targets(problem: _Problem, labelled: frozenset[str]) -> dict[str, _Target]:
    """The `labelled` variables that are outlet targets, in plan order."""
    return {
        vid: _Target(vid, unit, _port_of(unit, connection), layout)
        for unit in problem.units
        for connection in unit.outlets
        for layout in [problem.layouts[connection]]
        for vid in _targets(layout)
        if vid in labelled
    }


def _own_labels(
    problem: _Problem, labelled: frozenset[str], at: frozenset[str] | npt.NDArray[np.float64]
) -> dict[str, set[str]]:
    """By unit that writes its own, the `labelled` variables of its own that are released: those in
    the set `at`, or, at the state `at` of a start, those whose form is not present there."""
    found: dict[str, set[str]] = {}
    for unit in filter(_writes_its_own, problem.units):
        name = unit.binding.instance
        for (_, form), rows in _labels_of(problem, name):
            own = {r.target for r in rows if r.target.startswith(f"{name}~")} & labelled
            if isinstance(at, frozenset):
                own &= at
            elif problem.zero_flow_form(f"{name}:{form}", at) == zero_flow.PRESENT:
                continue
            if own:
                found.setdefault(name, set()).update(own)
    return found


def _labels_of(
    problem: _Problem, instance: str
) -> list[tuple[tuple[str, str], tuple[zero_flow.LabelRow, ...]]]:
    return [item for item in problem.compiled.labels.items() if item[0][0] == instance]


class _Passes:
    """One opening's passes (module docstring, **Passes**). The working state, written only by
    `run`, `_release`, `_reopen` and `_reseed`: `own` the released labels by the unit that writes
    its own, `pending` the targets still to seed, `freeing` the riders still to release by their
    target (one that stays labelled), `done` the targets seeded, `freed` the problem's record of
    released riders (`_RELEASED`), `refusals`. A target leaves `pending` or `freeing` when it is
    tried, so none is tried twice."""

    def __init__(
        self,
        opening: _Opening,
        labelled: frozenset[str],
        released: frozenset[str] | None,
        seeded: list[Seeded] | None,
        unmark: Callable[[str], None] | None,
    ) -> None:
        self.opening = opening
        self.problem = opening.problem
        self.labelled = labelled
        #: Whether the opening is inside the contract, where ruling R1 judges each value written.
        self.judged = released is not None
        self.seeded = seeded
        self.unmark = unmark
        self.freed = _RELEASED.setdefault(self.problem, set())
        self.done: set[str] = set()
        self.refusals: list[Coded] = []
        held = riders(self.problem)
        self.targets = _labelled_targets(self.problem, labelled)
        self.pending = {
            vid
            for vid, target in self.targets.items()
            if (opening.flows(target.layout) if released is None else vid in released)
        }
        self.own = _own_labels(self.problem, labelled, opening.x if released is None else released)
        # **Riders**: a held rider of a target that stays labelled, read by a point not dormant here
        self.freeing: dict[str, frozenset[str]] = {}
        for vid, target in self.targets.items():
            kept = held.get(vid, frozenset()) if vid not in self.pending else frozenset()
            read = frozenset(r for r in kept if _reads_flowing(opening, target.unit, r))
            if read:
                self.freeing[vid] = read

    def run(self) -> None:
        """The passes, until one makes no progress; what is left then is refused."""
        progressed = True
        while self._waiting() and progressed:
            progressed = False
            for unit in self.problem.units:
                progressed |= self._visit(unit)
        for vid in sorted(self.pending | self.freeing.keys()):
            self._refuse(self.targets[vid])

    def _waiting(self) -> bool:
        return any((self.pending, self.freeing, self.own))

    def _visit(self, unit: UnitToCompile) -> bool:
        """One unit in a pass: its riders, then its targets; whether a rider was tried or a target
        seeded."""
        inlets = {_field(self.problem.layouts[c], "h") for c in unit.inlets}
        if inlets & self.pending:
            return False  # a later pass: an inlet's own seed comes first
        ride, mine = self._of(unit, self.freeing), self._of(unit, self.pending)
        if _writes_its_own(unit):
            own = self.own.pop(unit.binding.instance, set())
            return bool(own or mine) and self._reopen(unit, own, mine)
        for target in ride:
            self._release(target)
        return any([self._reseed(target) for target in mine]) or bool(ride)

    def _of(self, unit: UnitToCompile, variables: Iterable[str]) -> list[_Target]:
        found = (self.targets[vid] for vid in sorted(variables))
        return [target for target in found if target.unit is unit]

    def _refuse(self, target: _Target) -> None:
        self.refusals.append(Coded(CODE, {"connection": target.layout.connection}))

    def _release(self, target: _Target) -> None:
        """Write the values of the target's riders in `freeing`, and only those, from its unit's
        seed, or refuse the target."""
        rides = self.freeing.pop(target.variable)
        found = self._own_seed(target)
        owned = {} if found is None else found[1].owned
        # fewer than `rides` where the seed was refused or does not write a rider
        written = [(rider, owned[rider]) for rider in sorted(rides) if rider in owned]
        if len(written) < len(rides) or (self.judged and not _admissible(self.problem, written)):
            self._refuse(target)
            return
        for rider, value in written:
            self.opening.write(rider, value)
        self.freed.update(rides)

    def _reopen(self, unit: UnitToCompile, own: set[str], mine: Sequence[_Target]) -> bool:
        """Write what a unit that writes its own gives for its released labels `own` and its
        released outlets `mine`, or refuse these outlets. Each is tried once."""
        outlets = {target.variable for target in mine}
        self.pending -= outlets
        found = self._reopened(unit, frozenset(own | outlets))
        if not outlets <= found.keys():
            for target in mine:
                self._refuse(target)
            return True
        for name, value in found.items():
            self.opening.write(name, value)
        for name in sorted((own | outlets) & found.keys()):
            self.done.add(name)
            if self.unmark is not None:
                self.unmark(name)
        if self.seeded is not None:
            told = ((t.layout.connection, t.variable) for t in mine)
            self.seeded += [Seeded(c, v, "unit_code", found[v]) for c, v in told]
        return True

    def _reopened(self, unit: UnitToCompile, released: frozenset[str]) -> Mapping[str, float]:
        """The values that `unit` gives for the labels in `released`; none where a state is refused
        or ruling R1 does not take a value."""
        instance, opening = unit.binding.instance, self.opening
        values = {v: float(opening.x[i]) for v, i in opening.index.items()}
        reads = port_reads(self.problem.compiled.energies, instance)
        view = {**values, **port_values(reads, values)}
        streams = StreamStates(opening, unit)
        try:
            found: Mapping[str, float] = unit.model.reopened(  # type: ignore[attr-defined]
                instance, unit.wiring, view, released, streams
            )
        except (DomainError, StatePointRefusedError):
            return {}
        return found if not self.judged or _admissible(self.problem, found.items()) else {}

    def _reseed(self, target: _Target) -> bool:
        """Write the target's seed and the owned variables with it, or refuse the target; whether
        it was seeded."""
        vid = target.variable
        # Q1.R6 (2): no kind, or its seed refused
        found = self._own_seed(target) or self._t_seed_value(target)
        self.pending.discard(vid)
        if found is None:
            self._refuse(target)
            return False
        kind, value = found
        written = ((vid, value.h), *value.owned.items())
        if self.judged and not _admissible(self.problem, written):
            self._refuse(target)
            return False
        for name, seed in written:
            self.opening.write(name, seed)
        self.done.add(vid)
        self.freed.difference_update(_owned_reads(self.problem, target.unit))
        if self.unmark is not None:
            self.unmark(vid)
        if self.seeded is not None:
            self.seeded.append(Seeded(target.layout.connection, vid, kind, value.h))
        return True

    def _own_seed(self, target: _Target) -> tuple[str, ReseedValue] | None:
        """`_seed`; `None` also where its point evaluation is refused."""
        try:
            return _seed(self.opening, target.unit, target.port, target.layout)
        except (DomainError, StatePointRefusedError):
            return None

    def _t_seed_value(self, target: _Target) -> tuple[str, ReseedValue] | None:
        """`_fallback`; `None` also where its point evaluation is refused."""
        labelled = self.labelled - self.done
        try:
            return _fallback(self.opening, target.unit, target.layout, labelled)
        except (DomainError, StatePointRefusedError):
            return None
