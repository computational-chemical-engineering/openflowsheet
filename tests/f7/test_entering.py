"""The column of a component at zero amount (F7-WO2c; `docs/derivations/F7-absent.md` section 6):
F7.AB1, AB3 to AB7, AB9, AB10 and AB14. The reference values are `f7_absent.json`'s, from the
document's own 50-digit equation of state. Run with `-s` for the numbers."""

from __future__ import annotations

import functools
import json
import struct
import subprocess
import sys
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest
import scipy.sparse as sp

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests" / d) for d in ("f4", "f5", "f7")]

import x08_methods as xm  # type: ignore[import-not-found]  # noqa: E402
from compose_support import (  # type: ignore[import-not-found]  # noqa: E402
    SUBSTREAM,
    legacy_lock,
    method,
)
from edge_states import w3  # type: ignore[import-not-found]  # noqa: E402
from material_support import POLICY  # type: ignore[import-not-found]  # noqa: E402
from probes import ProbeSteadyTank, ProbeTank  # type: ignore[import-not-found]  # noqa: E402
from tank_support import POINT, VOLUME, TankCase  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.dynamic.index import IndexGuard, _condition  # noqa: E402
from openflowsheet.material import model as model_module  # noqa: E402
from openflowsheet.material.model import (  # noqa: E402
    Composition,
    MaterialModel,
    OutputRequest,
    PhasePolicy,
    PointEvaluation,
    StateInputs,
)
from openflowsheet.material.scales import energy_scales  # noqa: E402
from openflowsheet.methods.compose import compose  # noqa: E402
from openflowsheet.methods.delegated_face import DelegatedProvider, delegated_face  # noqa: E402
from openflowsheet.phase import multiphase as mp  # noqa: E402
from openflowsheet.phase.labels import PhaseId  # noqa: E402
from openflowsheet.phase.multiphase import FaceRows, Slot, implicit_rows  # noqa: E402
from openflowsheet.units_v2.compile import material_spec  # noqa: E402

SCRIPT: Final = ROOT / "docs" / "derivations" / "scripts" / "f7_absent.py"
JSON: Final[dict[str, Any]] = json.loads(SCRIPT.with_suffix(".json").read_text("utf-8"))
CASES: Final[dict[str, Any]] = JSON["cases"]
NAMES: Final[list[str]] = JSON["components"]
HCL: Final = NAMES.index("HCl")
WILSON: Final = "composed.wilson-ig-v2"
PR_C1: Final = "composed.pr-c1-v1"
SPECS: Final = {
    "TP": material_spec((("T", "specific"), ("P", "specific"))),
    "PH": material_spec((("h", "specific"), ("P", "specific"))),
    "PS": material_spec((("s", "specific"), ("P", "specific"))),
}


def _face() -> Any:
    return w3.cubic().face


@functools.cache
def _state(name: str) -> tuple[float, float, tuple[Slot, ...]]:
    """A registered state: T, P and its slots, each on the root whose volume is the JSON's."""
    case = CASES[name]
    t, p, slots = float(case["T"]), float(case["P"]), []
    for k, phase in enumerate(case["phases"]):
        n = tuple(phase["n"])
        values = _face().evaluate("FLUID", np.array([t]), np.array([p]), np.array([n]))
        row = int(np.nanargmin(np.abs(values.v.value[:, 0] / phase["v"] - 1.0)))
        root = int(values.branch[row, 0])  # type: ignore[index]
        slots.append(Slot(PhaseId("FLUID", None, k + 1), "FLUID", root, n))
    return t, p, tuple(slots)


def _amounts(slots: Sequence[Slot]) -> np.ndarray:
    return np.asarray(np.sum([s.n for s in slots], axis=0))


def _rows(name: str, form: str, **given: Any) -> FaceRows:
    """The rows at a registered state; at PH and PS with H and S fixed (`d_target` (0, 1))."""
    t, p, slots = _state(name)
    given = {"d_target": None if form in ("TP", "TV") else (np.zeros(5), 1.0)} | given
    return implicit_rows(_face(), slots, _amounts(slots), p, t, form, 0.0, **given)  # type: ignore[arg-type]


