"""X08-WO4-B (DECISION LINE07-CR-1, Codex review item 6): native phase-boundary failures told
apart and made diagnostic on the public route's carrier alone (`V2CompiledRun.result`, a
`ContractResult`; X08 review ruling 1).

Cells: X08-WO4's step-0 table (`docs/F6_DECISIONS.md` `## X08-WO4`) over the paths MG-VB (X08's
MG face in a `std.flash` drum, MG-LL's material patch) and PR-LB (`cubic.pr-v1` W/H in a
`std.decanter`), each at its registered state and at its perturbation (DECISION X08-WO4-1:
MG-VB' at P 2.0e5 Pa, PR-LB' at z_W 2e-3); states and the boundary search are
`test_e_f5_7_boundary_paths`' (`test_indicators_cgt1._boundary`). The drum's T is placed by
its duty: the feed at T_feed, Q = ṁ (ĥ(T_drum) − ĥ(T_feed)), each ĥ the route's own feed ĥ at
that T (Q 0). The two sides of a path are its one-phase side (MG below T_bub, PR above T_bd)
and its two-phase side, 1 K (MG) or 2 K (PR) from the boundary.

- wrong regime: feed on the one-phase side, the drum on the two-phase side;
- zero flow: feed on the two-phase side, the drum on the one-phase side (an outlet vanishes);
  where that outlet's amount ends a two-phase attempt on its bound, the run restarts
  `vanishing_slot` and converges one-phase (W3 rulings §8, §14.1);
- ambiguous: the drum at `NEAR` = 1e-6 K inside its one-phase side, the feed at the one-phase
  point, no double: the closure's own `near_threshold` flag (tm_min 3e-8 to 4e-8; W3 rulings
  §14.2); on PR also a held root absent (the face's `present` cleared past a T); MG's root
  ambiguity is not producible (the MG face has no root choice);
- none (untracked): every slot `indicator_untracked` (the `track` double of
  `test_c3_tracked_screen_and_the_untracked_fall_to_the_closure`), the drum moved further into
  its one-phase side: the closure answers with margin (tm_min 0.05 to 0.16), so the blinded
  screen alone is not ambiguous (rulings §14.2 (b));
- numerical: the one-phase move under an iteration cap of 1.

Deterministic: fixed inputs, no wall clock, no randomness; each cell is one route run.
"""

from __future__ import annotations

import dataclasses
import functools
import math
import re
import sys
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / p) for p in ("tests/f6", "tests/f4", "tests", "tests/f5")]

import x08_methods as xm  # noqa: E402
from routed_support import MG_MASSES, mg_ll  # noqa: E402
from sheet_method import RUN_POLICY, ids  # noqa: E402
from test_indicators_cgt1 import VALUES, _boundary, _pr  # noqa: E402
from test_route_c3 import (  # noqa: E402
    PRESSURE,
    _connection,
    _fixed,
    _instance,
    _quantity,
    _SheetMaterial,
    revision,
)
from test_route_c3 import sheet_route as _sheet_route  # noqa: E402
from test_std_flash import TEMPERATURE  # noqa: E402
from test_v2_certificate_routing import PR_MASSES, PR_RECORDS, _pr_fresh  # noqa: E402
from test_x08_lock import x08_lock  # noqa: E402

from openflowsheet.application import v2_compiled_run as route  # noqa: E402
from openflowsheet.application.v2_compiled_run import run_v2_compiled  # noqa: E402
from openflowsheet.material import model as material_model  # noqa: E402
from openflowsheet.material.layout import ComponentFacts, MaterialFacts  # noqa: E402
from openflowsheet.phase import contract, multiphase  # noqa: E402
from openflowsheet.phase.contract import ContractResult  # noqa: E402
from openflowsheet.phase.types import Incipient  # noqa: E402
from openflowsheet.std.decanter import Decanter  # noqa: E402
from openflowsheet.std.flash import Flash  # noqa: E402

SUBSTREAM: Final = "mixed"
MG_LOCK: Final = x08_lock(("W", "HO"))
MG_RECORDS: Final = {c["id"]: c["record"] for c in MG_LOCK.document["components"]}


