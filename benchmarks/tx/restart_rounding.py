"""What rounding does to a running integral over many restarts of `bdf.variable`
(`docs/design/TX-design.md` section 16; LINE08-D08-TX-R10).

    restart_rounding.py [--check]

No solver runs. The step formula of `dynamic/formula.py` integrates a constant flow, for which every
order is exact, over the steps that the control takes after a restart when nothing happens: 1e-3 H,
doubled until the end, orders 1, 2, 3, 2, 2, ... (read from TX-8 at rtol = 1e-6). So whatever is
left is rounding. `--check` holds the bounds that section 16 states."""

from __future__ import annotations

import sys
from collections.abc import Callable, Sequence
from fractions import Fraction

from openflowsheet.dynamic.formula import BDF_VARIABLE, StepFormula

U = 2.0**-53
ORDERS = (1, 2, 3, 2, 2, 2, 2, 2, 2, 2)
#: The intervals H, s: those of the scan in section 16.
INTERVALS = (0.1, 0.2, 0.5, 1.0, 2.0, 5.0, 7.0, 10.0, 15.0, 20.0, 50.0, 100.0, 200.0, 700.0)

type Past = Callable[[StepFormula, Sequence[float]], float]


def as_built(formula: StepFormula, rows: Sequence[float]) -> float:
    """The plain sum, which `StepFormula.past` was until TX-WO8d (2026-12-29)."""
    found = formula.w[0] * rows[0]
    for weight, row in zip(formula.w[1:], rows[1:], strict=False):
        found += weight * row
    return found


def differences(formula: StepFormula, rows: Sequence[float]) -> float:
    """The same sum by a + sum w = 0: the newest row has the weight -a, the others count by their
    distance from it. `StepFormula.past` since TX-WO8d."""
    found = 0.0
    for weight, row in zip(formula.w[1:], rows[1:], strict=False):
        found += weight * (row - rows[0])
    return -formula.a * rows[0] + found


def formulas(interval: float) -> list[StepFormula]:
    """The formulas of the steps of one interval."""
    ends = [min(1e-3 * interval * (2 ** (k + 1) - 1), interval) for k in range(len(ORDERS))]
    s, found = [0.0, -ends[0]], []
    for order, end in zip(ORDERS, ends, strict=True):
        ages = [s[0] - old for old in s[: order + 1]]
        found.append(BDF_VARIABLE.formula(end - s[0], ages))
        s.insert(0, end)
    return found


def over(steps: Sequence[StepFormula], q: float, flow: float, past: Past) -> float:
    """The integral at the end of an interval that begins at `q`."""
    rows = [q, q - steps[0].h * flow]
    for formula in steps:
        rows.insert(0, (flow - past(formula, rows)) / formula.a)
    return rows[0]


def interface(interval: float, restarts: int, past: Past, anew: bool) -> float:
    """The largest closure at any restart, over what was given. `anew`: the integral begins at 0
    after each restart and the parts are added with a compensated sum (Neumaier)."""
    steps, q, s, c, worst = formulas(interval), 0.0, 0.0, 0.0, 0.0
    flow = 4.0e4 / 3.0
    for n in range(1, restarts + 1):
        if anew:
            part = over(steps, 0.0, flow, past)
            total = s + part
            c += (s - total) + part if abs(s) >= abs(part) else (part - total) + s
            s = total
            q = s + c
        else:
            q = over(steps, q, flow, past)
        given = Fraction(flow) * Fraction(interval) * n
        worst = max(worst, abs(float((Fraction(q) - given) / given)))
    return worst


def theta(formula: StepFormula) -> float:
    """1 + sum w / a of the stored numbers, in 2^-53."""
    return float((Fraction(formula.a) + sum(map(Fraction, formula.w))) / Fraction(formula.a)) / U


