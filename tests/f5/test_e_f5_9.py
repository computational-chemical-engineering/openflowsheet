"""F5-W5: E-F5-9 in full (ADR 0064 exit tests; foundation rulings O-2, O-8).

**O-2** (τ_tm = 1e-8 holds if F5's equilibrium noise is ≤ 1e-10): max |tm*| of the active phases
taken as trials against the reference plane (`stability.reference_plane`, the first slot that
holds every component), at the registered converged states of F5's exit tests at C > 1 and the
solid chain: E-F5-4's five (`test_flash_cgt1`'s X08.A2 to A5 states, `benchmarks/x08`), E-F5-5's
Q8.A3 ice-water at f = 0.25, 0.75 and E-F5-8's Q4.A10 two-phase state at T_d − 0.01 K. A fluid
phase takes tm*(x) = Σ x_i (ln x_i + ln φ_i(x) − d_i) on its held root; a pure solid or a
one-component confined fluid the scalar ln φ_k − d_k (Q5.R2). E-F5-6's C = 1 states keep their
own O-2 test (`test_fb04_probe.test_o2_at_the_probe_states`); Q8.A7's adsorbed slot takes no part
in a stability test (Q8.R7), so it has no tm*. DECISION F5-W5-4 records the set.

**O-8** (the cost of N near-pure trials for large N, assays): the stability test of a converged
state of a synthetic 50-pseudo-component `cubic.pr-v1` assay (T_c 190 to 700 K, P_c 4.6 to
1.5 MPa, ω 0.01 to 0.9, k_ij = 0; equimolar feed, 1e5 Pa) runs every component's
`near_pure` trial (no reduced set, so the claim stays as tested: `local`); its wall time, median
of 3, is printed with the host (`-s`) and logged in `docs/F5_DECISIONS.md` (F5-W5).
"""

from __future__ import annotations

import dataclasses
import platform
import statistics
import sys
import time
from pathlib import Path
from typing import Final

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import test_flash_cgt1 as cgt1  # noqa: E402
import x08_methods as xm  # noqa: E402
from test_confined import T_D  # noqa: E402
from test_stability_cgt1 import _pr  # noqa: E402

from openflowsheet.methods.cubic_pr import CubicParameters, CubicPR  # noqa: E402
from openflowsheet.methods.phase_model import PhaseModelEvaluator  # noqa: E402
from openflowsheet.phase.multiphase import FaceFlash, flash_face  # noqa: E402
from openflowsheet.phase.multiphase import test_set as stability_of  # noqa: E402
from openflowsheet.phase.multiphase import tested as active_phases  # noqa: E402
from openflowsheet.phase.stability import (  # noqa: E402
    pure_component,
    reference_plane,
    scalar_component,
)
from openflowsheet.phase.trials import evaluate_point, tm_star  # noqa: E402

#: O-2's bound on the equilibrium noise (foundation rulings O-2).
O2_BOUND: Final = 1e-10
#: O-8's N.
N_ASSAY: Final = 50


def _ice_water(fraction: float) -> FaceFlash:
    """Q8.A3's PH state (`test_pure_solid.test_q8_a3_ice_water`)."""
    target = xm.IW_CP * (xm.IW_TM - xm.T_STD) - fraction * xm.IW_DH_FUS
    return flash_face(xm.ice_water(), (1.0,), "PH", 1e5, target, xm.IW_M)


def _states() -> dict[str, tuple[PhaseModelEvaluator, FaceFlash]]:
    pr = _pr(cgt1.PR_W_H)
    return {
        "E-F5-4 MG-LL": (xm.mg(), cgt1._mg_ll()),
        "E-F5-4 MG-VLLE third": (xm.mg(), cgt1._mg_vlle("third")),
        "E-F5-4 MG-VLLE two_thirds": (xm.mg(), cgt1._mg_vlle("two_thirds")),
        "E-F5-4 PR-LL": (pr, cgt1._pr_ll()),
        "E-F5-4 PR-VLLE": (pr, cgt1._pr_vlle()),
        "E-F5-5 Q8.A3 f=0.25": (xm.ice_water(), _ice_water(0.25)),
        "E-F5-5 Q8.A3 f=0.75": (xm.ice_water(), _ice_water(0.75)),
        "E-F5-8 Q4.A10 T_d-0.01": (
            xm.ConfinedWaterMethod(),
            flash_face(xm.ConfinedWaterMethod(), (0.1, 0.9), "TP", 1e5, T_D - 0.01, xm.CW_M),
        ),
    }