@dataclasses.dataclass(frozen=True)
class BoundaryPath:
    """One boundary path: the unit, its components and masses, the state (n, P) and the
    boundary T found on `test_e_f5_7_boundary_paths`' continuation."""

    name: str
    unit: str
    ports: tuple[str, ...]
    components: tuple[str, ...]
    masses: dict[str, float]
    records: dict[str, Any]
    n: tuple[float, float]
    p: float
    boundary: float
    #: the one-phase side's sign: T_one = boundary + side * offset
    side: float
    offset: float

    @property
    def one(self) -> float:
        return self.boundary + self.side * self.offset

    @property
    def two(self) -> float:
        return self.boundary - self.side * self.offset


@functools.cache
def path(name: str) -> BoundaryPath:
    if name.startswith("MG"):
        ref = VALUES["MG_VLE_BOUNDARY_PATH"]
        z, p = float(ref["zA"]), float(ref["P"]) if name == "MG-VB" else 2.0e5
        start = float(ref["T_from"])
        found = _boundary(xm.mg(), "LIQUID", (z, 1.0 - z), start, start + 20.0, p, "VAPOR")[2]
        return BoundaryPath(
            name, "std.flash", ("vapor", "liquid"), ("W", "HO"), dict(MG_MASSES), MG_RECORDS,
            (z, 1.0 - z), p, found, -1.0, 1.0,
        )  # fmt: skip
    ref = VALUES["PR_LLE_BOUNDARY_PATH"]
    z, p = float(ref["zW"]) if name == "PR-LB" else 2e-3, float(ref["P"])
    start = float(ref["T_from"])
    found = _boundary(_pr(("W", "H")), "FLUID", (z, 1.0 - z), start + 30.0, start, p, "FLUID.2")[2]
    return BoundaryPath(
        name, "std.decanter", ("vapor", "light", "heavy"), ("W", "H"), dict(PR_MASSES),
        PR_RECORDS, (z, 1.0 - z), p, found, 1.0, 2.0,
    )  # fmt: skip


PATHS: Final = ("MG-VB", "MG-VB'", "PR-LB", "PR-LB'")
#: The near cells' distance (K) of the drum's T from the boundary, inside the one-phase side:
#: tm_min is linear in it (2.9e-8 to 4.4e-8 at 1e-6 K), inside the closure's |tm_min| <= 1e-7 band.
NEAR: Final = 1e-6


def _document(at: BoundaryPath, t_feed: float, q: float) -> dict[str, Any]:
    """feed (n, t_feed, P) -> the path's drum (ΔP 0, Q_spec q) -> a sink on each port."""
    feed = _instance(
        "feed",
        "std.feed",
        {
            "t_spec": _quantity("temperature", "K", t_feed, TEMPERATURE),
            "p_spec": _quantity("pressure", "Pa", at.p, PRESSURE),
        },
    )
    drum = _instance("drum", at.unit, {"pressure_drop": _quantity("pressure", "Pa", 0.0, PRESSURE)})
    drum["semantic_role"] = "separator" if at.unit == "std.decanter" else "flash"
    sinks = [
        {**_instance(f"s_{port}", "std.sink", {}), "semantic_role": "product_sink"}
        for port in at.ports
    ]
    connections = [
        _connection("I", ("feed", "outlet"), ("drum", "inlet")),
        *(_connection(f"O_{port}", ("drum", port), (f"s_{port}", "inlet")) for port in at.ports),
    ]
    amounts = [
        _fixed(f"n_I_{c}", f"I@{SUBSTREAM}~n[{c}]", "molar_flow", "mol/s", a)
        for c, a in zip(at.components, at.n, strict=True)
    ]
    specifications = [*amounts, _fixed("q_drum", "drum~Q[duty]", "heat_rate", "W", q)]
    document = revision([feed, drum, *sinks], connections, specifications)
    document["component_set"]["components"] = [
        {"id": c, "record": at.records[c]} for c in at.components
    ]
    for definition in document["materials"]["definitions"]:
        for substream in definition["substreams"]:
            substream["components"] = list(at.components)
    return document


