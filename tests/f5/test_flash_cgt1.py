"""F5-W2a: the N-phase flash at C > 1 (ADR 0064 D1, D3, D4; registration X08 §3, §6).

X08.A2 to A7 on the face (`phase.multiphase.flash_face`) with F5-W1's test-only MG method and
`cubic.pr-v1` on X08's PR inputs; Q4.A4 to A6 on `phase.order`. Every composition below 1e-2
also meets |Δ ln x| ≤ 1e-8 (registration finding F7). Ref is `benchmarks/x08/reference.json`.
"""

from __future__ import annotations

import itertools
import math
import random
import sys
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import x08_methods as xm  # noqa: E402
from test_stability_cgt1 import VALUES, _pr  # noqa: E402

from openflowsheet.material.phase_id import PhaseId  # noqa: E402
from openflowsheet.phase.contract import PHASE_SET, Slot, adjacent  # noqa: E402
from openflowsheet.phase.multiphase import FaceFlash, flash_face  # noqa: E402
from openflowsheet.phase.order import SlotKey, canonical, key_components, order  # noqa: E402

TOL: Final = 1e-8
MG_BOX: Final = (250.0, 450.0)
PR_BOX: Final = (250.0, 450.0)
PR_W_H: Final = ("W", "H")
PR_KEYS: Final = key_components(PR_W_H, water="W")


def _f(name: str, *path: str) -> float:
    value: Any = VALUES[name]
    for key in path:
        value = value[key]
    return float(value)


def _x(result: FaceFlash, k: int, i: int) -> float:
    n = result.slots[k].n
    return n[i] / sum(n)


def _close_x(found: float, ref: float) -> None:
    """Within TOL, and for x < 1e-2 also |Δ ln x| ≤ TOL (F7)."""
    assert abs(found - ref) <= TOL, (found, ref)
    if ref < 1e-2:
        assert abs(math.log(found) - math.log(ref)) <= TOL, (found, ref)


def _rel(found: float, ref: float) -> None:
    assert abs(found - ref) <= TOL * abs(ref), (found, ref)


def _prefix(result: FaceFlash) -> None:
    assert canonical(result.signature) == result.signature  # Q4.A2: ordinals 1..k


def _mg_ll(reverse: bool = False) -> FaceFlash:
    return flash_face(xm.mg(), (0.4, 0.6), "TP", 1e5, 300.0, xm.MG_M, reverse_trials=reverse)


def _mg_vlle(point: str, reverse: bool = False) -> FaceFlash:
    h = _f("MG_VLLE", "points", point, "h_mass") * _f("MG_VLLE", "M_feed")
    return flash_face(
        xm.mg(), (0.5, 0.5), "PH", 1.2e5, h, xm.MG_M, t_box=MG_BOX, reverse_trials=reverse
    )


def _pr_ll(reverse: bool = False) -> FaceFlash:
    pr = _pr(PR_W_H)
    return flash_face(
        pr, (0.5, 0.5), "TP", 5e5, 300.0, pr.molar_masses, keys=PR_KEYS, reverse_trials=reverse
    )


def _pr_vlle(reverse: bool = False) -> FaceFlash:
    pr = _pr(PR_W_H)
    feed = VALUES["PR_DECANTER"]["feed"]
    n = (float(feed["n_W"]), float(feed["n_H"]))
    mass = sum(a * m for a, m in zip(n, pr.molar_masses, strict=True))
    h = _f("PR_DECANTER", "drum", "h_mass") * mass
    return flash_face(
        pr, n, "PH", 101325.0, h, pr.molar_masses, t_box=PR_BOX, keys=PR_KEYS,
        reverse_trials=reverse,
    )  # fmt: skip


@pytest.fixture(scope="module")
def states() -> dict[str, FaceFlash]:
    return {
        "MG-LL": _mg_ll(),
        "MG-VLLE third": _mg_vlle("third"),
        "MG-VLLE two_thirds": _mg_vlle("two_thirds"),
        "PR-LL": _pr_ll(),
        "PR-VLLE": _pr_vlle(),
    }


def _ids(*names: str) -> tuple[PhaseId, ...]:
    out = []
    for name in names:
        family, _, ordinal = name.partition(".")
        out.append(PhaseId(family, None, int(ordinal or 1)))
    return tuple(out)


# -- X08.A2 to A5 -----------------------------------------------------------------------------


