"""Measured floor of the FB-04 chain in double precision (FB04-registration.md §4).

Evaluates the registration's chain with the legacy IAPWS-95 kernels (`thermo/iapws95.py`: `phi_jet`,
`_pressure`, `_tsat`, `_saturation`; the C = 1 reduction's ingredients) in IEEE double and compares
each quantity with `benchmarks/f5/fb04/reference.json`. This is a measurement of the product's
evaluation floor, never an expectation. Exit 1 when any error exceeds tolerance / MARGIN.

    PYTHONPATH=src python docs/derivations/scripts/fb04_floor.py
"""

from __future__ import annotations

import json
import sys
from decimal import Decimal
from pathlib import Path

from openflowsheet.thermo import iapws95 as k

REF = Path(__file__).resolve().parents[3] / "benchmarks" / "f5" / "fb04" / "reference.json"
MARGIN = 100
R = k.R_S * k.M


def props(t: float, rho: float) -> tuple[float, float]:
    tau, dl = k.T_C / t, rho / k.RHO_C
    i, r = k.phi_jet(tau, dl)
    return R * t * (1 + tau * (i.t + r.t) + dl * r.d), R * (tau * (i.t + r.t) - i.phi - r.phi)


def rho_vapour(t: float, p: float) -> float:
    rho = p / (k.R_S * t)
    for _ in range(50):
        pp, dp = k._pressure(t, rho)
        rho -= (pp - p) / dp
    return rho


def main() -> int:
    ref = json.loads(REF.read_text(encoding="utf-8"))
    t1, p1, p2, eta, n, t0 = 623.15, 3.0e6, 7.5e4, 0.85, 100.0, 298.15
    h1, s1 = props(t1, rho_vapour(t1, p1))
    tsat = k._tsat(p2)
    assert tsat is not None
    sat = k._saturation(tsat[0])
    assert sat is not None
    (hl, sl), (hv, sv) = props(tsat[0], sat.rho_l), props(tsat[0], sat.rho_v)
    x = (s1 - sl) / (sv - sl)
    hs = hl + x * (hv - hl)
    h2 = h1 + eta * (hs - h1)
    i0, _ = k.phi_jet(k.T_C / t0, 1e5 / (k.R_S * t0) / k.RHO_C)
    hig = R * t0 * (1 + k.T_C / t0 * i0.t)

    def el(h: float) -> float:
        return (h - hig) / k.M

    rows = (  # (quantity, double value, reference, absolute tolerance)
        ("A1 T_isen [K]", tsat[0], ref["isen"]["T"], Decimal("3e-9")),
        ("A1 beta_isen", x, ref["isen"]["beta_VAPOR"], Decimal("1e-10")),
        ("A1 h_isen [J/kg]", el(hs), ref["isen"]["h_mass_elemental"], Decimal("1e-5")),
        ("A2 beta_out", (h2 - hl) / (hv - hl), ref["outlet"]["beta_VAPOR"], Decimal("1e-10")),
        ("A2 h_out [J/kg]", el(h2), ref["outlet"]["h_mass_elemental"], Decimal("1e-5")),
        ("A3 h_in [J/kg]", el(h1), ref["inlet"]["h_mass_elemental"], Decimal("1e-5")),
        ("A4 W [W]", n * eta * (hs - h1), ref["W"], Decimal("1e-9") * abs(Decimal(ref["W"]))),
    )
    worst = Decimal(0)
    for name, got, want, tol in rows:
        err = abs(Decimal(repr(got)) - Decimal(want))
        worst = max(worst, err / tol)
        print(f"{name:18s} |error| = {float(err):.3e}  tolerance = {float(tol):.1e}")
    ok = worst * MARGIN <= 1
    print(
        f"{'PASS' if ok else 'FAIL'}: worst error/tolerance {float(worst):.2e} (limit {1 / MARGIN})"
    )
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
