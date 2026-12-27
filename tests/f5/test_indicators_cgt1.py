"""F5-W4b: ADR 0064 D5's tracked indicators at C > 1 (Q5.R8; `phase/indicators.py`).

Assertions (`docs/roadmap/foundation-rulings.md` Q5.A9; registration X08 §5, X08.A9; reference
values `benchmarks/x08/reference.json`): Q5.A9 (a) SYN-001's closed form across its bubble point,
(b) the pure solid's ι = tm_S, (d) Q5.A6's NC `indicator_untracked`, MG's feed F1 at the opening;
(c) = E-F5-7 = X08.A9 on MG-VB and PR-LB (DECISION F5-W4b-6: the bracket is bisected on ι's
tracked continuation, no refining controller exists); C3's screen at a native point (an untracked
slot falls to the closure). Numbers are logged in `docs/F5_DECISIONS.md` (F5-W4b).
"""

from __future__ import annotations

import sys
from collections.abc import Sequence
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Final

import mpmath
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "f4"))
import x08_methods as xm  # noqa: E402
from compose_support import SUBSTREAM, method  # noqa: E402
from material_support import ELEMENTAL, POLICY, TP  # noqa: E402
from test_stability_cgt1 import VALUES, _pr  # noqa: E402
from test_x08_lock import x08_lock  # noqa: E402

from openflowsheet.material import model as material_model  # noqa: E402
from openflowsheet.material.model import (  # noqa: E402
    Composition,
    MaterialModel,
    OutputRequest,
    PhasePolicy,
    StateInputs,
)
from openflowsheet.material.phase_id import PhaseId  # noqa: E402
from openflowsheet.material.scales import energy_scales  # noqa: E402
from openflowsheet.methods.native import NativeProvider, compose_method  # noqa: E402
from openflowsheet.methods.phase_model import PhaseModelEvaluator  # noqa: E402
from openflowsheet.phase import (
    contract,  # noqa: E402
    multiphase,  # noqa: E402
)
from openflowsheet.phase.indicators import (  # noqa: E402
    UNTRACKED,
    Indicators,
    Untracked,
    open_tracking,
    track,
    tracked_indicators,
)
from openflowsheet.phase.labels import label  # noqa: E402
from openflowsheet.phase.multiphase import Slot  # noqa: E402
from openflowsheet.phase.stability import stability_matrix  # noqa: E402
from openflowsheet.phase.trials import evaluate_point  # noqa: E402
from openflowsheet.phase.types import Incipient, StabilityReport  # noqa: E402

SYN_Z: Final = (1.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0)
R_GAS: Final = 8.314462618


def _slots(
    face: PhaseModelEvaluator, model: str, x: Sequence[float], t: float, p: float
) -> list[Slot]:
    root = evaluate_point(face, model, t, p, np.array(x, dtype=float)).root
    return [Slot(label(model), model, root, tuple(float(v) for v in x))]


def _open(
    face: PhaseModelEvaluator, model: str, x: Sequence[float], t: float, p: float
) -> tuple[Incipient, ...]:
    slots = _slots(face, model, x, t, p)
    return open_tracking(face, slots, t, p, multiphase.test_set(face, slots, t, p))


def _iota(tracked: Sequence[Incipient], phase: str) -> float | None:
    found = tracked_indicators("p", 0.0, 0.0, tracked)
    values = [v for pid, v in found.iota if pid.render() == phase]
    return values[0] if values else None


# -- Q5.A9 (a): SYN-001's composition-free K ---------------------------------------------------


def _syn_bubble() -> float:
    """Σ z_i K_i(T) = 1 at P = P_r = 1e5 Pa, K_i = exp((L_i/R)(1/T_b,i − 1/T)) (`x08_methods`'
    SYN-001: no Poynting term at P_r), solved in 50 digits independently of the face."""
    mpmath.mp.dps = 50
    tb = [mpmath.mpf(v) for v in xm.SYN_TB]
    heat = [mpmath.mpf(v) for v in xm.SYN_L]
    r = mpmath.mpf(xm.R)
    z = mpmath.mpf(1) / 3

    def f(t: Any) -> Any:
        return (
            sum(z * mpmath.exp(h / r * (1 / b - 1 / t)) for h, b in zip(heat, tb, strict=True)) - 1
        )

    return float(mpmath.findroot(f, (mpmath.mpf(330), mpmath.mpf(370)), solver="bisect"))