def active_tm(face: PhaseModelEvaluator, found: FaceFlash) -> list[float]:
    """|tm*| of each active phase but the reference, taken as a trial (module docstring)."""
    t, p = found.temperature, found.pressure
    active, _ = active_phases(face, found.slots)
    plane = reference_plane(face, t, p, active)
    several = int(np.count_nonzero(plane.on)) > 1
    out = []
    for phase in active[1:]:
        k = scalar_component(face, phase.model, plane.on) if several else None
        k = k or pure_component(phase.model)
        if k is not None:
            i = face.components.index(k)
            unit = np.where(np.arange(len(face.components)) == i, 1.0, 0.0)
            at = evaluate_point(face, phase.model, t, p, unit, phase.root)
            out.append(abs(float(at.ln_phi[i] - plane.d[i])))
        else:
            x = np.asarray(phase.x, dtype=float) / sum(phase.x)
            at = evaluate_point(face, phase.model, t, p, x, phase.root)
            out.append(abs(tm_star(x, at.ln_phi, plane.d, plane.on)))
    return out


def test_e_f5_9_o2_at_the_exit_states() -> None:
    found = {name: active_tm(face, state) for name, (face, state) in _states().items()}
    assert all(found.values())  # every state has a phase besides its reference
    worst = max(found, key=lambda name: max(found[name]))
    for name, values in found.items():
        print(f"\nO-2 {name}: max |tm*| = {max(values):.3e}", end="")
    print(f"\nE-F5-9 O-2: max |tm*| = {max(found[worst]):.3e} at {worst} (bound {O2_BOUND:g})")
    assert max(found[worst]) <= O2_BOUND


def test_e_f5_9_o2_mutation_off_equilibrium() -> None:
    """The measure bites: each state read 0.01 K off its temperature, its last slot's first
    amount scaled by 1 + 1e-3 (tm* is second order in it), exceeds the bound (the shift alone
    leaves MG-LL in equilibrium: its ln γ does not depend on T)."""
    for name, (face, state) in _states().items():
        last = state.slots[-1]
        moved = dataclasses.replace(last, n=(last.n[0] * (1.0 + 1e-3), *last.n[1:]))
        shifted = dataclasses.replace(
            state, temperature=state.temperature + 0.01, slots=(*state.slots[:-1], moved)
        )
        assert max(active_tm(face, shifted)) > O2_BOUND, name


def assay(n: int) -> CubicPR:
    """The synthetic n-pseudo-component assay (module docstring)."""
    s = np.linspace(0.0, 1.0, n)
    return CubicPR(
        CubicParameters(
            components=tuple(f"PC{i + 1:02d}" for i in range(n)),
            critical_temperature=tuple(float(v) for v in 190.0 + 510.0 * s),
            critical_pressure=tuple(float(v) for v in 4.6e6 - 3.1e6 * s),
            acentric_factor=tuple(float(v) for v in 0.01 + 0.89 * s),
            molar_mass=tuple(float(v) for v in 0.016 + 0.384 * s),
            cp_coefficients=tuple((4.0, 0.0, 0.0, 0.0, 0.0) for _ in range(n)),
            kij=tuple(tuple(0.0 for _ in range(n)) for _ in range(n)),
        )
    )


@pytest.mark.parametrize("temperature", [800.0, 450.0], ids=["vapour", "two-phase"])
def test_e_f5_9_o8_near_pure_cost_at_n50(temperature: float) -> None:
    face = assay(N_ASSAY)
    z = tuple(1.0 / N_ASSAY for _ in range(N_ASSAY))
    state = flash_face(face, z, "TP", 1e5, temperature, face.molar_masses)
    times = []
    for _ in range(3):
        start = time.perf_counter()
        report = stability_of(face, state.slots, temperature, 1e5)
        times.append(time.perf_counter() - start)
    near_pure = [o for o in report.trials if o.trial.startswith("near_pure[")]
    median = statistics.median(times)
    print(
        f"\nE-F5-9 O-8: N = {N_ASSAY}, T = {temperature} K, {len(state.slots)} slot(s): "
        f"{len(report.trials)} jobs ({len(near_pure)} near_pure), test {median:.3f} s "
        f"(median of 3; {median / len(report.trials) * 1e3:.1f} ms/job); "
        f"{report.result} {report.claim_level}; host {platform.node()} {platform.machine()}"
    )
    assert len(near_pure) == N_ASSAY  # all components: no reduced set
    assert (report.result, report.claim_level) == ("pass", "local")
