"""X09 review M1 and S1 (`docs/reviews/X09-review.md`): the saturation route when T_sat(P) or
P_sat(T) lies outside the box, on `cubic.pr-v1` with the M01 records (one component fed on the
five-component face; the box is `flash_face`'s default, T in (150, 1500) K, P in (1e3, 1e8) Pa).

- PH and PS whose saturation lies below the T box answer as the core does (the route switched off):
  within (γ) with every discrete field equal (`test_fl1_early_union._gamma`), on the route.
- PBETA and TBETA whose saturation lies outside the box end in the core's out-of-box `FlashError`
  ("the spec is outside the box"), never `saturation_absent` (the saturation exists) and never an
  untyped "no convergence".
- S1: a no-saturation case exits once a box end is classified; the answer is the core's.
- W3 rulings §16 (HR1.A2, A3): (γ) compares the branch each answer's slot reads at its own state;
  the stored integers of route and core are registered per state (`HELD`), and they differ at the
  four CH4 states (route 0 by §12 rule 5, core 2 carried from the 150 K box end by rule 3).
"""

from __future__ import annotations

import dataclasses
import sys
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest

from openflowsheet.methods.cubic_pr import CubicPR, parameters_from_records
from openflowsheet.phase import multiphase
from openflowsheet.phase.multiphase import FaceFlash, flash_face
from openflowsheet.phase.types import FlashError, FlashRefusedError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "f5"))

from test_fl1_early_union import _branches, _gamma  # noqa: E402

INLET_T: Final = 300.0  # K, the inlet vapour of every PH/PS case
OUT_OF_BOX: Final = "the spec is outside the box"

# W3 rulings §16.1 (HR1.A2), per (component, form, outlet P): the route's stored root, the core's,
# the root count at the answer and the branch both slots read there
HELD: Final = {
    ("CH4", "PH", 1e5): (0, 2, 1, 2),
    ("CH4", "PH", 5e5): (0, 2, 1, 2),
    ("CH4", "PH", 1e6): (0, 2, 1, 2),
    ("CH4", "PS", 5e5): (0, 2, 1, 2),
    ("NH3", "PH", 10.0): (2, 2, 3, 2),
    ("N2", "PH", 1e6): (0, 0, 1, 2),
    ("Ar", "PH", 4e6): (0, 0, 1, 2),
    ("NH3", "PH", 1.5e7): (0, 0, 1, 0),
}


class Counting:
    """The face, counting the `evaluate` calls that reach it."""

    def __init__(self, face: CubicPR) -> None:
        self.face = face
        self.calls = 0

    def __getattr__(self, name: str) -> Any:
        return getattr(self.face, name)

    def evaluate(self, *args: Any) -> Any:
        self.calls += 1
        return self.face.evaluate(*args)


@pytest.fixture(scope="module")
def face(m01_records) -> CubicPR:
    return CubicPR(parameters_from_records(m01_records))


def _feed(face: CubicPR, component: str) -> list[float]:
    return [1.0 if c == component else 0.0 for c in face.components]


def _vapour_inlet(face: CubicPR, component: str, p_in: float, name: str) -> float:
    """h or s of 1 mol of `component` on the largest root at INLET_T and `p_in`."""
    n = np.array([_feed(face, component)])
    values = face.evaluate("FLUID", np.array([INLET_T]), np.array([p_in]), n)
    root = int(np.count_nonzero(values.present[:, 0])) - 1
    return float(getattr(values, name).value[root, 0])


def _spec(face: CubicPR, component: str, form: str, p_in: float, p: float) -> tuple[FaceFlash, int]:
    counting = Counting(face)
    target = _vapour_inlet(face, component, p_in, "h" if form == "PH" else "s")
    found = flash_face(
        counting,  # type: ignore[arg-type]
        _feed(face, component),
        form,
        p,
        target,
        face.molar_masses,
    )
    return found, counting.calls


def _on_route(found: FaceFlash) -> None:
    assert any(r.startswith("pure_saturation(") for r in found.records), found.records


def _held(face: CubicPR, key: tuple[str, str, float], route: FaceFlash, core: FaceFlash) -> None:
    """HR1.A2: the stored and read labels of `HELD[key]`. A failure here is a registered move
    of a path's label, for the design lane (W3 rulings §16), never an edit of `HELD`."""
    held = []
    for found in (route, core):
        (slot,) = found.slots
        n = np.array([slot.n], dtype=float)
        values = face.evaluate(
            slot.model, np.array([found.temperature]), np.array([found.pressure]), n / n.sum()
        )
        held.append((slot.root, int(np.count_nonzero(values.present[:, 0]))))
    (route_root, count), (core_root, core_count) = held
    (branch,) = _branches(face, core)
    measured = (route_root, core_root, count, branch)
    assert count == core_count and _branches(face, route) == [branch], (held, branch)
    assert measured == HELD[key], (
        f"{key}: (route held, core held, roots, read branch) {measured} against W3 rulings "
        f"§16.1's {HELD[key]}: a registered move for the design lane, not an edit of HELD"
    )


# (component, form, inlet P, outlet P, the core's T measured by the reviewer)
BELOW_THE_BOX: Final = [
    ("CH4", "PH", 1e5, 1e5, 300.0),
    ("CH4", "PH", 5e5, 5e5, 300.0),
    ("CH4", "PH", 1e6, 1e6, 300.0),
    ("CH4", "PS", 2e6, 5e5, 212.19966933),
    ("NH3", "PH", 10.0, 10.0, 300.0),
]


