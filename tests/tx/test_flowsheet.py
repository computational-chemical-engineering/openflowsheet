"""TX-4 and TX-9B as flowsheets of built-in units (`docs/design/TX-design.md` section 5, WO5), from
their documents through the route that a document takes, judged by
`docs/derivations/TX-registration.md` as the problems of `test_registered.py` are: TX-A1, A2, A6, A7
and A17."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import numpy as np
import pytest
from cases import REFERENCE  # type: ignore[import-not-found]
from documents import (  # type: ignore[import-not-found]
    CASES,
    POINT,
    Flowsheet,
    bound,
    flowsheet,
    flowsheet_run,
    opened,
)
from registered import IDAS, events_of  # type: ignore[import-not-found]
from synthetic_method import (  # type: ignore[import-not-found]
    COMPONENTS,
    FLUID,
    MASS,
    METHOD_ID,
    RIGID_ID,
    STIFF,
    Parameters,
    SyntheticDrumFluid,
    registered,
)
from test_dynamic_units import _as_enthalpy, _Frozen  # type: ignore[import-not-found]

from openflowsheet.application import v2_controllers
from openflowsheet.dynamic.opening import OpeningFailedError, OpeningRefusedError
from openflowsheet.std import flash_dynamic

C = 100.0
RTOLS = (1e-6, 1e-8)
GROSS = 1e-10  # TX-A7
NEAR_SINGULAR = 1e-7  # TX-A17


@pytest.fixture(autouse=True, scope="module")
def _registry() -> Iterator[None]:
    with registered():
        yield


# -- the method, before anything runs in time ------------------------------------------------------


@pytest.mark.parametrize("case_id", CASES)
def test_the_contents_at_the_registered_states(case_id: str) -> None:
    """The contents' point at (N, U + P V, P) of each grid time gives the registered T and psi, and
    the vessel's volume: to 1e-10, flooded and with vapour."""
    model = bound(case_id).problem.model
    sets = set()
    for values in REFERENCE["cases"][case_id]["grid"].values():
        at = {name: float(value) for name, value in values.items()}
        n = (at["N_A"], at["N_B"])
        inputs = (*n, (at["U"] + at["P"] * FLUID.V) / float(np.dot(n, MASS)), at["P"])
        model.open(POINT, inputs)
        found = model.evaluate(POINT, inputs)
        amounts = dict(zip(model.signature(POINT), map(sum, found.phase_amounts), strict=True))
        sets.add(tuple(sorted(amounts)))
        volume = sum(amounts[p] * v for p, v in zip(amounts, found.phase_volumes, strict=True))
        assert found.temperature == pytest.approx(at["T"], rel=1e-10, abs=0.0)
        assert amounts.get("VAPOR", 0.0) / sum(n) == pytest.approx(at["psi"], rel=1e-10, abs=0.0)
        assert volume == pytest.approx(FLUID.V, rel=1e-10, abs=0.0)
    assert sets == {("LIQUID",), ("LIQUID", "VAPOR")}


@pytest.mark.parametrize("phase", ["VAPOR", "LIQUID"])
def test_the_derivatives_of_the_method(phase: str) -> None:
    """Against central differences of the values, whose error at these steps is below 1e-7 of a
    derivative's size."""
    face = SyntheticDrumFluid(Parameters(FLUID.kappa, MASS))
    state, steps = np.array([345.0, 1.4e5, 3.0, 7.0]), np.array([0.01, 20.0, 1e-3, 1e-3])
    sizes = {"ln_phi": 1.0, "h": 3e4, "s": 1e2, "v": 2e-2, "rho": 1e3}

    def values(x: Any) -> Any:
        return face.evaluate(phase, x[:1], x[1:2], x[None, 2:])

    at = values(state)
    for name, size in sizes.items():
        field = getattr(at, name)
        for k, step in enumerate(steps):
            move = step * np.eye(4)[k]
            up, down = (getattr(values(state + s * move), name).value for s in (1.0, -1.0))
            own = (field.d_t, field.d_p, field.d_n[..., 0], field.d_n[..., 1])[k]
            scale = size / state[k]
            assert np.abs((up - down) / (2.0 * step) - own).max() <= 1e-7 * scale, (name, k)


def test_the_method_keeps_the_potentials_apart_by_its_k() -> None:
    """h - T s of the phases, each at its composition, differ by R T ln(y P/(x P phi)): the h, s and
    ln phi of the two phases belong to one Gibbs energy."""
    face = SyntheticDrumFluid(Parameters(FLUID.kappa, MASS))
    t, p, x = np.array([345.0]), np.array([1.4e5]), np.array([[0.3, 0.7]])

    def partial(phase: str) -> Any:
        found = face.evaluate(phase, t, p, x)
        h, s = (f.value[0, 0] + f.d_n[0, 0] for f in (found.h, found.s))
        return h - t * s - FLUID.R * t * found.ln_phi.value[0, 0]

    assert len(COMPONENTS) == 2
    assert partial("VAPOR") == pytest.approx(partial("LIQUID"), rel=1e-11)


# -- the runs --------------------------------------------------------------------------------------