def _entries(name: str, rows: FaceRows, c: int) -> dict[str, float]:
    found = {"t": float(rows.temperature[c]), "p": 0.0}
    if rows.pressure is not None:
        found["p"] = float(rows.pressure[c])
    for k in range(len(rows.amounts)):
        for i, other in enumerate(NAMES):
            found[f"n[{k}][{other}]"] = float(rows.amounts[k, i, c])
    return found


def _off(name: str, found: dict[str, float], expected: dict[str, float]) -> float:
    """The worst difference, relative to the entry or to 1e-6 of T, P or 1 mol/mol."""
    floor = {"t": 1e-6 * CASES[name]["T"], "p": 1e-6 * CASES[name]["P"], "v": 0.0}
    return max(
        abs(value - expected[key]) / max(abs(expected[key]), floor.get(key, 1e-6))
        for key, value in found.items()
    )


COLUMNS: Final = [
    (name, *key.split("/"))
    for name, case in CASES.items()
    for key in case["columns"]
    if not key.endswith("/UV")
]


@pytest.mark.parametrize(("name", "component", "form"), COLUMNS)
def test_ab1_the_entering_column_is_the_derivation(name: str, component: str, form: str) -> None:
    """F7.AB1 at (T, P), (P, H) and (T, V); without `entering` the column misses it by 1."""
    c, expected = NAMES.index(component), CASES[name]["columns"][f"{component}/{form}"]
    rows = _rows(name, form, entering=True)
    off = _off(name, _entries(name, rows, c), expected)
    today = _off(name, _entries(name, _rows(name, form), c), expected)
    print(f"\n{name} {component} {form}: {off:.1e}, without {today:.1e}")
    assert off <= 1e-8
    assert today >= 1.0 - 1e-12
    assert rows.no_derivative == ()


@pytest.mark.parametrize("dropped", ["mixing", "d ln phi", "dh", "phi"])
def test_ab1_sees_each_term(dropped: str, monkeypatch: pytest.MonkeyPatch) -> None:
    """AB1's floor: one term of g_c or s_p less moves A2's HCl column at (P, H) by over 1e-3."""
    which, part = {"dh": (1, "d_n"), "phi": (0, "value")}.get(dropped, (0, "d_n"))
    real = mp.entering_columns

    def patched(form: Any, at: Any, *rest: Any) -> Any:
        changed = []
        for pair, n in zip(at.fields, at.amounts, strict=True):
            cut = getattr(pair[which], part).copy()
            cut[..., HCL] = cut[..., HCL] + 1.0 / n.sum() if dropped == "mixing" else 0.0
            new = replace(pair[which], **{part: cut})
            changed.append((new, pair[1]) if which == 0 else (pair[0], new))
        return real(form, replace(at, fields=changed), *rest)

    monkeypatch.setattr(mp, "entering_columns", patched)
    found = _entries("A2", _rows("A2", "PH", entering=True), HCL)
    off = _off("A2", found, CASES["A2"]["columns"]["HCl/PH"])
    print(f"\nwithout {dropped}: {off:.1e}")
    assert off > 1e-3


# -- AB3: only a dynamic problem has the switch --------------------------------------------------


def _model(provider: Any = None) -> MaterialModel:
    found: MaterialModel = w3.material(provider)
    return found


def _legacy(identifier: str) -> MaterialModel:
    """A model over a delegating method on its legacy lock."""
    lock, descriptor = legacy_lock(identifier), method(identifier)
    composition = Composition(
        SUBSTREAM, descriptor.id, descriptor.version, compose(descriptor, lock, SUBSTREAM)
    )
    return MaterialModel(lock, [composition], energy_scales(POLICY))


