"""X28F-DC2, point 5: how wrong a trace is in a result that is `VERIFIED` today. No rule, no patch.

    PYTHONPATH=src:.:scripts:tests:tests/x13 \
        python docs/design/prototypes/x28f/check/trace_today.py reuse
    ... trace_today.py opening
    ... trace_today.py scan <seed> <runs> [low]

`std.cstr` (CO + H2O -> CO2 + H2, irreversible, partial pressures, outlet temperature given) whose
outlet comes back but for a purge p; feed 1 mol/s of CO at 500 K and a trace s of H2O. The public
entry `run_v2_compiled`. `reuse`: the recycle's hint is the converged result of the same flowsheet
with a little less H2O in the feed. `scan`: random purge (1e-3 or 1e-4), trace feed (1e-9 to 1e-7
mol/s), rate and hint (main flow off by a factor of 0.2 to 30), so that Newton iterates;
`opening`: no reaction (`std.conversion_reactor`, conversion 0); the hint holds the right main
flows and no H2O, as from a result without the trace; s / p by hand. `low`: only main flows that
start too low, where the second start ends in one full step. The answer: s = p n + V k(T) y_CO
y_H2O (P / 1 bar)^2 for the H2O flow n at the outlet, solved by hand with the main flows of the
closed balance (CO: 1 = p n_CO + the same rate).
"""

import json
import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]

import reactors  # noqa: E402
from test_x13_second_start import SHIFT, tank, with_a_recycle  # noqa: E402
from unit_support import quantity, rate, run  # noqa: E402

E_A, T_REF, T, P, V = 7.0e4, 680.0, 500.0, 1.0e5, 0.9


def answer(s, p, k_ref):
    """n_H2O at the tank's outlet: bisection on its own balance, the others closed in it."""
    k = V * k_ref * math.exp(-E_A / 8.31446261815324 * (1 / T - 1 / T_REF)) * (P / 1e5) ** 2

    def open_row(n):
        xi = s - p * n
        co, other = (1.0 - xi) / p, 2.0 * xi / p
        return xi - k * co * n / (co + n + other) ** 2

    low, high = 0.0, s / p  # xi = s: open > 0; xi = 0: open <= 0
    for _ in range(200):
        mid = 0.5 * (low + high)
        low, high = (mid, high) if open_row(mid) > 0 else (low, mid)
    return 0.5 * (low + high)


def solved(s, p, k_ref, hint):
    case = {"feed": {"CO": 1.0, "H2O": s, "CO2": 0.0, "H2": 0.0}, "T_in": T, "P": P, "V_m3": V}
    law = {"r1": rate(k_ref, T_REF, E_A, {"CO": 1, "H2O": 1})}
    made = with_a_recycle(tank(case, law, driving="partial_pressure", temperature=T), 1.0 - p, T)
    (tear,) = (c for c in made["connections"] if "initialization_hint" in c)
    for name, value in hint.items():
        tear["initialization_hint"][f"S4@fluid~n[{name}]"] = quantity("molar_flow", "mol/s", value)
    found = run(made)
    state = found.state()
    steps = [a.iterations for a in found.result.attempts]
    limits = sorted({i.kind for i in found.certificate.limitations})
    return (
        found,
        {c: state[f"S4@fluid~n[{c}]"] for c in SHIFT},
        state["S@fluid~n[H2O]"],
        steps,
        limits,
    )


def line(what, s, p, k_ref, hint):
    try:
        found, recycle, n, steps, limits = solved(s, p, k_ref, hint)
    except Exception as error:  # noqa: BLE001
        print(f"{what}: RAISED {type(error).__name__}: {str(error)[:120]}", flush=True)
        return None, 0.0
    true = answer(s, p, k_ref)
    word = found.certificate.verification_status
    print(
        f"{what}: {found.result.outcome}/{word} steps {steps} start {found.start_source}, H2O in "
        f"the loop {n:.6e}, by hand {true:.6e}, off {n - true:+.2e} mol/s "
        f"({(n - true) / true if true else 0.0:+.1%}); "
        f"limitations {limits}",
        flush=True,
    )
    return recycle, (abs(n - true) if word == "VERIFIED" else 0.0)


def opening():
    for p in (1e-3, 1e-4):
        for s in (9e-10, 1.1e-9, 5e-9):
            made = reactors.converted(s, 0.0, 1.0 - p)
            (tear,) = (c for c in made["connections"] if "initialization_hint" in c)
            for name, fed in (("CO", 1.0), ("H2O", 0.0), ("CO2", 0.05), ("H2", 0.05)):
                tear["initialization_hint"][f"S4@fluid~n[{name}]"] = quantity(
                    "molar_flow", "mol/s", fed * (1 - p) / p
                )
            found = run(made)
            n, problem = found.state()["S@fluid~n[H2O]"], found.problem
            row = max(v for k, v in problem.declared_tolerance.items() if "H2O" in k)
            print(
                f"opening, purge {p:g}, feed H2O {s:g}: {found.result.outcome}/"
                f"{found.certificate.verification_status} steps "
                f"{[a.iterations for a in found.result.attempts]}, H2O in the loop {n:.4g}, right "
                f"{s / p:.4g} mol/s, largest row tolerance of H2O {row:g}, limitations "
                f"{sorted({i.kind for i in found.certificate.limitations})}",
                flush=True,
            )


def main():
    if sys.argv[1] == "opening":
        return opening()
    if sys.argv[1] == "reuse":
        for p in (1e-3, 1e-4):
            for s0, more in ((0.0, 9e-10), (1e-9, 9e-10), (1e-6, 9e-10)):
                hint = {"CO": (1 - p) / p, "H2O": s0 * (1 - p) / p, "CO2": 0.0, "H2": 0.0}
                base, _ = line(f"purge {p:g}, feed H2O {s0:g}", s0, p, 1e-12, hint)
                if base:
                    line(
                        f"  the same with {more:g} more, hint = that result",
                        s0 + more,
                        p,
                        1e-12,
                        base,
                    )
        return
    rng, runs, off = random.Random(int(sys.argv[2])), int(sys.argv[3]), []
    for _ in range(runs):
        p, s = rng.choice((1e-3, 1e-4)), 10 ** rng.uniform(-9, -7)
        k_ref, factor = 10 ** rng.uniform(1, 4), 10 ** rng.uniform(-0.7, 1.5)
        if "low" in sys.argv:
            k_ref, factor = 10 ** rng.uniform(1, 2.3), rng.uniform(0.2, 0.6)
        water = rng.uniform(0, 3) * answer(s, p, k_ref)
        hint = {"CO": factor * (1 - p) / p, "H2O": water, "CO2": 0.0, "H2": 0.0}
        what = f"purge {p:g}, feed H2O {s:.3g}, k {k_ref:.3g}, CO hint x {factor:.2f}"
        _, wrong = line(what, s, p, k_ref, hint)
        off.append((wrong, what))
    off.sort(reverse=True)
    print(
        json.dumps(
            {
                "runs": runs,
                "VERIFIED and off by more than 3.1e-8": sum(w > 3.1e-8 for w, _ in off),
                "worst": off[:3],
            }
        )
    )


main()
