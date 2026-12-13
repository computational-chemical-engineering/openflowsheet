"""F5-WO2b part c's grid: composed.pr-c1-v1 through `flash()` on the coverage matrix's material.

z_light in {1e-5, 1e-6, 1e-7, 1e-8} (each light equal, NH3 the rest), P in {5e5, 1e6, 1.5e6}
Pa, T in {240, 260} K: 24 TP points. Per point: status, signature, beta_V, the note's
prediction Sum z_light / (1 - y_NH3) (design note section 6, Part c), the largest liquid light
amount. The falsifier is a signature without VAPOR (`FALSIFIER` line); the script reports it
and acts on nothing. Usage: `PYTHONPATH=src:scripts python scripts/f5_prc1_grid.py`.
"""

from __future__ import annotations

import sys

import coverage_matrix as cm

from openflowsheet.material.phase_id import PhaseId
from openflowsheet.phase import FlashBasis, flash

METHOD = "composed.pr-c1-v1"
TP = (("T", "temperature"), ("P", "pressure"))
VAPOR = PhaseId("VAPOR", None, 1)
LIQUID = PhaseId("LIQUID", None, 1)


def main() -> int:
    registry = cm._builtin_registry()
    (method,) = [m for m in registry.descriptors(("property_method",)) if m.id == METHOD]
    _, provider = cm._material_of(method, cm.load_bases()[METHOD]).fresh()
    components = provider.describe().components
    heavy = components.index("NH3")
    lights = [i for i in range(len(components)) if i != heavy]
    falsified = 0
    for z_light in (1e-5, 1e-6, 1e-7, 1e-8):
        z = [z_light] * len(components)
        z[heavy] = 1.0 - z_light * len(lights)
        for p in (5e5, 1e6, 1.5e6):
            for t in (240.0, 260.0):
                head = f"z_light {z_light:.0e} P {p:.1e} T {t:.0f}"
                try:
                    found = flash((*z, t, p), TP, "method", provider, FlashBasis((1.0,) * len(z)))
                except Exception as error:  # noqa: BLE001 - every failure is the point's outcome
                    print(f"{head} | {type(error).__name__}: {error}")
                    falsified += 1
                    continue
                labels = [f"{phase.family}" for phase in found.signature]
                phases = {outlet.phase: outlet.n for outlet in found.phases}
                if VAPOR not in found.signature:
                    falsified += 1
                    print(f"FALSIFIER {head} | signature {labels}")
                    continue
                vapour = phases[VAPOR]
                y_nh3 = vapour[heavy] / sum(vapour)
                predicted = z_light * len(lights) / (1.0 - y_nh3)
                liquid = phases.get(LIQUID)
                lights_l = max(liquid[i] for i in lights) if liquid is not None else None
                beta = found.fraction(VAPOR)
                print(
                    f"{head} | ok | {labels} | beta_V {beta!r} | predicted {predicted!r} "
                    f"| rel {abs(beta - predicted) / predicted:.2e} | y_NH3 {y_nh3:.6f} "
                    f"| liquid lights max {lights_l!r} | stability {found.stability.claim}"
                )
    print(f"SUMMARY 24 points, {falsified} without VAPOR or failed")
    return 1 if falsified else 0


if __name__ == "__main__":
    sys.exit(main())