def test_q5_a9_a_syn001_sweep_across_the_bubble_point() -> None:
    face = xm.syn001()
    p = 1e5
    t_bub = _syn_bubble()
    worst = 0.0
    tracked = _open(face, "LIQUID", SYN_Z, t_bub - 5.0, p)
    assert [(e.phase.render(), e.kind) for e in tracked] == [("VAPOR", "composition_free_k")]
    signs = []
    for t in np.linspace(t_bub - 5.0, t_bub + 5.0, 41):
        tracked = track(face, _slots(face, "LIQUID", SYN_Z, float(t), p), float(t), p, tracked)
        k = np.exp((np.array(xm.SYN_L) / xm.R) * (1.0 / np.array(xm.SYN_TB) - 1.0 / float(t)))
        iota = _iota(tracked, "VAPOR")
        assert iota is not None
        worst = max(worst, abs(iota - (1.0 - float(np.dot(SYN_Z, k)))))
        signs.append(iota > 0.0)
    assert worst <= 1e-13
    assert signs[0] and not signs[-1]

    def iota_at(t: float) -> float:
        found = track(face, _slots(face, "LIQUID", SYN_Z, t, p), t, p, tracked)
        value = _iota(found, "VAPOR")
        assert value is not None
        return value

    a, b = t_bub - 5.0, t_bub + 5.0
    while b - a > 1e-11 * t_bub:
        mid = 0.5 * (a + b)
        a, b = (mid, b) if iota_at(mid) > 0.0 else (a, mid)
    found = 0.5 * (a + b)
    print(f"\nQ5.A9 (a): worst |ι_V − (1 − Σ zK)| {worst:.2e}; sign change {found!r} K, "
          f"bubble {t_bub!r} K, rel {(found - t_bub) / t_bub:.1e}")  # fmt: skip
    assert abs(found - t_bub) <= 1e-8 * t_bub


# -- Q5.A9 (b): the pure solid -----------------------------------------------------------------


def test_q5_a9_b_pure_solid_iota_is_tm_s() -> None:
    face = xm.sl(("W", "X"), "W", 6009.5, 273.15)
    x = (0.95, 0.05)
    expected = 267.955774920  # Q5.A2's T_f
    for t in (expected - 0.01, expected + 0.01):
        tracked = _open(face, "LIQUID", x, t, 1e5)
        ((model, tm_s),) = multiphase.test_set(
            face, _slots(face, "LIQUID", x, t, 1e5), t, 1e5
        ).solids
        (solid,) = [e for e in tracked if e.model == model]
        assert solid.kind == "pure" and solid.iota == tm_s
        print(f"Q5.A9 (b): T {t!r}: ι_S {solid.iota!r} = tm_S {tm_s!r}")
    low = _iota(_open(face, "LIQUID", x, expected - 0.01, 1e5), "SOLID(W)")
    high = _iota(_open(face, "LIQUID", x, expected + 0.01, 1e5), "SOLID(W)")
    assert low is not None and high is not None and low < 0.0 < high


# -- Q5.A9 (d) and MG's F1 ---------------------------------------------------------------------


def test_q5_a9_d_near_critical_is_untracked() -> None:
    face = xm.mg(2.0, ("LIQUID",))
    x = (0.501, 0.499)
    lam = stability_matrix(face, "LIQUID", 300.0, 1e5, np.array(x), None)[0]
    assert abs(lam - 4.0e-6) <= 5e-6 * 4.0e-6
    tracked = _open(face, "LIQUID", x, 300.0, 1e5)
    found = tracked_indicators("nc", 300.0, 1e5, tracked)
    assert found.iota == ()
    (entry,) = found.untracked
    assert entry.render() == f"{UNTRACKED}(nc, LIQUID.2)"
    assert entry.reason == "no non-trivial minimum"
    assert not found.flagged  # never read as a sign: the closure decides (C3)
    print(f"Q5.A9 (d): λ_min {lam:.6e}; {entry.render()}: {entry.reason}")


