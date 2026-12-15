"""LINE07-VR-3 (V-1; `docs/derivations/VR-verification-repairs.md` §4.3): write the expected
numbers of SC-1 to SC-21 to `benchmarks/vr/reference.json`.

Every number is computed here in exact rational arithmetic (`fractions.Fraction`) with one rounding
to binary64 (`Fraction.__float__`, round-to-nearest-even), from ADR 0016 D3's unit definitions as
written in this file (independent of `openflowsheet.units`): `SI = RN(a·D(v) + b)` for a value,
`τ = RN(a·D(absolute) + D(relative)·s)` for a tolerance (the linear part only), `D(v)` the shortest
decimal of `v` (`repr`) read exactly. Differences of doubles within a factor 2 are exact
(Sterbenz) and are computed as binary64 subtractions, then asserted equal to their exact rational.

The self-assertions are the claims marked (g) in §4.3 (SC-1, SC-3, SC-4, SC-5, SC-11) and the
measured facts M2 and M5; the script refuses to write (exit 1, `FAIL <claim>`) when one fails.
Usage:
    python scripts/vr_reference.py            # write the file
    python scripts/vr_reference.py --check    # exit 1 when the file differs from what this writes
"""

from __future__ import annotations

import json
import math
import sys
from fractions import Fraction
from pathlib import Path
from typing import Any, Final

ROOT: Final = Path(__file__).resolve().parent.parent
OUT: Final = ROOT / "benchmarks" / "vr" / "reference.json"

#: ADR 0016 D3's linear parts `a` and offsets `b`, by (kind, unit), exact; a kind's SI unit is 1, 0.
_PSI: Final = Fraction("0.45359237") * Fraction("9.80665") / Fraction("0.0254") ** 2
UNITS: Final[dict[tuple[str, str], tuple[Fraction, Fraction]]] = {
    ("heat_rate", "W"): (Fraction(1), Fraction(0)),
    ("heat_rate", "kW"): (Fraction(1000), Fraction(0)),
    ("temperature", "K"): (Fraction(1), Fraction(0)),
    ("temperature", "degC"): (Fraction(1), Fraction(5463, 20)),
    ("temperature", "degF"): (Fraction(5, 9), Fraction(45967, 180)),
    ("pressure", "Pa"): (Fraction(1), Fraction(0)),
    ("pressure", "psi"): (_PSI, Fraction(0)),
    ("mole_fraction", "%"): (Fraction(1, 100), Fraction(0)),
    ("molar_flow", "mol/s"): (Fraction(1), Fraction(0)),
}


def decimal(value: float) -> Fraction:
    """ADR 0016 D2's `D(v)`."""
    return Fraction(repr(value))


def si(kind: str, unit: str, value: float) -> float:
    a, b = UNITS[(kind, unit)]
    return float(a * decimal(value) + b)


def tolerance(
    kind: str,
    unit: str,
    target: float,
    absolute: float,
    relative: float = 0.0,
    scale: float | None = None,
) -> tuple[float, float]:
    """`(τ, s)`: §4.2's applied tolerance and its reference."""
    a, _ = UNITS[(kind, unit)]
    s = a * decimal(scale) if scale is not None else abs(Fraction(target))
    return float(a * decimal(absolute) + decimal(relative) * s), float(s)


class Claims:
    def __init__(self) -> None:
        self.failed: list[str] = []

    def bits(self, name: str, found: float, expected: float) -> None:
        if found.hex() != expected.hex():
            self.failed.append(f"{name}: {found!r} != {expected!r}")

    def true(self, name: str, condition: bool) -> None:
        if not condition:
            self.failed.append(name)


