"""X28F-BOUND, cause 2: X27's steep cases and its 400 rough starts, without and with the hold rule.

The harness is X27's own (`docs/design/prototypes/x27/fix2.py`), read from the path given:

    python docs/design/prototypes/x28f/steep.py <x27 prototypes directory> [<rule> ...]
    python docs/design/prototypes/x28f/steep.py <x27 prototypes directory> roots

A rule is `none`, `hold`, `least` or `fraction` (`hold.py`). `roots` (4 min): the
steady states of each rough start's flowsheet, from a scan of its CO balance, against whether the
solve with the hold rule converged. A rough start gets the rule after a failure only.
"""

import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE), sys.argv[1]]

import fix2  # noqa: E402
import numpy as np  # noqa: E402
from hold import held  # noqa: E402

dc1, fix1 = fix2.dc1, fix2.fix1
STEEP = ((3, 10), (3, 30), (5, 10), (10, 3), (10, 10), (10, -10), (20, 1), (20, 3), (20, 10))
END, NEWTON = {}, fix2.solve_newton


def kept(*args, **more):
    found = NEWTON(*args, **more)
    END["x"] = np.asarray(found.x)
    return found


fix2.solve_newton = kept


def heated(k0, rise, rule):
    if rule is None:
        return fix2.heated(k0, rise)
    with held(rule):
        return fix2.heated(k0, rise)


def small(rule):
    """400 random slips exp(-1) to exp(-25) and temperature steps of -40 to 60 K."""
    rng, good, off = np.random.default_rng(7), 0, 0.0
    for _ in range(400):
        ended = heated(float(rng.uniform(1, 25)), float(rng.uniform(-40, 60)), rule)
        if ended.startswith("CONVERGED"):
            good += 1
            off = max(off, abs(END["x"][1] + END["x"][2] - 1.0))
    print(f"{rule}: one reactant, 400 random steps: {good} converged, balance off {off:.1e}")


def case(seed):
    r = np.random.default_rng(seed)
    o = {"strong": float(r.uniform(0, 6)), "purge": float(10 ** r.uniform(-2, -0.3))}
    problem, z, raw, _ = dc1.flowsheet(full=True, eps=1e-6, shake=5000 + seed, **o)
    return o, problem, fix1.opened(z, raw)


def solved(problem, z, rule):
    found, _, x = fix1.from_state(problem, z)
    if rule is not None and not found.converged:
        with held(rule):
            found, _, x = fix1.from_state(problem, z)
    return found, x


def rough(rule):
    ended, by, its, off = Counter(), Counter(), [], 0.0
    for seed in range(400):
        _, problem, z = case(seed)
        found, x = solved(problem, z, rule)
        ended[found.outcome] += 1
        by.update(found.blocked_by)
        if found.converged:
            its.append(found.iterations)
            off = max(off, fix1.balance(x))
    print(
        f"{rule}: 400 rough starts {dict(ended)}, blocked by {dict(by)}, iterations median "
        f"{np.median(its):g} max {max(its)}, balance off {off:.1e}",
        flush=True,
    )


def steady(strong, purge, rate=3.0):
    """The CO inlets at which the CO balance of the recycle closes, the other flows eliminated."""
    back = (1 - purge) * np.array([1, 0.5, 0.1, 1, 1, 1.0]) * (1 - dc1.CUT)

    def balance(s):
        m = np.r_[s, dc1.FEED[1:]]
        for _ in range(5000):
            x = 1 - np.exp(-rate * np.exp(-strong * (s - 1.0)) * 4.12 / m.sum())
            n = np.r_[s, ((dc1.FEED + back * dc1.NU * s * x) / (1 - back))[1:]]
            if abs(n - m).max() < 1e-13 * m.max():
                break
            m = n
        return s - dc1.FEED[0] - back[0] * s * (1 - x)

    grid = np.r_[np.linspace(0.9, 3, 4001), np.geomspace(3.0001, 400, 3000)]
    sign = np.sign([balance(s) for s in grid])
    return grid[np.flatnonzero(sign[1:] != sign[:-1])]


def roots():
    table = Counter()
    for seed in range(400):
        o, problem, z = case(seed)
        at = steady(**o)
        near = "a steady state near the feed" if at.min() < 1.5 else "CO inlet above 1.5 feeds only"
        good = "converged" if solved(problem, z, "hold")[0].converged else "not converged"
        table[f"{good}: {len(at)} steady states, {near}"] += 1
    for line, count in sorted(table.items()):
        print(count, line)


if __name__ == "__main__":
    if sys.argv[2:] == ["roots"]:
        roots()
        sys.exit()
    for rule in sys.argv[2:] or ["none", "hold", "least", "fraction"]:
        rule = None if rule == "none" else rule
        line = "; ".join(f"({k0},{rise:+d}) {heated(k0, rise, rule)}" for k0, rise in STEEP)
        print(f"{rule}: steep: {line}", flush=True)
        small(rule)
        rough(rule)