@pytest.mark.parametrize("rtol", RTOLS)
@pytest.mark.parametrize("case_id", CASES)
def test_the_flowsheet_on_the_registered_grid(case_id: str, rtol: float) -> None:
    """TX-A1 and A6. The bound of the steps is the registration's: five times IDAS's."""
    made = flowsheet_run(case_id, rtol)
    assert made.result.end is None
    assert made.error <= C * rtol, made.errors
    assert made.result.steps <= 5 * IDAS["cases"][case_id][f"{rtol:g}"]["steps"]


@pytest.mark.parametrize("rtol", RTOLS)
@pytest.mark.parametrize("case_id", CASES)
def test_the_events_of_the_flowsheet(case_id: str, rtol: float) -> None:
    """TX-A2; so the controller is never at its lower limit, which the registration has not."""
    found, expected = flowsheet_run(case_id, rtol).events, events_of(case_id)
    assert [name for name, _, _ in found] == [event["id"] for event in expected]
    for (_, t, states), event in zip(found, expected, strict=True):
        assert abs(t - float(event["t"])) <= C * rtol * float(event["tau_e"])
        assert states == {name: float(v) for name, v in event["discrete_after"].items()}


@pytest.mark.parametrize("rtol", RTOLS)
@pytest.mark.parametrize("case_id", CASES)
def test_the_ledger_of_the_flowsheet(case_id: str, rtol: float) -> None:
    """TX-A7 at every accepted step, over the product's gross and over the registration's."""
    made = flowsheet_run(case_id, rtol)
    assert made.closure.shape == (3,) and made.closure.max() <= GROSS
    assert made.closures().max() <= GROSS


@pytest.mark.parametrize("rtol", RTOLS)
@pytest.mark.parametrize("case_id", CASES)
def test_the_algebraic_block_of_the_flowsheet(case_id: str, rtol: float) -> None:
    """TX-A17."""
    made = flowsheet_run(case_id, rtol)
    assert len(made.conditions) == 1 + len(made.result.groups)
    assert min(rcond for _, rcond in made.conditions) > NEAR_SINGULAR
    assert made.result.limitations == []


def test_a_second_run_on_one_binding_is_the_first_again() -> None:
    """A run ends with the duty of its last segment, and with what its events wrote, in the problem
    of the binding: its start solved with those ended the run `step_too_short` at 0 s."""
    found = bound("TX-9B")
    at_first = dict(found.problem.values)
    first = flowsheet(found, "TX-9B", 1e-6).result
    assert found.problem.values != at_first
    second = flowsheet(found, "TX-9B", 1e-6).result
    assert second.end is None
    assert [(row.t, row.x.tobytes()) for row in second.rows] == [
        (row.t, row.x.tobytes()) for row in first.rows
    ]
    assert [(g.t, g.changes) for g in second.groups] == [(g.t, g.changes) for g in first.groups]


# -- faults that must fail -------------------------------------------------------------------------


def _mutated(case_id: str) -> Flowsheet:
    return flowsheet(bound(case_id), case_id, 1e-6)


def _registered_error(case_id: str, words: str) -> float:
    """E of the registration's own mutation whose name has `words`."""
    (found,) = [m for m in REFERENCE["cases"][case_id]["mutations"] if words in m["mutation"]]
    return float(found["E"])


def test_an_energy_closed_as_an_enthalpy_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(flash_dynamic, "_closures", _as_enthalpy)
    assert _mutated("TX-4").error == pytest.approx(_registered_error("TX-4", "enthalpy"), rel=0.02)


def test_a_frozen_integral_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(v2_controllers._Law, "saturated", lambda self, limit: _Frozen(self.rate))
    assert _mutated("TX-9B").error == pytest.approx(_registered_error("TX-9B", "frozen"), rel=0.02)


def test_a_liquid_without_compressibility_is_refused_at_the_start() -> None:
    """A full rigid vessel of it determines no pressure: the derivative of its volume by P is the
    rounding of the phase split, about 1e-23, and counts for nothing (F7 rulings R4, 1.4; R-1406).
    The start of TX-9B fails in its own solve, on the same singular matrix."""
    with pytest.raises(OpeningRefusedError) as refused:
        opened(bound("TX-4", RIGID_ID))
    assert refused.value.coded.code == "dae_index_unsupported"
    assert dict(refused.value.coded.params) == {"rows": "drum.volume_state"}
    with pytest.raises((OpeningRefusedError, OpeningFailedError)) as failed:
        opened(bound("TX-9B", RIGID_ID))
    assert failed.value.record.outcome == "LINEAR_SOLVE_FAILED"


@pytest.mark.parametrize("kappa", [FLUID.kappa, *STIFF])
def test_a_liquid_that_is_hardly_compressible_opens(kappa: float) -> None:
    """rcond_1 is 498 Pa times kappa, so the notice begins at 2e-11 /Pa."""
    _, opening = opened(bound("TX-4", STIFF.get(kappa, METHOD_ID)))
    found = opening.record.algebraic
    assert found.rcond_1 == pytest.approx(498.0 * kappa, rel=0.01)
    assert found.own_rcond_1 > 1e-3 and (found.notice is None) == (kappa > 2e-11)