def build() -> tuple[dict[str, Any], list[str]]:  # noqa: PLR0915 - one table, row by row
    c = Claims()
    doc: dict[str, Any] = {
        "source": "docs/derivations/VR-verification-repairs.md §4.3 (LINE07-VR-3)",
        "generator": "scripts/vr_reference.py",
    }
    # M2: the review's perturbed value and its exact error against 100.
    perturbed = 100.0 + 1e-10
    e_star = perturbed - 100.0
    c.true("M2 Sterbenz", Fraction(perturbed) - 100 == Fraction(e_star))
    c.true("M2 7037*2^-46", Fraction(e_star) == Fraction(7037, 2**46))
    c.bits("M2 e*", e_star, 1.000017846308765e-10)
    below = math.nextafter(e_star, 0.0)
    c.bits("SC-11 nextafter(e*, 0)", below, 1.0000178463087649e-10)
    # M5: X08's q_decanter at a declared 1e-9 W.
    q = 1155601.09751954
    c.bits("M5 ulp", math.ulp(q), 2.3283064365386963e-10)
    c.true("M5 4.29 ulps", round(1e-9 / math.ulp(q), 2) == 4.29)
    doc["M2"] = {"perturbed": perturbed, "e_star": e_star, "e_star_below": below}
    doc["M5"] = {"q_decanter": q, "ulp": math.ulp(q), "ulps": 1e-9 / math.ulp(q)}

    # SC-1 (g): absolute-only tolerances.
    sc1 = [
        ("heat_rate", "W", 1e-9, 1e-09),
        ("heat_rate", "kW", 7e-13, 7e-10),
        ("temperature", "degF", 1.8e-9, 1e-09),
        ("temperature", "degC", 1e-9, 1e-09),
        ("pressure", "psi", 1e-13, 6.894757293168362e-10),
        ("mole_fraction", "%", 1e-7, 1e-09),
    ]
    rows = []
    for kind, unit, absolute, expected in sc1:
        tau, _ = tolerance(kind, unit, 1.0, absolute)
        c.bits(f"SC-1 {unit}", tau, expected)
        rows.append({"kind": kind, "unit": unit, "absolute": absolute, "tau": tau})
    c.bits("SC-1 naive kW", 7e-13 * 1000, 7.000000000000001e-10)
    c.bits("SC-1 naive degF", 1.8e-9 * 5 / 9, 9.999999999999999e-10)
    c.bits("SC-1 degC full map", si("temperature", "degC", 1e-9), 273.150000001)
    c.true("SC-1 discriminates", 7e-13 * 1000 != rows[1]["tau"] and 1.8e-9 * 5 / 9 != 1e-9)
    doc["SC-1"] = rows

    # SC-2: an offset unit.
    t = si("temperature", "degC", 25.0)
    off = 298.150001 - t
    c.true("SC-2 Sterbenz", Fraction(298.150001) - Fraction(t) == Fraction(off))
    c.bits("SC-2 t", t, 298.15)
    c.bits("SC-2 value", off, 9.999999974752427e-07)
    doc["SC-2"] = {"t": t, "tau": tolerance("temperature", "degC", t, 1e-9)[0], "fail": off}

    # SC-3 (g): unit invariance.
    spellings = [("degC", 25.0, 1e-9), ("degF", 77.0, 1.8e-9), ("K", 298.15, 1e-9)]
    sc3 = []
    for unit, value, absolute in spellings:
        target = si("temperature", unit, value)
        tau, _ = tolerance("temperature", unit, target, absolute)
        c.bits(f"SC-3 t {unit}", target, 298.15)
        c.bits(f"SC-3 tau {unit}", tau, 1e-09)
        sc3.append({"unit": unit, "value": value, "absolute": absolute, "t": target, "tau": tau})
    doc["SC-3"] = sc3

    # SC-4 (g): relative, with and without a scale.
    sc4 = []
    for name, kind, unit, target, scale, expected, ref in [
        ("no scale", "molar_flow", "mol/s", 100.0, None, 1e-10, 100.0),
        ("scale 101", "molar_flow", "mol/s", 100.0, 101.0, 1.01e-10, 101.0),
        ("scale 100", "molar_flow", "mol/s", 100.0, 100.0, 1e-10, 100.0),
        ("degC", "temperature", "degC", t, None, 2.9815e-10, t),
    ]:
        tau, s = tolerance(kind, unit, target, 0.0, 1e-12, scale)
        c.bits(f"SC-4 tau {name}", tau, expected)
        c.bits(f"SC-4 reference {name}", s, ref)
        sc4.append({"case": name, "t": target, "scale": scale, "tau": tau, "reference": s})
    c.bits("SC-4 naive degC", 1e-12 * 298.15, 2.9814999999999995e-10)
    c.true("SC-4 discriminates", 1e-12 * 298.15 != sc4[3]["tau"])
    doc["SC-4"] = sc4
    # SC-4 (g), codex VR-RES-1: s = |Fraction(t)| (DECISION VR-3-1), not the decimal D(t).
    tau, s = tolerance("temperature", "K", 1.1, 0.0, 1e-9)
    c.bits("SC-4 Fraction(t)", tau, float.fromhex("0x1.2e5d9e5c45271p-30"))
    c.bits("SC-4 D(t)", float(decimal(1e-9) * decimal(1.1)), float.fromhex("0x1.2e5d9e5c45270p-30"))
    c.true("SC-4 Fraction(t) discriminates", tau != float(decimal(1e-9) * decimal(1.1)))
    doc["SC-4 Fraction"] = {"t": 1.1, "relative": 1e-9, "tau": tau, "reference": s}

    # SC-5 (g): a derived target's first-order correction.
    r, j = 2.0**-20, -(2.0**10)
    value = (350.0 - 350.0) - r / j
    c.true("SC-5 exact", Fraction(value) == -Fraction(r) / Fraction(j))
    c.bits("SC-5 value", value, 9.313225746154785e-10)
    c.bits("SC-5 2^-30", value, 2.0**-30)
    c.true("SC-5 pass at 1e-9", abs(value) <= 1e-9)
    c.true("SC-5 fail at 2^-31", abs(value) > 2.0**-31)
    doc["SC-5"] = {"x": 350.0, "t": 350.0, "r": r, "J": j, "value": value, "tight": 2.0**-31}

    # SC-7, SC-8: a zero target; the sign convention.
    doc["SC-7"] = {"t": 0.0, "fail": 2e-9 - 0.0}
    up, down = (100.0 + 2.0**-40) - 100.0, (100.0 - 2.0**-40) - 100.0
    c.true("SC-8 exact", Fraction(up) == Fraction(1, 2**40) == -Fraction(down))
    c.bits("SC-8 magnitude", up, 9.094947017729282e-13)
    doc["SC-8"] = {"up": up, "down": down}

    # SC-9 to SC-12: the perturbed FB-04 state against declared tolerances.
    c.true("SC-9 fails at 1e-12", e_star > 1e-12)
    c.true("SC-10 near threshold", 1e-10 < e_star <= 1e-8 and e_star <= 1e-9)
    c.true("SC-11 equality passes", e_star <= e_star and e_star > below)
    tau_rel, _ = tolerance("molar_flow", "mol/s", 100.0, 0.0, 1e-12)
    tau_101, _ = tolerance("molar_flow", "mol/s", 100.0, 0.0, 1e-12, 101.0)
    c.true("SC-12 relative fails", e_star > tau_rel)
    c.true("SC-12 scale 101 passes", e_star <= tau_101)
    doc["SC-9-12"] = {"e_star": e_star, "relative": tau_rel, "relative_scale_101": tau_101}

    # SC-14: q_unit written 1.0 kW with 7e-13 kW.
    q_t = si("heat_rate", "kW", 1.0)
    c.bits("SC-14 t", q_t, 1000.0)
    doc["SC-14"] = {"t": q_t, "tau": tolerance("heat_rate", "kW", q_t, 7e-13)[0]}
    return doc, c.failed


def render(doc: dict[str, Any]) -> str:
    return json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n"


def main(argv: list[str]) -> int:
    doc, failed = build()
    if failed:
        for claim in failed:
            print(f"FAIL {claim}")
        print(f"FAIL vr_reference: {len(failed)} claim(s) failed, nothing written")
        return 1
    text = render(doc)
    if argv == ["--check"]:
        current = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
        ok = current == text
        print(f"{'PASS' if ok else 'FAIL'} vr_reference --check: {OUT.relative_to(ROOT)}")
        return 0 if ok else 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8")
    print(f"PASS vr_reference: wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