def _evaluated(
    model: MaterialModel,
    form: str,
    inputs: Sequence[float],
    *,
    entering: bool = True,
    phases: PhasePolicy = PhasePolicy("method", "equilibrium"),  # noqa: B008
    **outputs: Any,
) -> PointEvaluation:
    """One point on `model`, opened and evaluated at `inputs` with the switch as given."""
    model.entering = entering
    (composition,) = model._compositions
    model.state_point(
        "p",
        StateInputs((tuple(f"n{c}" for c in range(len(inputs) - 2)),), ("a", "b")),
        SPECS[form],
        composition,
        phases,
        OutputRequest(**({"per_phase": ("h", "n"), "mixture": ("T", "enthalpy_flow")} | outputs)),
    )
    if phases.candidates == "method":
        model.open("p", inputs)
    return model.evaluate("p", inputs)


def _at(name: str, form: str) -> tuple[float, ...]:
    """The inputs of a point at a registered state: its amounts, h or s per kg (or T), and P."""
    t, p, slots = _state(name)
    n = tuple(_amounts(slots).tolist())
    found = _evaluated(
        _model(), "TP", (*n, t, p), mixture=("enthalpy_flow", "entropy_flow"), per_phase=("n",)
    )
    mass = float(np.dot(_face().molar_masses, n))
    value = {"TP": t, "PH": found.values[-2] / mass, "PS": found.values[-1] / mass}
    return (*n, value[form], p)


def _packed(found: PointEvaluation) -> bytes:
    return b"".join(struct.pack(f"<{len(row)}d", *row) for row in found.jacobian)


@pytest.mark.parametrize("name", ["A1", "A2"])
def test_ab3_the_switch_moves_only_the_absent_columns(name: str) -> None:
    """AB3's control on a point: the switch changes the columns of the components at zero amount and
    no bit of the others; without it `no_derivative` is ()."""
    inputs = _at(name, "PH")
    off = _evaluated(_model(), "PH", inputs, entering=False)
    on = _evaluated(_model(), "PH", inputs)
    assert off.no_derivative == on.no_derivative == ()
    assert struct.pack(f"<{len(on.values)}d", *on.values) == struct.pack(
        f"<{len(off.values)}d", *off.values
    )
    moved = np.any(np.array(on.jacobian) != np.array(off.jacobian), axis=0)
    assert moved.tolist() == [a == 0.0 for a in inputs[:5]] + [False, False]


def test_ab3_a_steady_problem_does_not_set_it(monkeypatch: pytest.MonkeyPatch) -> None:
    """`compile_units` sets the switch for the dynamic tank and not for the steady one; forced on
    there, the control, it changes the Jacobian."""
    calls: list[bool] = []
    real = model_module.implicit_rows

    def spy(*args: Any, **kwargs: Any) -> FaceRows:
        calls.append(kwargs["entering"])
        return real(*args, **kwargs)

    *n, h, p = _at("A2", "PH")
    monkeypatch.setattr(model_module, "implicit_rows", spy)
    feed = (n, h, p)
    steady = TankCase(ProbeSteadyTank(), feed, {"duty": 0.0, "pressure": p})
    assert steady.model.entering is False
    assert steady.model.detached().entering is False
    dynamic = _dynamic("A2")
    assert dynamic.model.entering is True
    assert dynamic.model.detached().entering is True
    x = _opened(dynamic, "A2")
    calls.clear()
    dynamic.problem.jacobian(x)
    assert calls and all(calls)


# -- AB4: the delegated face ---------------------------------------------------------------------