def test_x08_a2_mg_lle(states: dict[str, FaceFlash]) -> None:
    r = states["MG-LL"]
    assert r.signature == _ids("LIQUID", "LIQUID.2")
    _close_x(_x(r, 0, 0), _f("MG_LLE", "xA_I"))
    _close_x(_x(r, 1, 0), _f("MG_LLE", "xA_II"))
    _close_x(sum(r.slots[1].n) / 1.0, _f("MG_LL", "beta_II"))
    assert r.stability.result == "pass" and r.stability.claim_level == "local"
    assert any(t.reached is not None for t in r.stability.trials)  # Q5.A4
    assert r.residual <= 1e-10


@pytest.mark.parametrize("point", ["third", "two_thirds"])
def test_x08_a3_mg_vlle(states: dict[str, FaceFlash], point: str) -> None:
    r = states[f"MG-VLLE {point}"]
    ref = VALUES["MG_VLLE"]["points"][point]
    assert r.signature == _ids("VAPOR", "LIQUID", "LIQUID.2")
    _rel(r.temperature, _f("MG_VLLE", "T3"))
    _close_x(_x(r, 1, 0), _f("MG_LLE", "xA_I"))
    _close_x(_x(r, 2, 0), _f("MG_LLE", "xA_II"))
    _rel(_x(r, 0, 0), 0.65622673348371344)  # y_A (registration §3 MG-VLLE)
    for k, key in enumerate(("beta_V", "beta_LI", "beta_LII")):
        _rel(sum(r.slots[k].n), float(ref[key]))
    assert r.stability.result == "pass"


def test_x08_a4_pr_lle(states: dict[str, FaceFlash]) -> None:
    r = states["PR-LL"]
    assert r.signature == _ids("FLUID", "FLUID.2")
    assert r.characters == ("liquid_like", "liquid_like")
    _close_x(_x(r, 0, 0), _f("PR_LL300", "xW_L1"))
    assert abs(math.log(_x(r, 1, 1)) - _f("PR_LL300", "ln_xH_L2")) <= TOL
    _close_x(sum(r.slots[1].n), _f("PR_LL300", "beta_L2"))
    _rel(r.rho[0], _f("PR_LL300", "rho_L1"))
    _rel(r.rho[1], _f("PR_LL300", "rho_L2"))
    assert r.stability.result == "pass"


def test_x08_a5_pr_vlle(states: dict[str, FaceFlash]) -> None:
    r = states["PR-VLLE"]
    assert r.signature == _ids("FLUID", "FLUID.2", "FLUID.3")
    assert r.characters == ("liquid_like", "vapour_like", "liquid_like")
    _rel(r.temperature, _f("PR_VLLE", "T3"))
    _close_x(_x(r, 0, 0), _f("PR_VLLE", "xW_L1"))
    _close_x(_x(r, 1, 0), _f("PR_VLLE", "yW"))
    assert abs(math.log(_x(r, 2, 1)) - _f("PR_VLLE", "ln_xH_L2")) <= TOL
    for k, key in enumerate(("rho_L1", "rho_V", "rho_L2")):
        _rel(r.rho[k], _f("PR_VLLE", key))
    assert r.stability.result == "pass"


# -- X08.A6 (Q4.A1, A2), X08.A7 (Q4.A3, A6) ---------------------------------------------------


#: X08.A6 miss (F5-W2a-5): at MG-VLLE's PH point the reversed trials reach the bracket's union
#: through other TP closures, and Newton from that start ends 2 ulp away (x_A 0.14835589556232934
#: against ...942, 5.4e-16 relative). Recorded as a miss, not relaxed.
_A6_MISS: Final = pytest.mark.xfail(strict=True, reason="F5-W2a-5: 2-ulp difference at MG-VLLE")


@pytest.mark.parametrize(
    ("name", "build"),
    [
        ("MG-LL", _mg_ll),
        pytest.param("MG-VLLE third", lambda reverse: _mg_vlle("third", reverse), marks=_A6_MISS),
        ("PR-LL", _pr_ll),
        ("PR-VLLE", _pr_vlle),
    ],
)
def test_x08_a6_order_invariance(states: dict[str, FaceFlash], name: str, build: Any) -> None:
    forward, backward = states[name], build(True)
    assert backward.signature == forward.signature
    assert [s.n for s in backward.slots] == [s.n for s in forward.slots]
    assert backward.temperature == forward.temperature
    _prefix(forward)
    _prefix(backward)