def _mg_fresh() -> tuple[Any, Any]:
    model = mg_ll()
    (composition,) = model._compositions.values()  # noqa: SLF001
    return model, composition.provider


@contextmanager
def _route(at: BoundaryPath) -> Iterator[pytest.MonkeyPatch]:
    """The route on the path's material, `std.flash` and `std.decanter` built by their
    factories (`test_std_flash.sheet_route`, `test_std_decanter.decanter_route`)."""
    fresh = _mg_fresh if at.unit == "std.flash" else _pr_fresh

    @dataclasses.dataclass(frozen=True)
    class Material(_SheetMaterial):
        @property
        def descriptor(self) -> Any:
            return type("Descriptor", (), {"id": "cubic.pr-v1"})()

        def fresh(self) -> Any:
            return fresh()

    facts = MaterialFacts(
        at.components, {c: ComponentFacts("mol", at.masses[c]) for c in at.components}, {}
    )
    with pytest.MonkeyPatch.context() as mp:
        units = _sheet_route.__wrapped__(mp)
        units["std.flash"] = lambda p: Flash(p["pressure_drop"])
        units["std.decanter"] = lambda p: Decanter(p["pressure_drop"])
        mp.setattr(route, "_material", lambda r, s, scales: Material(scales))
        mp.setattr(route, "_facts", lambda r, lock: facts)
        yield mp


@functools.cache
def _h_feed(name: str, t: float) -> float:
    """The route's feed ĥ (J/kg) at `t` (Q 0)."""
    at = path(name)
    with _route(at):
        found = run_v2_compiled(_document(at, t, 0.0), None, RUN_POLICY)  # type: ignore[arg-type]
    assert found.result.outcome == "CONVERGED", found.result.render()
    return float(found.problem.at(ids(found.problem.topology.layouts["I"])["h"], found.result.x))


def _duty(name: str, t_feed: float, t_drum: float) -> float:
    at = path(name)
    mass = sum(at.masses[c] * a for c, a in zip(at.components, at.n, strict=True))
    return mass * (_h_feed(name, t_drum) - _h_feed(name, t_feed))


# -- the mutations (test doubles) -----------------------------------------------------------------


def _feed_start(mp: pytest.MonkeyPatch) -> None:
    """The initializer opens the drum at the feed's state: its start reads Q as 0 (ĥ_D = ĥ_1),
    so the opening signature is the feed side's and Newton moves the drum to its T."""
    real = route._flash_start  # noqa: SLF001

    def start(problem: Any, unit: Any, terms: Any, decl: Any, *rest: Any) -> Any:
        states, fixed, values = rest
        duty = decl.owned_variables[1]
        return real(problem, unit, terms, decl, states, {**fixed, duty: 0.0}, values)

    mp.setattr(route, "_flash_start", start)


def _untracked(mp: pytest.MonkeyPatch) -> None:
    real = material_model.track

    def untracked(*args: Any) -> tuple[Incipient, ...]:
        return tuple(
            Incipient(e.phase, e.model, e.kind, e.w, e.root, None, "test double")
            for e in real(*args)
        )

    mp.setattr(material_model, "track", untracked)


def _root_absent(low: float, high: float) -> Callable[[pytest.MonkeyPatch], None]:
    """After the contract's opening, the face answers every root of `FLUID` absent at T in (`low`,
    `high`] (on the side away from the boundary): `multiphase._at` raises its own message."""

    def apply(mp: pytest.MonkeyPatch) -> None:
        real = multiphase._at  # noqa: SLF001
        armed = [False]  # after the contract's opening: the opening flashes are the real face's
        opening = contract._open  # noqa: SLF001

        def opened(*args: Any) -> Any:
            found = opening(*args)
            armed[0] = True
            return found

        mp.setattr(contract, "_open", opened)

        class Face:
            def __init__(self, face: Any) -> None:
                self.face = face

            def evaluate(self, model: str, t: Any, p: Any, n: Any) -> Any:
                values = self.face.evaluate(model, t, p, n)
                if armed[0] and model == "FLUID" and low < float(t[0]) <= high:
                    present = np.zeros_like(values.present)
                    return dataclasses.replace(values, present=present)
                return values

        def at(face: Any, model: str, t: float, p: float, n: Any, root: int) -> Any:
            return real(Face(face), model, t, p, n, root)

        mp.setattr(multiphase, "_at", at)

    return apply