def test_ab4_the_delegated_face_answers_an_absent_component() -> None:
    """On `wilson-ig-v2` with H2O absent: dh/dn and d ln phi_j/dn of the face with the switch are
    the one-sided differences; without it they are +0.0. The other columns keep their bits."""
    face = delegated_face(compose(method(WILSON), legacy_lock(WILSON), SUBSTREAM))
    assert face is not None
    provider = DelegatedProvider(face)
    t, p, n, c, step = 350.0, 1e5, np.array([0.4, 0.6, 0.0]), 2, 1e-7

    def values(on: bool, amount: float) -> Any:
        moved = n.copy()
        moved[c] = amount
        used = (provider.entering if on else provider).face
        return used.evaluate("LIQUID", np.array([t]), np.array([p]), moved[None])

    on, off = values(True, 0.0), values(False, 0.0)
    ends = [values(False, k * step) for k in (1, 2)]
    worst = 0.0
    for name, at in (("h", ()), ("ln_phi", (0,)), ("ln_phi", (1,))):
        fields = [getattr(v, name) for v in (on, off, *ends)]
        exact, today = (float(f.d_n[(0, 0, *at, c)]) for f in fields[:2])
        here, first, second = (float(f.value[(0, 0, *at)]) for f in fields[1:])
        difference = (4.0 * first - second - 3.0 * here) / (2.0 * step)
        worst = max(worst, abs(exact / difference - 1.0))
        assert today == 0.0
        for part in ("value", "d_t", "d_p"):
            assert np.array_equal(getattr(fields[0], part), getattr(fields[1], part))
        assert np.array_equal(fields[0].d_n[..., :c], fields[1].d_n[..., :c])
    print(f"\nwilson-ig-v2: {worst:.1e}, dh/dn {float(on.h.d_n[0, 0, c])!r}")
    assert worst <= 1e-5


def test_ab4_a_delegated_point_has_the_derivative() -> None:
    """A two-phase PH point of `wilson-ig-v2` with H2O absent: every column against one-sided
    differences of re-solved points (the rows need the face's columns); without the switch H2O's
    column is off by its own size."""
    n = (0.4, 0.6, 0.0)
    low, high = (
        _evaluated(_legacy(WILSON), "TP", (*n, t, 1e5), mixture=("enthalpy_flow",), per_phase=())
        for t in (330.0, 380.0)
    )
    model = _legacy(WILSON)
    mass = float(np.dot(model._masses(next(iter(model._compositions.values()))), n))
    h = 0.5 * (low.values[-1] + high.values[-1]) / mass
    inputs = (*n, h, 1e5)
    found = _evaluated(model, "PH", inputs)
    assert len(found.amounts) == 2 and found.no_derivative == ()
    today = _evaluated(_legacy(WILSON), "PH", inputs, entering=False)
    step = 1e-5
    moved = [
        np.array(model.evaluate("p", (*n[:2], k * step, h, 1e5)).values)  # the opening's set
        for k in (0, 1, 2)
    ]
    difference = (4.0 * moved[1] - moved[2] - 3.0 * moved[0]) / (2.0 * step)
    size = np.max(np.abs(np.array(found.jacobian))[:, :3], axis=1)
    size = np.where(size > 0.0, size, 1.0)
    errors = [
        float(np.max(np.abs(np.array(e.jacobian)[:, 2] - difference) / size))
        for e in (found, today)
    ]
    print(f"\nwilson-ig-v2 point: {errors[0]:.1e}, without {errors[1]:.1e}")
    assert errors[0] <= 1e-5
    assert errors[1] > 1e-2


# -- AB5 and AB6: what is not the derivative -----------------------------------------------------


def _zero_bits(values: Any) -> bool:
    return all(struct.pack("<d", v) == bytes(8) for v in np.asarray(values).ravel().tolist())


def test_ab5_the_entropy_row() -> None:
    """At (P, S) the entering amount is shared and nothing else moves; the column is named."""
    rows = _rows("A2", "PS", entering=True)
    expected = CASES["A2"]["columns"]["HCl/TP"]
    found = [float(rows.amounts[k, HCL, HCL]) for k in range(2)]
    assert all(abs(s / expected[f"n[{k}][HCl]"] - 1.0) <= 1e-8 for k, s in enumerate(found))
    assert _zero_bits(np.delete(rows.amounts[:, :, HCL], HCL, axis=1))
    assert rows.pressure is not None
    assert _zero_bits([rows.temperature[HCL], rows.pressure[HCL]])
    assert rows.no_derivative == (0, 1, HCL)