@pytest.mark.parametrize(("component", "form", "p_in", "p", "t_core"), BELOW_THE_BOX)
def test_x09_m1_saturation_below_the_box_answers_as_the_core(
    face, component, form, p_in, p, t_core, monkeypatch: pytest.MonkeyPatch
) -> None:
    route, by_route = _spec(face, component, form, p_in, p)
    monkeypatch.setattr(multiphase, "_PURE_SATURATION", False)
    core, by_core = _spec(face, component, form, p_in, p)
    print(f"\n{component} {form} {p!r} Pa: route {by_route} evaluations, core {by_core}")
    _on_route(route)
    assert route.characters == ("vapour_like",)
    _gamma(route, core, face)
    _held(face, (component, form, p), route, core)
    assert abs(core.temperature - t_core) <= 1e-8 * t_core


@pytest.mark.parametrize(
    ("component", "form", "fixed"),
    [("N2", "PBETA", 1e6), ("CH4", "PBETA", 5e5), ("NH3", "TBETA", 170.0)],
)
@pytest.mark.parametrize("beta", [0.0, 0.5, 1.0])
def test_x09_m1_beta_saturation_outside_the_box_is_the_core_out_of_box_error(
    face, component, form, fixed, beta
) -> None:
    args: tuple[Any, ...] = (fixed, beta) if form == "PBETA" else (None, beta)
    kwargs: dict[str, Any] = {"phase": "vapour_like"}
    if form == "TBETA":
        kwargs["temperature"] = fixed
    with pytest.raises(FlashError, match=OUT_OF_BOX):
        flash_face(face, _feed(face, component), form, *args, face.molar_masses, **kwargs)


def test_x09_m1_supercritical_beta_stays_saturation_absent(face) -> None:
    """Above the record's P_c (CH4: 4.599e6 Pa) no saturation exists: the refusal is unchanged."""
    with pytest.raises(FlashRefusedError) as absent:
        flash_face(face, _feed(face, "CH4"), "PBETA", 6e6, 0.0, face.molar_masses,
                   phase="vapour_like")  # fmt: skip
    assert absent.value.coded.code == "saturation_absent"


@pytest.mark.parametrize(("component", "t_in", "root"), [("NH3", 140.0, 0), ("NH3", 1600.0, -1)])
def test_x09_n1_one_phase_target_outside_the_box_is_an_error(
    face, component, t_in, root, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Review N1: a one-phase target whose T lies outside the T box (a liquid at 140 K, a vapour
    at 1600 K, both at 1e5 Pa) is a `FlashError` on the route as on the core, never a T outside
    the box (the leg's start is clamped into its bracket)."""
    n = np.array([_feed(face, component)])
    values = face.evaluate("FLUID", np.array([t_in]), np.array([1e5]), n)
    target = float(values.h.value[root % int(np.count_nonzero(values.present[:, 0])), 0])
    for route in (True, False):
        monkeypatch.setattr(multiphase, "_PURE_SATURATION", route)
        with pytest.raises(FlashError):
            flash_face(face, _feed(face, component), "PH", 1e5, target, face.molar_masses)


@pytest.mark.parametrize(("component", "p"), [("N2", 1e6), ("Ar", 4e6), ("NH3", 1.5e7)])
def test_x09_s1_no_saturation_exits_early(
    face, component, p, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Review S1: T_sat below the box (N2, Ar) or P above 1.01 P_c (NH3): the route's answer is
    the core's within (γ), at most 20 face evaluations (§4's budget; 53, 54, 57 before S1)."""
    route, by_route = _spec(face, component, "PH", p, p)
    monkeypatch.setattr(multiphase, "_PURE_SATURATION", False)
    core, by_core = _spec(face, component, "PH", p, p)
    print(f"\n{component} PH {p!r} Pa: route {by_route} evaluations, core {by_core}")
    _on_route(route)
    _gamma(route, core, face)
    _held(face, (component, "PH", p), route, core)
    assert by_route <= 20


@pytest.mark.parametrize(
    ("component", "p", "root", "read"), [("NH3", 10.0, 0, "[0]"), ("CH4", 1e5, 1, "[None]")]
)
def test_x09_hr1_gamma_fails_on_another_branch(
    face, component, p, root, read, monkeypatch: pytest.MonkeyPatch
) -> None:
    """HR1.A3 (W3 rulings §16.6): the core's slot replaced by `root`: at three roots (NH3 10 Pa)
    it reads branch 0 against the route's 2, at one root (CH4 1e5 Pa) root 1 reads nothing; (γ)
    fails on the read-branch clause in both, so the clause is not vacuous."""
    route, _ = _spec(face, component, "PH", p, p)
    monkeypatch.setattr(multiphase, "_PURE_SATURATION", False)
    core, _ = _spec(face, component, "PH", p, p)
    _gamma(route, core, face)
    (slot,) = core.slots
    moved = dataclasses.replace(core, slots=(dataclasses.replace(slot, root=root),))
    with pytest.raises(AssertionError) as failed:
        _gamma(route, moved, face)
    assert str(failed.value).startswith(f"([2], {read})"), str(failed.value)