def misses(interval: float) -> float:
    """How far the stored weights are from the exact ones of the stored lengths, over what `bound`
    takes for the rounding of the step: (k + 4) sum |w|."""
    s, worst = [Fraction(0), Fraction(-formulas(interval)[0].h)], 0.0
    for formula in formulas(interval):
        h, k = Fraction(formula.h), formula.order
        back = [h + s[0] - old for old in s[: k + 1]]
        a = sum(Fraction(1, j) for j in range(1, k + 1)) / h
        exact = [-a] if k == 1 else [_weight(back, j, a) for j in range(k + 1)]
        off = sum(abs(Fraction(w) - one) for w, one in zip(formula.w, exact, strict=True))
        allowed = (k + 4) * sum(map(abs, formula.w)) * U
        worst = max(worst, float(off + abs(Fraction(formula.a) - a)) / allowed)
        s.insert(0, s[0] + h)
    return worst


def _weight(back: Sequence[Fraction], j: int, a: Fraction) -> Fraction:
    """w_j = l_j'(s_new) - a l_j(s_new) over rows that are `back` before the new state."""
    others = [b for i, b in enumerate(back) if i != j]
    value = Fraction(1)
    for b in others:
        value *= b / (b - back[j])
    return value * (sum(1 / b for b in others) - a)


def bound(interval: float) -> float:
    """C of claim R10-1: the most that the roundings of one interval leave at its end, in 2^-53 of
    the largest integral in it."""
    steps, found = formulas(interval), 0.0
    for made, formula in enumerate(steps):
        rows = [1.0, *[0.0] * (made + 1)]  # a change of the row that this step makes
        for later in steps[made + 1 :]:
            rows.insert(0, -as_built(later, rows) / later.a)
        found += abs(rows[0]) * (formula.order + 4) * sum(map(abs, formula.w)) / formula.a
    return found


def drift(interval: float, past: Past, content: float = 1.0 / 3.0, restarts: int = 100) -> float:
    """What a content that nothing enters or leaves gains per restart, in 2^-53 of it."""
    steps, x = formulas(interval), content
    for _ in range(restarts):
        x = over(steps, x, 0.0, past)
    return (x / content - 1.0) / U / restarts


def main() -> int:
    print(
        "H, s | largest 1 + sum w/a | gain of a quiet content per restart: built, differences | C"
    )
    print("(all but H in 2^-53)")
    gains = []
    for interval in INTERVALS:
        steps = formulas(interval)
        built, cured = drift(interval, as_built), drift(interval, differences)
        gains.append((abs(built), abs(cured)))
        largest = max((theta(one) for one in steps), key=abs)
        print(f"{interval:g} | {largest:.1f} | {built:.1f}, {cured:.2f} | {bound(interval):.0f}")
    print("restarts, H = 1 s | closure of an interface: running, from 0; differences: running")
    found = {}
    for restarts in (100, 1000, 10_000, 100_000):
        ways = ((as_built, False), (as_built, True), (differences, False))
        found[restarts] = [interface(1.0, restarts, *way) for way in ways]
        print(restarts, "|", ", ".join(f"{value:.1e}" for value in found[restarts]))
    if "--check" not in sys.argv[1:]:
        return 0
    held = {
        "running, over 1e-12 at 100 restarts": found[100][0] > 1e-12,
        "from 0, at most 1e-14 at 100 000 restarts": found[100_000][1] <= 1e-14,
        "the stored weights miss by at most 3 (k + 4) sum |w| u": max(map(misses, INTERVALS))
        <= 3.0,
        "the bound (4 C + 2) u is below 1e-12": (4 * max(map(bound, INTERVALS)) + 2) * U < 1e-12,
        "a quiet content gains over 100 u per restart at some H": max(g[0] for g in gains) > 100.0,
        "by differences at most 10 u at every H": max(g[1] for g in gains) <= 10.0,
    }
    for text, holds in held.items():
        print("holds" if holds else "FAILS", text)
    return 0 if all(held.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
