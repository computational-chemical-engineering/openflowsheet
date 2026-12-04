"""Reference values of foundation rulings Q2.A11 (a) (IAPWS-95's ideal-gas anchor) for F4-WO3.

50-digit closed forms on ``s05_reference.py``'s coefficients and functions (φ° written down there,
φ°_τ by ``mp.diff``, the liquid by its density root), at T° the double nearest 298.15 K and
P° = 1e5 Pa (Q2.R1):

    h_ig = R T° (1 + τ φ°_τ),  s_ig = R (τ φ°_τ − φ°(τ, δ°)),  τ = T_c/T°,  δ° = P°/(R_s T° ρ_c)

with R = R_s M (the formulation's molar R). The LIQUID at (T°, P°) gives the non-vanishing controls
h_L − h_ig and s_L − s_ig, and Q2.A8's δ beside IAPWS-95 for the synthetic Δvap h° = 44 000 J/mol
is −44 000 − (h_L − h_ig).

Claims (the generator refuses to emit otherwise, Q2.A11): ln(P°/P_sat(T°)) > ε_σ (the liquid is the
stable phase); every smallest error and every mutation of Q2.A11 (a) moves the value it acts on by
more than 1e3 times that value's bound (1e-12 relative for the anchor values, 1e-10 for the
controls).

    python docs/derivations/scripts/f4_convention_reference.py --check
    python docs/derivations/scripts/f4_convention_reference.py --emit
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import s05_reference as s05  # noqa: E402
from mpmath import mp, mpf  # noqa: E402

OUT = HERE / "f4_convention_reference.json"
CLAIMS: list[str] = []
#: Q2.A11 (a)'s bounds: the anchor values, the LIQUID controls (relative).
BOUND_ANCHOR = mpf("1e-12")
BOUND_CONTROL = mpf("1e-10")
#: Q2.A8's synthetic Δvap h°, J/mol.
DVAP_H = mpf("44000.0")
#: CODATA 2018 R, J/(mol K) (the "smallest error" of Q2.A11 (a)).
R_CODATA = mpf("8.314462618")
#: A density seed for the liquid at (T°, P°), kg/m3 (the root is claimed independent of it).
LIQUID_SEEDS = ("997.0", "1000.0")


def claim(condition: bool, text: str) -> None:
    if not condition:
        raise SystemExit(f"claim failed: {text}")
    CLAIMS.append(text)


def ideal(t: Any, p: Any, r: Any = None) -> tuple[Any, Any]:
    """(h_ig, s_ig) at (t, p) from φ° alone; `r` replaces the molar R (a mutation)."""
    r = s05.R if r is None else r
    tau, delta = s05.T_C / t, p / (s05.R_S * t * s05.RHO_C)
    phi_t = mp.diff(lambda x: s05.phi0(x, delta), tau)
    return r * t * (1 + tau * phi_t), r * (tau * phi_t - s05.phi0(tau, delta))


def build() -> dict[str, Any]:
    t0, p0 = s05.d("298.15"), s05.d("1e5")
    h_ig, s_ig = ideal(t0, p0)
    roots = [s05.rho_root(t0, p0, seed) for seed in LIQUID_SEEDS]
    claim(abs(roots[0] - roots[1]) < mpf(10) ** (8 - mp.dps), "the liquid root is seed-free")
    liquid = s05.at_rho(t0, roots[0])
    h_control, s_control = liquid["h"] - h_ig, liquid["s"] - s_ig
    sat = s05.saturation(t0, "997.0", "0.023")
    claim(
        mp.log(p0 / sat["psat"]) > s05.EPS_SIGMA,
        "ln(P°/P_sat(T°)) > eps_sigma: the liquid is the stable phase at (T°, P°)",
    )

    def moves(name: str, moved: Any, value: Any, bound: Any) -> None:
        claim(
            abs(moved - value) > 1000 * bound * abs(value),
            f"{name} moves its value by more than 1e3 times its bound",
        )

    moves("T° + 0.01 K in h_ig", ideal(t0 + mpf("0.01"), p0)[0], h_ig, BOUND_ANCHOR)
    moves("CODATA's R in h_ig", ideal(t0, p0, R_CODATA)[0], h_ig, BOUND_ANCHOR)
    moves("P° = 101 325 Pa in s_ig", ideal(t0, s05.d("101325"))[1], s_ig, BOUND_ANCHOR)
    tau = s05.T_C / t0
    phi_t = mp.diff(lambda x: s05.phi0(x, mpf(1)), tau)
    moves("φ° at δ = 1 in s_ig", s05.R * (tau * phi_t - s05.phi0(tau, mpf(1))), s_ig, BOUND_ANCHOR)
    moves("anchoring on l in the h control", mpf(0), h_control, BOUND_CONTROL)
    moves("anchoring on l in the s control", mpf(0), s_control, BOUND_CONTROL)
    return {
        "generator": "docs/derivations/scripts/f4_convention_reference.py",
        "T0": s05.s(t0),
        "P0": s05.s(p0),
        "h_ig": s05.s(h_ig),
        "s_ig": s05.s(s_ig),
        "liquid_h_minus_h_ig": s05.s(h_control),
        "liquid_s_minus_s_ig": s05.s(s_control),
        "bridge_delta_dvap_44000": s05.s(-DVAP_H - h_control),
        "psat_T0": s05.s(sat["psat"]),
        "claims": CLAIMS,
    }


def encode(document: dict[str, Any]) -> bytes:
    return (json.dumps(document, indent=1, sort_keys=True) + "\n").encode()


def main(argv: list[str]) -> int:
    data = encode(build())
    if "--check" in argv:
        same = OUT.exists() and OUT.read_bytes() == data
        print(f"f4_convention_reference: {'PASS' if same else 'FAIL'} ({len(CLAIMS)} claims)")
        return 0 if same else 1
    if "--emit" in argv:
        OUT.write_bytes(data)
        print(f"f4_convention_reference: wrote {OUT.name} ({len(CLAIMS)} claims)")
        return 0
    print("choose --check or --emit", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
