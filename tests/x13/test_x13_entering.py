"""The amount columns of a point with a conserved basis in a problem with `MaterialModel.entering`
(F7-WO2c met X13 at their merge): each is the one-sided derivative, a component absent from every
inlet included (X13.A10, A11), or it is named in `no_derivative`. Run with `-s` for the numbers."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Final

import numpy as np
import pytest
from flash_support import masses
from reactor_support import POINT, SUBSTREAM, Reactor

from openflowsheet.material.model import (
    MaterialModel,
    OutputRequest,
    PhasePolicy,
    PointEvaluation,
    StateInputs,
)
from openflowsheet.units_v2.compile import material_spec

SHIFT: Final = ("CO", "H2O", "CO2", "H2")
AMMONIA: Final = ("N2", "H2", "NH3", "Ar")
#: name: components, summed feed, T, P, number of phases, the components without a derivative.
CASES: Final[dict[str, tuple[tuple[str, ...], list[float], float, float, int, set[str]]]] = {
    "products absent, two phases": (SHIFT, [1.0, 3.0, 0.0, 0.0], 440.0, 2.5e6, 2, set()),
    "reactant absent, two phases": (SHIFT, [0.0, 2.0, 1.0, 1.0], 440.0, 2.5e6, 2, set()),
    "products absent, one phase": (SHIFT, [1.0, 3.0, 0.0, 0.0], 800.0, 1e5, 1, set()),
    "reactant absent, one phase": (SHIFT, [0.0, 2.0, 1.0, 1.0], 800.0, 1e5, 1, set()),
    "inert absent, two phases": (AMMONIA, [1.0, 4.0, 0.0, 0.0], 340.0, 1e7, 2, {"Ar"}),
    "nothing can react": (SHIFT, [1.0, 0.0, 1.0, 0.0], 800.0, 1e5, 1, {"H2O", "H2"}),
}
OUTPUTS: Final = OutputRequest(
    per_phase=("h", "n"), mixture=("T", "enthalpy_flow", "entropy_flow"), volumes=True
)


def split(feed: Sequence[float], inlets: int) -> list[float]:
    """The feed in `inlets` unequal parts, one after the other."""
    parts = [1.0] if inlets == 1 else [0.25, 0.75]
    return [part * a for part in parts for a in feed]


def point(
    name: str, form: str, inlets: int, *, entering: bool
) -> tuple[MaterialModel, list[float]]:
    """The case's point on a reactor's model, opened, and its inputs. At PH the enthalpy is that of
    the case's state at its T."""
    names, feed, t, p, phases, _ = CASES[name]
    model = Reactor(names, [feed], "TP", t, p).model
    reacting = model._points[POINT].reacting
    model.entering = entering

    def register(point_id: str, first: str, parts: int) -> None:
        amounts = tuple(tuple(f"{point_id}{k}{c}" for c in names) for k in range(parts))
        model.state_point(
            point_id, StateInputs(amounts, (f"{point_id}a", f"{point_id}b")),
            material_spec(((first, "specific"), ("P", "specific"))), SUBSTREAM,
            PhasePolicy("method", "equilibrium"), OUTPUTS, reacting=reacting,
        )  # fmt: skip

    level = t
    if form == "PH":
        register("level", "T", 1)
        model.open("level", [*feed, t, p])
        found = model.evaluate("level", [*feed, t, p])
        flow = found.values[model._points["level"].outputs.index("enthalpy_flow")]
        level = flow / sum(m * a for m, a in zip(masses(names), feed, strict=True))
    register("p", "T" if form == "TP" else "h", inlets)
    inputs = [*split(feed, inlets), level, p]
    opened = model.open("p", inputs)
    assert len(opened.signature) == phases
    return model, inputs


def rows(found: PointEvaluation) -> np.ndarray:
    """Every derivative the evaluation has, a row over the inputs each."""
    return np.array(
        [
            *found.jacobian,
            *(r for slot in found.phase_amount_rows for r in slot),
            *found.phase_enthalpy_rows,
            *found.phase_volume_rows,
        ]
    )


def values(found: PointEvaluation) -> np.ndarray:
    """The values of `rows`."""
    amounts = [a for slot in found.phase_amounts for a in slot]
    return np.array(
        [*found.values, *amounts, *found.phase_enthalpies, *found.phase_volumes], dtype=float
    )


def one_sided(model: MaterialModel, inputs: list[float], j: int, step: float) -> np.ndarray:
    """d values / d inputs[j] from inputs[j] upwards, of second order."""

    def at(k: int) -> np.ndarray:
        moved = list(inputs)
        moved[j] += k * step
        return values(model.evaluate("p", moved))

    return np.asarray((4.0 * at(1) - at(2) - 3.0 * at(0)) / (2.0 * step))


@pytest.mark.parametrize("inlets", [1, 2])
@pytest.mark.parametrize("form", ["TP", "PH"])
@pytest.mark.parametrize("name", CASES)
def test_each_amount_column_is_the_derivative_or_named(name: str, form: str, inlets: int) -> None:
    names, feed, *_, without = CASES[name]
    model, inputs = point(name, form, inlets, entering=True)
    found = model.evaluate("p", inputs)
    exact, width = rows(found), len(names)
    amounts = range(width * inlets)
    assert found.no_derivative == tuple(j for j in amounts if names[j % width] in without)
    assert np.isfinite(exact).all()
    off = {}
    size = np.abs(exact[:, : width * inlets]).max(axis=1)
    # with as many phases as conserved rows the intensive rows vanish at (T, P): rounding only
    level = np.abs(values(found)) / sum(feed)
    vanishing = size <= 1e-9 * level
    size[vanishing] = np.where(level == 0.0, 1.0, level)[vanishing]
    for j in amounts:
        difference = one_sided(model, inputs, j, 2e-5)
        off[j] = float((np.abs(difference - exact[:, j]) / size).max())
    absent = [j for j in amounts if feed[j % width] == 0.0]
    kept = [j for j in amounts if j not in found.no_derivative]
    print(f"\n{name} {form} {inlets}: {max(off[j] for j in kept):.1e}, absent",
          {names[j % width]: f"{off[j]:.1e}" for j in absent})  # fmt: skip
    assert absent
    assert max(off[j] for j in kept) <= 1e-5
    for j in found.no_derivative:  # it is named for a reason
        assert off[j] > 1e-3


@pytest.mark.parametrize("form", ["TP", "PH"])
@pytest.mark.parametrize("name", CASES)
def test_the_switch_moves_no_bit(name: str, form: str) -> None:
    (on, inputs), (off, same) = (point(name, form, 2, entering=e) for e in (True, False))
    assert inputs == same
    a, b = on.evaluate("p", inputs), off.evaluate("p", inputs)
    assert values(a).tobytes() == values(b).tobytes()
    assert rows(a).tobytes() == rows(b).tobytes()
    assert b.no_derivative == ()


def test_a_dormant_point_names_every_amount() -> None:
    model, inputs = point("products absent, one phase", "TP", 2, entering=True)
    dormant = [0.0] * 8 + inputs[-2:]
    model.open("p", dormant)
    assert model.evaluate("p", dormant).no_derivative == tuple(range(8))
    model.entering = False
    assert model.evaluate("p", dormant).no_derivative == ()