def test_ab5_the_points() -> None:
    """The entropy as specification or output is named; (T, P) and (P, H) without it are not."""
    held = _at("A2", "PS")
    found = _evaluated(_model(), "PS", held)
    absent = (0, 1, HCL)
    assert found.no_derivative == absent
    assert np.isfinite(np.array(found.jacobian)).all()
    assert sum(r[HCL][HCL] for r in found.phase_amount_rows) == pytest.approx(1.0, abs=1e-15)
    for name, form in (("A1", "TP"), ("A1", "PH"), ("A2", "PH")):
        inputs = _at(name, form)
        assert _evaluated(_model(), form, inputs).no_derivative == ()
        for outputs in ({"per_phase": ("h", "n", "s")}, {"mixture": ("T", "entropy_flow")}):
            named = _evaluated(_model(), form, inputs, **outputs)
            assert named.no_derivative == absent
            assert np.isfinite(np.array(named.jacobian)).all()


def test_ab6_two_phases_without_a_face() -> None:
    """Two phases of one present component without a face solution: every absent column +0.0 and
    named. No shipped method opens so (`pr-c1-v1` over NH3 refuses the split), so the evaluation is
    made by hand."""
    model = _legacy(PR_C1)
    inputs = (0.0, 0.0, 1.0, 0.0, 0.0, 300.0, 3e6)
    _evaluated(model, "TP", inputs)
    ones = (1.0,) * 7
    given = PointEvaluation(
        (1.0,), (ones,), 300.0, 0, 0.0, 0.0, (0.5, 0.5),
        phase_amount_rows=((ones,) * 5,) * 2, phase_enthalpy_rows=(ones,) * 2,
        phase_volume_rows=(ones,) * 2,
    )  # fmt: skip
    found = model._named(model._points["p"], inputs, given)
    kept = [0.0, 0.0, 1.0, 0.0, 0.0, 1.0, 1.0]
    assert found.no_derivative == (0, 1, 3, 4)
    for rows in (found.jacobian, found.phase_enthalpy_rows, found.phase_volume_rows):
        assert all(list(row) == kept for row in rows)
    assert all(list(row) == kept for slot in found.phase_amount_rows for row in slot)


def test_ab6_a_component_no_active_phase_holds() -> None:
    """Liquid NH3 of `pr-c1-v1` holds no N2: +0.0 and named, at a point and on a face."""
    inputs = (0.0, 0.0, 1.0, 0.0, 0.0, 300.0, 3e6)
    found = _evaluated(_legacy(PR_C1), "TP", inputs)
    assert found.phase_models == ("LIQUID",)
    assert found.no_derivative == (0, 1, 3, 4)
    assert _zero_bits(np.array(found.jacobian)[:, [0, 1, 3, 4]])
    assert _zero_bits(np.array(found.phase_amount_rows)[:, :, [0, 1, 3, 4]])

    class Without:
        supports = {"FLUID": tuple(c for c in NAMES if c != "HCl")}  # noqa: RUF012

        def __getattr__(self, name: str) -> Any:
            return getattr(_face(), name)

    t, p, slots = _state("A2")
    rows = implicit_rows(
        Without(), slots, _amounts(slots), p, t, "PH", 0.0, (np.ones(5), 1.0), entering=True
    )
    assert rows.no_derivative == (HCL,)
    assert _zero_bits(rows.amounts[:, :, HCL]) and _zero_bits([rows.temperature[HCL]])