def _none(mp: pytest.MonkeyPatch) -> None:
    del mp


@dataclasses.dataclass(frozen=True)
class Cell:
    path: str
    kind: str  # the class the cell produces: wrong_regime, zero_flow, ambiguous, numerical, none
    variant: str = ""


def _cells() -> list[Any]:
    found: list[Any] = []
    for name in PATHS:
        for kind in ("wrong_regime", "zero_flow", "ambiguous", "numerical"):
            found.append(pytest.param(Cell(name, kind), id=f"{name}-{kind}"))
        found.append(pytest.param(Cell(name, "none", "untracked"), id=f"{name}-none-untracked"))
        if name.startswith("PR"):
            found.append(pytest.param(Cell(name, "ambiguous", "root"), id=f"{name}-ambiguous-root"))
        else:
            reason = "not producible: the MG face has no root choice (X08-WO4 step-0 table)"
            found.append(
                pytest.param(
                    Cell(name, "ambiguous", "root"),
                    id=f"{name}-ambiguous-root",
                    marks=pytest.mark.xfail(strict=True, reason=reason),
                )
            )
    return found


CELLS: Final = _cells()


@functools.cache
def run(cell: Cell) -> Any:
    """The cell's route run (`V2CompiledRun`)."""
    at = path(cell.path)
    policy = RUN_POLICY
    mutate: Callable[[pytest.MonkeyPatch], None] = _none
    further = at.one + at.side * at.offset  # the one-phase side, twice as far from the boundary
    if cell.kind == "wrong_regime":
        t_feed, t_drum = at.one, at.two
    elif cell.kind == "zero_flow":
        t_feed, t_drum = at.two, at.one
    elif cell.kind == "numerical":
        t_feed, t_drum = at.one, at.two
        policy = dataclasses.replace(RUN_POLICY, max_iterations_per_attempt=1)
    elif cell.variant == "root":
        if not cell.path.startswith("PR"):
            raise AssertionError("not producible: the MG face has no root choice")
        t_feed, t_drum = at.one, further
        mutate = _root_absent(0.5 * (at.one + further), further + 4.0 * at.offset)
    elif cell.variant == "untracked":
        t_feed, t_drum = at.one, further
        mutate = _untracked
    else:  # ambiguous: the closure's own near_threshold flag, no double (rulings §14.2)
        t_feed, t_drum = at.one, at.boundary + at.side * NEAR
    q = _duty(cell.path, t_feed, t_drum)
    with _route(at) as mp:
        _feed_start(mp)
        mutate(mp)
        return run_v2_compiled(_document(at, t_feed, q), None, policy)  # type: ignore[arg-type]


# -- ruling 1's class map, on the carrier alone ---------------------------------------------------

