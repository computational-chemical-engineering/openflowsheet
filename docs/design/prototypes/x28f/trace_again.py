"""X28F-WO4: what a user can do about a wrong trace in a nearly closed loop (the note's section 11).

    PYTHONPATH=src:.:scripts:tests:tests/x13 \
        python docs/design/prototypes/x28f/trace_again.py <seed> <runs>

The tank of `check/trace_today.py` with main flows that start too low. Each run whose trace is off
by more than 3.1e-8 mol/s is solved again with its own result as the recycle's hint. `balance`: the
trace fed less what leaves and what reacts, as the result's own numbers give it.
"""

from __future__ import annotations

import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED, RUNS = map(int, sys.argv[1:3])
sys.path[:0] = [str(HERE), str(HERE / "check")]
sys.argv[1:] = ["scan", "0", "0"]  # the module's own `main` makes no run

import trace_today  # noqa: E402

rng, wrong, mended = random.Random(SEED), 0, 0
for _ in range(RUNS):
    p, s = rng.choice((1e-3, 1e-4)), 10 ** rng.uniform(-9, -7)
    k_ref, factor = 10 ** rng.uniform(1, 2.3), rng.uniform(0.2, 0.6)
    true = trace_today.answer(s, p, k_ref)
    hint = {"CO": factor * (1 - p) / p, "H2O": rng.uniform(0, 3) * true, "CO2": 0.0, "H2": 0.0}
    found, recycle, n, steps, _ = trace_today.solved(s, p, k_ref, hint)
    if abs(n - true) <= 3.1e-8:
        continue
    state = found.state()
    extent = sum(v for name, v in state.items() if "xi" in name)
    again, _, n2, steps2, _ = trace_today.solved(s, p, k_ref, recycle)
    wrong, mended = wrong + 1, mended + (abs(n2 - true) < 1e-12)
    print(
        f"purge {p:g}: off {n - true:+.1e} mol/s ({(n - true) / true:+.1%}), steps {steps}, "
        f"{found.certificate.verification_status}, balance "
        f"{s - state['S5@fluid~n[H2O]'] - extent:+.1e} | again: off {n2 - true:+.1e}, steps "
        f"{steps2}, {again.certificate.verification_status}",
        flush=True,
    )
print(f"{RUNS} runs, {wrong} off by more than 3.1e-8 mol/s; solved again, {mended} within 1e-12")