def test_ab6_beta_and_adsorbed_slots() -> None:
    t, p, slots = _state("A2")
    z = _amounts(slots)
    distinct = (slots[0], Slot(PhaseId("FLUID", None, 2), "FLUIDX", slots[1].root, slots[1].n))
    beta = implicit_rows(w3._Two(), distinct, z, p, t, "PBETA", 0.5, phase="FLUIDX", entering=True)
    assert beta.no_derivative == (0, 1, HCL)
    assert _zero_bits(beta.amounts[:, :, HCL])
    solid = Slot(PhaseId("SOLID", None, 1), xm.LG_SOLID, 0, (0.5, 1.0))
    rows = implicit_rows(
        xm.langmuir(), (solid,), np.array([0.5, 0.0]), 1e5, 298.15, "TP", entering=True
    )
    assert rows.no_derivative == (1,)


def test_ab6_the_dormant_point() -> None:
    """All amounts +0.0 (sheet C4): labels and +0.0 rows, so every amount's column is named."""
    inputs = (0.0,) * 5 + (400.0, 1e5)
    assert _evaluated(_model(), "TP", inputs).no_derivative == (0, 1, 2, 3, 4)
    assert _evaluated(_model(), "TP", inputs, entering=False).no_derivative == ()


def test_ab6_a_column_the_face_does_not_answer() -> None:
    """A face whose d ln phi/dn_c is not finite at n_c = 0: no column, and it is named."""

    class Silent:
        def __getattr__(self, name: str) -> Any:
            return getattr(_face(), name)

        def evaluate(self, *args: Any) -> Any:
            found = _face().evaluate(*args)
            d_n = found.ln_phi.d_n.copy()
            d_n[..., HCL] = np.nan
            return replace(found, ln_phi=replace(found.ln_phi, d_n=d_n))

    t, p, slots = _state("A2")
    rows = implicit_rows(Silent(), slots, _amounts(slots), p, t, "TP", entering=True)
    assert rows.no_derivative == (HCL,)
    assert np.isfinite(rows.amounts).all() and _zero_bits(rows.amounts[:, :, HCL])


# -- AB7 and AB9: rank and matching --------------------------------------------------------------


def test_ab7_the_rank_estimate_sees_the_entry() -> None:
    """The drum of section 4 is regular with the derivative and singular without its entry; the
    full recycle of what one phase keeps is singular with it and passes with zero rows."""
    rank = JSON["rank"]
    drum = np.array(rank["drum"]["scaled matrix"])
    found = _condition(sp.csc_matrix(drum)).rcond_1
    assert found == pytest.approx(0.0571996, rel=1e-6)
    drum[2, 2] = 0.0
    assert _condition(sp.csc_matrix(drum)).rcond_1 is None
    keeps = np.array([[1.0, -1.0], [-1.0, 1.0]])
    zero = np.array([[1.0, -1.0], [0.0, 1.0]])
    assert _condition(sp.csc_matrix(keeps)).rcond_1 is None
    assert _condition(sp.csc_matrix(zero)).rcond_1 == pytest.approx(0.25, rel=1e-6)


def _dynamic(name: str) -> TankCase:
    *n, h, p = _at(name, "PH")
    return TankCase(
        ProbeTank(VOLUME, substream=w3.SUBSTREAM), (n, h, p), {"duty": 0.0, "flow": 5.0}
    )


def _opened(case: TankCase, name: str) -> np.ndarray:
    """The tank's columns with its contents at a registered state, the rest at 1; opened."""
    *n, h, p = _at(name, "PH")
    state = dict.fromkeys(case.problem.variable_ids, 1.0)
    state |= dict(zip(case.amounts, n, strict=True)) | {case.h: h, case.p: p}
    x = case.vector(state)
    case.model.open(POINT, case.problem.point_inputs(POINT, x))
    return x


@pytest.mark.parametrize("name", ["A1", "A2"])
def test_ab9_the_matching_does_not_depend_on_the_switch(name: str) -> None:
    partitions = []
    for entering in (True, False):
        case = _dynamic(name)
        case.model.entering = entering
        x = _opened(case, name)
        guard = IndexGuard(case.problem, case.compiled.spec.differential_map or ())
        try:
            guard.check_structure("s")
        finally:
            partitions.append((guard._algebraic["s"], case.problem.pattern()))
        case.problem.jacobian(x)
    assert partitions[0] == partitions[1]