#: By the coordinate kind a restart cause names and the value it moves to. `phase_wall(<why>,
#: <coordinate>:<subject>:<from>-><to>)` names both; `kernel_disagrees(<subject>, <value>)` and
#: `inadmissible(<subject>, <value>)` name the subject, whose kind the record's signature gives.
#: DECISION X08-WO4-B-1: a `zero_flow_form` moving to `present` (an outlet's flow vanished)
#: decides zero flow over a phase-set cause in the same run (both move together at a boundary);
#: a phase-set cause, or a form moving to `absent` (an outlet that was zero flows), wrong regime.
#: DECISION W3-R1-4-3: `vanishing_slot(<point>, <label>)` (W3 rulings §8, the restart that reads
#: a `BOUND_BLOCKED` on one slot's amounts as that slot's disappearance) is zero flow, as the
#: terminal `BOUND_BLOCKED` it replaces is (`BLOCKED` below); its kind is its own, not `phase_set`.
CAUSES: Final = {
    ("zero_flow_form", "present"): "zero_flow",
    ("phase_set", None): "wrong_regime",
    ("zero_flow_form", "absent"): "wrong_regime",
    ("vanishing_slot", None): "zero_flow",
}
TERMINAL: Final = {"zero_flow_conflict": "zero_flow"}
#: DECISION LINE07-X08-WO4-Q4: a vanishing outlet that ends `BOUND_BLOCKED` (its phase amount on
#: its lower bound) is zero flow when the terminal attempt observes an `amount:` (a blocked
#: variable that is a phase amount), else numerical.
BLOCKED: Final = ("BOUND_BLOCKED", "amount:", "zero_flow")
NOTES: Final = {"indicator_untracked": "ambiguous", "root_absent": "ambiguous"}
#: DECISION X08-WO4-C-2 (the map's precedence): a `root_absent` note decides ambiguous before a
#: failure outcome decides numerical; an `indicator_untracked` note only after it. C = 2 screens
#: leave the next-but-one slot untracked on ordinary runs (MG's LIQUID.2, PR's FLUID.3), so that
#: note alone does not make a failed run ambiguous.
BEFORE_FAILURE: Final = ("root_absent",)
NUMERICAL: Final = "numerical"
PRECEDENCE: Final = ("zero_flow", "wrong_regime")
#: The closure reasons that mean its tangent-plane test answered at the point (rulings §14.2 (a)).
ANSWERED: Final = ("stable", "witness", "within_tau_beta")
CAUSE: Final = re.compile(r"(\w+)\((.*)\)")


def _moves(record: Any) -> Iterator[tuple[str, str, str]]:
    """(coordinate kind, subject, new value) of a record's cause."""
    found = CAUSE.fullmatch(record.cause)
    if found is None:
        return
    word, args = found.groups()
    if word == "phase_wall":
        coordinate, rest = args.split(", ", 1)[1].split(":", 1)
        subject, value = rest.rsplit(":", 1)[0], rest.rsplit("->", 1)[1]
        yield coordinate, subject, value
    elif word == "vanishing_slot":
        subject, value = args.split(", ", 1)
        yield word, subject, value
    elif word in ("kernel_disagrees", "inadmissible"):
        subject, value = args.split(", ", 1)
        kinds = {s: c for c, s, _ in record.signature}
        yield kinds[subject], subject, value


def classify(result: ContractResult) -> str:
    classes = set()
    for record in result.attempts:
        for coordinate, _, value in _moves(record):
            key = (coordinate, value) if (coordinate, value) in CAUSES else (coordinate, None)
            if key in CAUSES:
                classes.add(CAUSES[key])
    for name in PRECEDENCE:
        if name in classes:
            return name
    word = CAUSE.fullmatch(result.message)
    if word is not None and word.group(1) in TERMINAL:
        return TERMINAL[word.group(1)]
    outcome, key, name = BLOCKED
    last = result.attempts[-1] if result.attempts else None
    if last is not None and last.core_outcome == outcome and last.decision == "terminal":
        if any(k.startswith(key) for k in last.observations):
            return name
    met = [note.split("(")[0] for record in result.attempts for note in record.notes]
    for word in (w for w in met if w in BEFORE_FAILURE and w in NOTES):
        return NOTES[word]
    if result.outcome != "CONVERGED":
        return NUMERICAL
    # rulings §5, §14.2 (W3-R1-6): on a converged run the closure's tangent-plane test is the
    # independent decider. An `indicator_untracked(P, L)` note reads ambiguous only where the
    # closure did not answer at P (the report's reason is not in ANSWERED), else it is skipped;
    # a closure report at `near_threshold` makes the run ambiguous. "Answered" is the report's
    # reason, not `tm_min` (None at C > 1 for a closure whose every trial reached an active phase;
    # D3-Q4: a C > 1 call with no answered trial and no solid also reads `stable`).
    answered = {point for point, report in result.closure if report.reason in ANSWERED}
    for record in result.attempts:
        for note in record.notes:
            word = note.split("(")[0]
            if word not in NOTES:
                continue
            if (
                word == "indicator_untracked"
                and note[len(word) + 1 :].rsplit(", ", 1)[0] in answered
            ):
                continue
            return NOTES[word]
    if any(report.near_threshold for _, report in result.closure):
        return "ambiguous"
    return "none"