def test_mg_feed_f1_iota_at_the_opening() -> None:
    (feed,) = [f for f in VALUES["MG_FEEDS"] if f["id"] == "F1_liquid_stable"]
    z_a = float(feed["zA"])
    tracked = _open(xm.mg(), "LIQUID", (z_a, 1.0 - z_a), float(feed["T"]), float(feed["P"]))
    iota = _iota(tracked, "VAPOR")
    assert iota is not None
    assert abs(iota - float(feed["tm_min"])) <= 1e-10
    found = tracked_indicators("f1", 300.0, 1e5, tracked)
    assert [u.phase.render() for u in found.untracked] == ["LIQUID.2"]  # liquid trials trivial
    print(f"F1: ι_V {iota!r} (registered {feed['tm_min'][:20]})")


# -- Q5.A9 (c) = E-F5-7 = X08.A9: the boundary paths (DECISION F5-W4b-6) -----------------------


def _boundary(
    face: PhaseModelEvaluator, model: str, x: tuple[float, float], start: float, end: float,
    p: float, phase: str,
) -> tuple[float, float, float]:  # fmt: skip
    """ι at the path's two ends, tracked from an opening at `start` along a 0.1 K grid to `end`,
    and the bisection of its sign change on the continuation (each evaluation continues from the
    previous one). Returns (ι(start), ι(end), T at the sign change)."""
    tracked = _open(face, model, x, start, p)

    def step(t: float) -> float:
        nonlocal tracked
        tracked = track(face, _slots(face, model, x, t, p), t, p, tracked)
        value = _iota(tracked, phase)
        assert value is not None, [e.reason for e in tracked]
        return value

    grid = np.linspace(start, end, 41)
    values = [step(float(t)) for t in grid]
    assert values[0] * values[-1] < 0.0
    k = next(i for i in range(1, grid.size) if values[i] * values[0] <= 0.0)
    a, b = float(grid[k - 1]), float(grid[k])
    step(a)  # the continuation resumes from the bracket's first end
    while abs(b - a) > 1e-12 * abs(b):
        mid = 0.5 * (a + b)
        if step(mid) * values[0] > 0.0:
            a = mid
        else:
            b = mid
    return values[0], values[-1], 0.5 * (a + b)


@pytest.mark.parametrize("path", ["MG-VB", "PR-LB"])
def test_e_f5_7_boundary_paths(path: str) -> None:
    if path == "MG-VB":
        ref = VALUES["MG_VLE_BOUNDARY_PATH"]
        z = float(ref["zA"])
        face, model, x, phase = xm.mg(), "LIQUID", (z, 1.0 - z), "VAPOR"
        start, end = float(ref["T_from"]), float(ref["T_to"])
    else:
        ref = VALUES["PR_LLE_BOUNDARY_PATH"]
        z = float(ref["zW"])
        face, model, x, phase = _pr(("W", "H")), "FLUID", (z, 1.0 - z), "FLUID.2"
        start, end = float(ref["T_to"]), float(ref["T_from"])  # one phase above T_bd
    t_ref = float(ref["T_boundary"])
    first, last, found = _boundary(face, model, x, start, end, float(ref["P"]), phase)
    print(f"\nE-F5-7 {path}: ι({start!r}) {first!r}, ι({end!r}) {last!r}; sign change {found!r}"
          f" K against {t_ref!r} K, rel {(found - t_ref) / t_ref:.1e}")  # fmt: skip
    assert first > 0.0 > last
    assert abs(found - t_ref) <= 1e-8 * t_ref


# -- C3: the screen at a native point: an untracked slot falls to the closure ------------------


def _pr_point() -> tuple[MaterialModel, tuple[float, float]]:
    lock = x08_lock(("W", "H"))
    descriptor = method("cubic.pr-v1")
    provider = compose_method(descriptor, lock, SUBSTREAM, convention=ELEMENTAL)
    assert isinstance(provider, NativeProvider)
    composition = Composition(SUBSTREAM, descriptor.id, descriptor.version, provider)
    model = MaterialModel(lock, [composition], energy_scales(POLICY))
    model.state_point(
        "lb", StateInputs((("nW", "nH"),), ("T", "P")), TP, SUBSTREAM,
        PhasePolicy("method", "equilibrium"),
        OutputRequest(per_phase=("n",), mixture=("T",)),
    )  # fmt: skip
    z = float(VALUES["PR_LLE_BOUNDARY_PATH"]["zW"])
    return model, (z, 1.0 - z)