# -- AB10: traces --------------------------------------------------------------------------------

TRACES: Final = [("A1", "PH"), ("A2", "TP"), ("A2", "PH"), ("A1", "TP")]


def _volume_column(slots: Sequence[Slot], rows: FaceRows, t: float, p: float) -> float:
    """dV/dN of HCl from the rows, V = sum_p n_p v_p, by the chain rule."""
    total = 0.0
    for k, s in enumerate(slots):
        n = np.array(s.n)
        at = mp._at(_face(), "FLUID", t, p, n, s.root)
        values = _face().evaluate("FLUID", np.array([t]), np.array([p]), n[None])
        v_n = values.v.d_n[mp.held_root(values, s.root), 0]
        moved = rows.amounts[k, :, HCL]
        total += float((at.v + n.sum() * v_n) @ moved)
        total += float(n.sum()) * at.v_t * float(rows.temperature[HCL])
    return total


def _solved(name: str, form: str, x: float) -> tuple[FaceRows, float]:
    """The regular rows with HCl at `x` of the total, the specification's values kept, and dV."""
    t, p, slots = _state(name)
    z = _amounts(slots)
    total = sum(sum(s.n) * mp._at(_face(), "FLUID", t, p, np.array(s.n), s.root).h for s in slots)
    target = total if form == "PH" else 0.0
    trace = z.copy()
    trace[HCL] = x * z.sum()
    share = 1.0 / len(slots)
    start = [Slot(s.phase, s.model, s.root, (*s.n[:HCL], trace[HCL] * share)) for s in slots]
    found, t, *_ = mp.solve_set(_face(), start, trace, p, t, form, target)  # type: ignore[arg-type]
    by_phase = {s.phase: s for s in found}
    solved = [by_phase[s.phase] for s in slots]  # the registered order
    d_target = None if form == "TP" else (np.zeros(5), 1.0)
    rows = implicit_rows(_face(), solved, trace, p, t, form, target, d_target)  # type: ignore[arg-type]
    for s in solved:
        assert s.n[HCL] > 0.0
    return rows, _volume_column(solved, rows, t, p)


@pytest.mark.parametrize(("name", "form"), TRACES)
def test_ab10_the_regular_rows_tend_to_the_entering_column(name: str, form: str) -> None:
    limit = _entries(name, _rows(name, form, entering=True), HCL)
    worst = 0.0
    for x in (1e-300, 1e-100, 1e-30, 1e-16):
        worst = max(worst, _off(name, _entries(name, _solved(name, form, x)[0], HCL), limit))
    print(f"\n{name} {form}: {worst:.1e}")
    assert worst <= 1e-10


@pytest.mark.parametrize(("name", "form"), TRACES[:3])
def test_ab10_the_regular_rows_at_a_trace(name: str, form: str) -> None:
    expected = JSON["traces"][f"{name}/{form}"]
    worst = 0.0
    for x in (1e-2, 1e-4, 1e-6, 1e-8):
        rows, volume = _solved(name, form, x)
        found = _entries(name, rows, HCL)
        kept = {key: found[key] for key in ("t", "n[0][HCl]")} | {"v": volume}
        worst = max(worst, _off(name, kept, expected[f"1e-{round(-np.log10(x))}"]))
    entering = _entries(name, _rows(name, form, entering=True), HCL)
    coarse = _off(name, {k: entering[k] for k in ("t", "n[0][HCl]")}, expected["1e-2"])
    print(f"\n{name} {form}: {worst:.1e}; the entering column at 1e-2 off by {coarse:.1e}")
    assert worst <= 1e-8
    assert coarse > 1e-3


# -- AB14 ----------------------------------------------------------------------------------------


def test_ab14_the_derivation_script() -> None:
    done = subprocess.run(
        [sys.executable, str(SCRIPT), "--check"], capture_output=True, text=True, check=False
    )
    assert done.returncode == 0, done.stdout + done.stderr