DRUM: Final = "drum#drum"
SETS: Final = {"MG": ("LIQUID", "VAPOR+LIQUID"), "PR": ("FLUID", "FLUID+FLUID.2")}


def _params(reason: Callable[[Cell], str | None], items: tuple[str, ...] = ("",)) -> list[Any]:
    """`CELLS` (times `items`), each a strict xfail where `reason` names one."""
    found = []
    for param in CELLS:
        (cell,) = param.values
        for item in items:
            why = None if param.marks else reason(cell) if not item else reason_item(cell, item)
            marks = [*param.marks, *([pytest.mark.xfail(strict=True, reason=why)] if why else [])]
            values = (cell,) if not item else (cell, item)
            found.append(
                pytest.param(*values, id=param.id + (f"-{item}" if item else ""), marks=marks)
            )
    return found


def reason_item(cell: Cell, item: str) -> str | None:
    del cell, item  # every producible cell's items are on the carrier (X08-WO4-C)
    return None


def _decisive(result: ContractResult) -> int:
    """The first attempt whose decision restarted, else the last."""
    return next((k for k, r in enumerate(result.attempts) if r.decision == "restart"), -1)


@pytest.mark.parametrize("cell", _params(lambda c: None))
def test_the_four_classes_are_told_apart_on_the_carrier(cell: Cell) -> None:
    result = run(cell).result
    print(f"\n{cell}: {classify(result)}; {result.render()}")
    assert classify(result) == cell.kind


@pytest.mark.parametrize(("cell", "item"), _params(lambda c: None, ("v", "s", "r", "n")))
def test_each_diagnostic_item_with_its_value(cell: Cell, item: str) -> None:
    """(v) the decisive value, (s) the phase signature, (r) the attempted restart, (n) the
    nearest valid result, on the decisive attempt's record (`_decisive`)."""
    result = run(cell).result
    k = _decisive(result)
    record = result.attempts[k]
    one, two = SETS[cell.path[:2]]
    restarted = record.decision == "restart"
    if item == "s":
        drum = {s: v for c, s, v in record.signature if c == "phase_set"}[DRUM]
        assert drum == (two if cell.kind == "zero_flow" else one)
    elif item == "r":
        if restarted and record.cause.startswith("vanishing_slot("):
            # W3 rulings §14.1 (b) r: the cause names a slot, not a signature coordinate; the
            # restart opens the drum on the path's one-phase set
            nxt = result.attempts[k + 1]
            assert nxt.opening_source == "closure_projection"
            assert {s: v for c, s, v in nxt.signature if c == "phase_set"}[DRUM] == one
        elif restarted:
            nxt = result.attempts[k + 1]
            assert nxt.opening_source in ("closure_projection", "phase_rejected_trial")
            for coordinate, subject, value in _moves(record):
                assert (coordinate, subject, value) in set(nxt.signature)
        else:  # terminal or converged: no restart attempted, recorded as such
            assert record is result.attempts[-1] and record.decision in ("terminal", "converged")
            assert record.cause == ""
    elif item == "v":
        observed, notes = record.observations, record.notes
        if cell.kind == "wrong_regime":
            assert any(
                key.startswith((f"iota:{DRUM}:", f"tm_min:{DRUM}")) and value < 0.0
                for key, value in observed.items()
            ), observed
        elif cell.kind == "zero_flow":
            assert any(key.startswith(f"amount:{DRUM}:") for key in observed), observed
        elif cell.kind == "ambiguous" and not cell.variant:
            report = dict(result.closure)[DRUM]
            assert report.near_threshold and 1e-8 < report.tm_min <= 1e-7, report
        elif cell.kind == "none":
            report = dict(result.closure)[DRUM]
            assert any(note.startswith(f"indicator_untracked({DRUM}, ") for note in notes), notes
            assert report.reason == "stable" and report.tm_min > 1e-7, report
        elif cell.kind == "ambiguous":
            assert any(note.startswith(f"root_absent({DRUM}, ") for note in notes), notes
        else:
            assert observed["residual_norm"] == result.attempts[-1].observations["residual_norm"]
            assert math.isfinite(observed["residual_norm"]) and observed["residual_norm"] > 0.0
    else:
        nearest = result.nearest
        if result.converged:
            assert nearest.kind == "converged_attempt"
            assert nearest.attempt == result.attempts[-1].attempt
            assert np.array_equal(nearest.x, result.x) and nearest.signature == result.signature
        else:
            assert nearest is not None and nearest.kind == "accepted_step", nearest
            assert nearest.attempt == result.attempts[-1].attempt
            assert nearest.signature == result.attempts[-1].signature
            assert math.isfinite(nearest.residual_norm)