def test_c3_tracked_screen_and_the_untracked_fall_to_the_closure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    model, n = _pr_point()
    ref = VALUES["PR_LLE_BOUNDARY_PATH"]
    p, above, below = float(ref["P"]), float(ref["T_to"]), float(ref["T_from"])
    model.open("lb", (*n, above, p))
    assert model.signature("lb") == ("FLUID",)
    stable = model.indicators("lb", (*n, above - 0.5, p))
    unstable = model.indicators("lb", (*n, below, p))
    assert stable.closure is None and not stable.flagged and stable.iota[0][1] > 0.0
    assert unstable.closure is None and unstable.flagged and unstable.iota[0][1] < 0.0
    report = model.stability("lb", (*n, below, p))
    assert report.witness is not None and report.incipient[0].iota == unstable.iota[0][1]
    # every slot untracked (test double): ι is not read; the closure decides both ways
    real = material_model.track

    def untracked(*args: Any) -> tuple[Incipient, ...]:
        return tuple(
            Incipient(e.phase, e.model, e.kind, e.w, e.root, None, "test double")
            for e in real(*args)
        )

    monkeypatch.setattr(material_model, "track", untracked)
    model.open("lb", (*n, above, p))
    for t, flagged in ((above - 0.5, False), (below, True)):
        found = model.indicators("lb", (*n, t, p))
        assert found.iota == () and [u.render() for u in found.untracked] == [
            f"{UNTRACKED}(lb, FLUID.2)"
        ]
        assert found.closure is not None and found.flagged is flagged
        assert (found.closure.witness is not None) is flagged


# -- C3 in the contract: the screen reads ι at π ≥ 1 ------------------------------------------


class _ScreenModel:
    """The three `MaterialModel` calls `_Run.screen` makes, at one point with a π = 2 set."""

    def __init__(self, found: Any) -> None:
        self.found = found
        self.calls: list[str] = []

    def evaluate(self, point: str, inputs: Any) -> Any:
        self.calls.append("evaluate")
        return SimpleNamespace(amounts=(0.5, 0.5))

    def indicators(self, point: str, inputs: Any) -> Any:
        self.calls.append("indicators")
        return self.found

    def discover(self, point: str, inputs: Any) -> Any:
        self.calls.append("discover")
        return SimpleNamespace(signature=PAIR)


PAIR: Final = (PhaseId("VAPOR", None, 1), PhaseId("LIQUID", None, 1))


@pytest.mark.parametrize("witness", [False, True])
def test_c3_the_screen_reads_the_indicator_at_pi_2(witness: bool) -> None:
    closure = StabilityReport(
        -0.1 if witness else 0.2, PAIR[1] if witness else None, 0.0, "F5-trials-v1", "local",
        False, "witness" if witness else "stable",
    )  # fmt: skip
    found = Indicators(
        300.0, 1e5, (), untracked=(Untracked("pt", PhaseId("LIQUID", None, 2), "trivial"),),
        closure=closure,
    )  # fmt: skip
    model = _ScreenModel(found)
    run = contract._Run.__new__(contract._Run)
    run.model = model  # type: ignore[assignment]
    run.problem = SimpleNamespace(point_inputs=lambda point, x: tuple(x))  # type: ignore[assignment]
    run.frozen = (contract.Slot(contract.PHASE_SET, "pt", PAIR),)
    run.flags = {}
    run.begin()  # X08-WO4-C: ruling 1's per-attempt notes and observations
    reported, refused = run.screen(np.array([1.0, 1.0, 300.0, 1e5]))
    assert model.calls == ["evaluate", "indicators", *(["discover"] if witness else [])]
    assert run.flags == ({"indicator": 1} if witness else {})
    assert reported == run.frozen and refused is None