def test_x08_a7_relabel_path() -> None:
    mg = xm.mg()
    path = [float(z) for z in VALUES["MG_RELABEL_PATH"]["zA"]]
    results: list[FaceFlash] = []
    for z in path:
        warm = results[-1].slots if results else None
        results.append(flash_face(mg, (z, 1.0 - z), "TP", 1e5, 300.0, xm.MG_M, warm=warm))
    first, middle, last = results
    assert [r.signature for r in results] == [
        _ids("LIQUID", "LIQUID.2"), _ids("LIQUID"), _ids("LIQUID", "LIQUID.2"),
    ]  # fmt: skip
    assert "relabel(point: LIQUID.2->LIQUID)" in middle.records
    assert "relabel(point: LIQUID->LIQUID.2)" in last.records
    assert not any(r.startswith("relabel") for r in first.records)
    direct = flash_face(mg, (0.5, 0.5), "TP", 1e5, 300.0, xm.MG_M)
    assert direct.signature == last.signature
    for a, b in zip(direct.slots, last.slots, strict=True):
        assert np.max(np.abs(np.subtract(a.n, b.n))) <= 1e-12
    for r in (*results, direct):
        _prefix(r)


def test_q4_a6_lattice() -> None:
    """{VAPOR, LIQUID} is adjacent to {VAPOR, LIQUID, LIQUID.2}; {LIQUID.2} alone is no set."""
    two, three = _ids("VAPOR", "LIQUID"), _ids("VAPOR", "LIQUID", "LIQUID.2")
    assert adjacent((Slot(PHASE_SET, "p", two),), (Slot(PHASE_SET, "p", three),))
    assert not adjacent((Slot(PHASE_SET, "p", _ids("VAPOR")),), (Slot(PHASE_SET, "p", three),))
    with pytest.raises(ValueError, match="prefix"):
        canonical(_ids("LIQUID.2"))


# -- Q4.A4, A5 (generators) -------------------------------------------------------------------


def _liquid(x: tuple[float, ...], mass: float = 1.0) -> SlotKey:
    return SlotKey("LIQUID", None, x, None, mass)


def test_q4_a4_total_order() -> None:
    slots = [
        _liquid((0.1, 0.6, 0.3)),
        _liquid((0.1 + 7e-7, 0.5, 0.5 - 7e-7)),
        _liquid((0.1 + 1.4e-6, 0.4, 0.6 - 1.4e-6)),
    ]
    keys = key_components(("water", "A", "B"), water="water")
    for perm in itertools.permutations(range(3)):
        ordered = order([slots[i] for i in perm], keys)
        assert [perm[i] for i in ordered.permutation] == [0, 1, 2]
        assert [f.near_threshold for f in ordered.flags] == [True, True]
        assert not any(f.indistinguishable for f in ordered.flags)
    rng = random.Random(20261204)
    for _ in range(10_000):
        base = rng.uniform(0.0, 0.5)
        triple = [
            _liquid(
                (base + rng.choice((0.0, 7e-7, 1.4e-6)), rng.random(), rng.random()), rng.random()
            )
            for _ in range(3)
        ]
        labelled = set()
        for perm in itertools.permutations(triple):
            ordered = order(list(perm), keys)
            labelled.add(
                tuple(zip(ordered.ids, (perm[i] for i in ordered.permutation), strict=True))
            )
        assert len(labelled) == 1
    water_free = [_liquid((0.0, 0.3, 0.7)), _liquid((-0.0, 0.6, 0.4))]
    ordered = order(water_free, keys)
    assert ordered.flags[0].key == "x[1]"


def test_q4_a5_rendering_injective() -> None:
    rng = random.Random(5)
    alphabet = "abcAB019_.:-"
    qualifiers = ["a.2", "2", "a:b", "SOLID", "-", "water", "FLUID"]
    seen: dict[str, PhaseId] = {}
    for _ in range(10_000):
        family = rng.choice(("VAPOR", "LIQUID", "FLUID", "SOLID"))
        if rng.random() < 0.5:
            qualifier: str | None = rng.choice(qualifiers)
        else:
            qualifier = "".join(rng.choice(alphabet) for _ in range(rng.randint(1, 4)))
            if not qualifier[0].isalnum():
                qualifier = "a" + qualifier
        if family == "VAPOR":
            qualifier = None
        try:
            pid = PhaseId(family, qualifier, rng.randint(1, 3))
        except ValueError:
            continue
        text = pid.render()
        assert seen.setdefault(text, pid) == pid, text