@functools.cache
def _f_b1(max_attempts: int) -> Any:
    """X08-WO4-B finding F-B1's reproducer (PR-LB, the feed at T_bd - 1 K, the drum's duty for
    T_bd + 2 K, `_feed_start`) under `max_attempts`."""
    at = path("PR-LB")
    t_feed = at.boundary - 1.0
    q = _duty("PR-LB", t_feed, at.one)
    policy = dataclasses.replace(RUN_POLICY, max_attempts=max_attempts)
    with _route(at) as mp:
        _feed_start(mp)
        return run_v2_compiled(_document(at, t_feed, q), None, policy)  # type: ignore[arg-type]


F_B1_CAUSE: Final = f"vanishing_slot({DRUM}, FLUID.2)"
F_B1_AMOUNT: Final = f"amount:{DRUM}:FLUID.2"


def test_f_b1_the_logged_reproducer_ends_on_the_carrier() -> None:
    """F-B1's reproducer (`_f_b1`) returns its `ContractResult` on the public route, no
    `DomainError` escapes `contract.solve` (X08-WO4-C), and the carrier tells the class: the
    heavy outlet vanishes on its bound, zero flow. It now converges through the vanishing-slot
    restart (W3 rulings §8, §14.1): attempt 0 ends `BOUND_BLOCKED` and its record carries the
    slot's amount; the drum ends one-phase, its closure stable."""
    found = _f_b1(RUN_POLICY.max_attempts)
    result = found.result
    assert isinstance(result, ContractResult)
    assert result.outcome == "CONVERGED", result.render()
    first = result.attempts[0]
    assert (first.core_outcome, first.decision, first.cause) == (
        "BOUND_BLOCKED",
        "restart",
        F_B1_CAUSE,
    ), result.render()
    assert F_B1_AMOUNT in first.observations, first.observations
    assert {s: v for c, s, v in result.signature if c == "phase_set"}[DRUM] == "FLUID"
    report = dict(result.closure)[DRUM]
    assert report.reason == "stable" and report.tm_min is not None and report.tm_min > 1e-7
    assert classify(result) == "zero_flow", result.render()


def test_f_b1_under_one_attempt_keeps_the_class() -> None:
    """F-B1 at `max_attempts = 1` (W3 rulings §14.1 (b)): the refused restart's cause stays on the
    terminal record with the slot's amount, so the class is zero flow from the cause."""
    result = _f_b1(1).result
    assert result.outcome == "ATTEMPTS_EXHAUSTED", result.render()
    (record,) = result.attempts
    assert (record.core_outcome, record.decision, record.cause) == (
        "BOUND_BLOCKED",
        "terminal",
        F_B1_CAUSE,
    ), result.render()
    assert F_B1_AMOUNT in record.observations, record.observations
    assert classify(result) == "zero_flow", result.render()


def test_a_terminal_amount_block_without_a_cause_is_zero_flow() -> None:
    """DECISION LINE07-X08-WO4-Q4's terminal branch, for blocks outside §8's domain (W3 rulings
    §14.1 (b)): the one-attempt F-B1 record with its cause cleared is zero flow by its `amount:`
    observation; with that observation removed too, numerical."""
    result = _f_b1(1).result
    (record,) = result.attempts
    bare = dataclasses.replace(record, cause="")
    assert classify(dataclasses.replace(result, attempts=(bare,))) == "zero_flow"
    observed = {k: v for k, v in record.observations.items() if not k.startswith("amount:")}
    assert observed != dict(record.observations)
    bare = dataclasses.replace(bare, observations=observed)
    assert classify(dataclasses.replace(result, attempts=(bare,))) == NUMERICAL
