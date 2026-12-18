"""Measurement probe for the ruling X09-FL1-1 (LINE07-X09-FL1, 2026-12-17): FL1's pure-W states on
X09 §4's saturation route and on the core's bracket (FL1's early union, and the bisection alone).

It changes no production file. On `cubic.pr-v1` with X08's PR record for W (FL1's E-F5-11 setup:
P = 101 325 Pa, n = 100 mol, the box (200, 1000) K, FL1's target rule at `pure_W.T_sat`), for PH at
θ = 1/4, 1/2, 3/4 and PS at θ = 1/2 it runs three paths:

- `route`: the defaults (`multiphase._PURE_SATURATION` True, `_EARLY_UNION` True);
- `union`: the route off, the early union on (FL1.A9 (a), A10 (a), A13 (a));
- `bisection`: the route off and EU off (today's `_bracketed` before FL1).

Per path it counts face `evaluate` calls (every call reaching the face handed to `flash_face`,
as X09-WO2-5 counts), `_tp`, `solve_set` (with `_union_solve`) and `tangent_plane` calls, and
prints |ΔT|/T against `pure_W.T_sat`, |Δβ_V| against θ and the route's or the union's record.
It then asserts the ruling's claims and exits non-zero if one fails: the union is accepted at
[200, 400] K with N_TP = 4 (FL1 §2.7); the route records `pure_saturation(`, no `early union` or
`set change at` record, at most 20 face evaluations (X09 §4); all three paths meet FL1's value
tolerances (T 1e-10 relative, β 1e-8); and the route is within (γ) of both core paths with every
discrete field equal (`test_fl1_early_union._gamma`).

`route-off digest` is the sha256 of the route-off results (both EU settings, the full repr). On a
tree without the seam (00ee594c, before X09-WO2) only that digest is printed: equal digests show
that the switch restores the core's path bit for bit.

    cd <worktree> && OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \\
      PYTHONPATH=src:.:scripts:tests <main>/.venv/bin/python \\
      docs/derivations/scripts/x09_fl1_probe.py
"""

from __future__ import annotations

import hashlib
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT / "tests" / "f5"))

import test_fl1_early_union as fl1  # noqa: E402

import openflowsheet.phase.multiphase as mp  # noqa: E402

STATES = (("PH", 0.25), ("PH", 0.5), ("PH", 0.75), ("PS", 0.5))
SEAM = hasattr(mp, "_PURE_SATURATION")
BUDGET = 20  # X09 §4, X09.A10


class _Counting:
    def __init__(self, face: Any, tally: dict[str, int]) -> None:
        self.face, self.tally = face, tally

    def __getattr__(self, name: str) -> Any:
        return getattr(self.face, name)

    def evaluate(self, *args: Any) -> Any:
        self.tally["evaluations"] += 1
        return self.face.evaluate(*args)


def _wrap(name: str, real: Callable[..., Any], tally: dict[str, int]) -> Callable[..., Any]:
    def counted(*args: Any, **kwargs: Any) -> Any:
        tally[name] += 1
        return real(*args, **kwargs)

    return counted


def _run(form: str, target: float, route: bool, eu: bool, count: bool) -> tuple[Any, dict]:
    tally = {"evaluations": 0, "tp": 0, "solve_set": 0, "tangent_plane": 0}
    names = ("_EARLY_UNION", "_tp", "solve_set", "_union_solve", "tangent_plane")
    saved = {a: getattr(mp, a) for a in names}
    saved_route = getattr(mp, "_PURE_SATURATION", None)
    try:
        mp._EARLY_UNION = eu
        if SEAM:
            mp._PURE_SATURATION = route
        face: Any = fl1.W1
        if count:
            mp._tp = _wrap("tp", saved["_tp"], tally)
            mp.solve_set = _wrap("solve_set", saved["solve_set"], tally)
            mp._union_solve = _wrap("solve_set", saved["_union_solve"], tally)
            mp.tangent_plane = _wrap("tangent_plane", saved["tangent_plane"], tally)
            face = _Counting(fl1.W1, tally)
        found = mp.flash_face(
            face, (100.0,), form, fl1.P, target, fl1.W1.molar_masses, t_box=fl1.BOX
        )
    finally:
        for a, v in saved.items():
            setattr(mp, a, v)
        if SEAM:
            mp._PURE_SATURATION = saved_route
    return found, tally


def _vapour(found: Any) -> float:
    (v,) = [s for s, c in zip(found.slots, found.characters, strict=True) if c == "vapour_like"]
    return sum(v.n) / 100.0


def _identity(found: Any) -> str:
    return repr(
        (
            found.temperature,
            [(s.phase, s.model, s.root, tuple(s.n)) for s in found.slots],
            found.records,
            found.residual,
            found.iterations,
            found.signature,
            found.characters,
            found.stability.result,
            found.stability.claim_level,
            found.stability.tm_min,
        )
    )


def main() -> int:
    digest = hashlib.sha256()
    failures: list[str] = []
    for form, theta in STATES:
        target = fl1._pure_target(theta, "h" if form == "PH" else "s")
        for eu in (True, False):  # uncounted runs: the digest is of the plain flash
            digest.update(_identity(_run(form, target, False, eu, False)[0]).encode())
        if not SEAM:
            continue
        paths = {
            "route": _run(form, target, True, True, True),
            "union": _run(form, target, False, True, True),
            "bisection": _run(form, target, False, False, True),
        }
        for name, (found, tally) in paths.items():
            d_t = abs(found.temperature - fl1.T_SAT) / fl1.T_SAT
            d_b = abs(_vapour(found) - theta)
            marks = [r for r in found.records if r.startswith(("pure_saturation", "early", "set"))]
            print(f"{form} θ={theta} {name}: |ΔT|/T {d_t:.2e}, |Δβ_V| {d_b:.2e}, {tally}, {marks}")
            if len(found.slots) != 2 or d_t > fl1.TAU_T or d_b > fl1.TAU_B:
                failures.append(f"{form} {theta} {name}: values")
        route, union = paths["route"][0], paths["union"][0]
        early = [r for r in union.records if r.startswith("early union at [200.0, 400.0] K")]
        if len(early) != 1 or paths["union"][1]["tp"] != 4:
            failures.append(f"{form} {theta}: union not accepted at k = 2 with N_TP 4")
        if not any(r.startswith("pure_saturation(") for r in route.records):
            failures.append(f"{form} {theta}: no route record")
        if any(r.startswith("early union") or "set change at" in r for r in route.records):
            failures.append(f"{form} {theta}: a bracket record on the route")
        if paths["route"][1]["evaluations"] > BUDGET:
            failures.append(f"{form} {theta}: route over {BUDGET} evaluations")
        for name in ("union", "bisection"):
            try:
                fl1._gamma(route, paths[name][0])
            except AssertionError as error:
                failures.append(f"{form} {theta}: (γ) route against {name}: {error!r}")
    print(f"route-off digest {digest.hexdigest()} (seam present: {SEAM})")
    if failures:
        print("CLAIMS FAILED:", *failures, sep="\n  ")
        return 1
    print("claims OK" if SEAM else "no seam: digest only")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
