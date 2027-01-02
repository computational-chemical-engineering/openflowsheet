"""X28F-BOUND, the no-op shown: a pytest plugin that writes one line per run of the v2 route.

    X28F_STARTS=today|eh X28F_LEDGER=<file> PYTHONPATH=src:.:scripts:docs/design/prototypes/x28f \
        pytest -p ledger <tests>

    python docs/design/prototypes/x28f/ledger.py <file of today> <file of eh>

With `eh` every run has the starts of `route.py` after the ones of today. The second form compares:
a run that converged today must have the same bytes (state, attempts with their iterations,
counters, certificate); a run that failed today is listed when it ends otherwise.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

import numpy as np


def line_of(run) -> dict:
    result = run.result
    certificate = json.dumps(run.certificate.as_document(), sort_keys=True, default=str)
    attempts = [(a.render(), a.iterations, a.core_outcome) for a in result.attempts]
    held = repr((attempts, result.counters, sorted(result.flags.items()), result.message))
    body = np.asarray(result.x, dtype=np.float64).tobytes() + held.encode()
    return {
        "outcome": result.outcome,
        "status": run.certificate.verification_status,
        "notices": [n.code for n in run.notices],
        "iterations": [a.iterations for a in result.attempts],
        "digest": hashlib.sha256(body + certificate.encode()).hexdigest()[:16],
    }


def install() -> None:
    from route import LOG, more_starts, route

    real, letters = route.run_v2_compiled, os.environ.get("X28F_STARTS", "today")
    target = Path(os.environ["X28F_LEDGER"])
    count: dict[str, int] = {}

    def run_v2_compiled(*args, **more):
        test = os.environ.get("PYTEST_CURRENT_TEST", "import").split(" (")[0]
        count[test] = count.get(test, 0) + 1
        found = {"test": test, "run": count[test]}
        LOG.clear()
        try:
            if letters == "today" or route.repropagated is not today:
                run = real(*args, **more)
            else:
                with more_starts(letters):
                    run = real(*args, **more)
            found |= line_of(run)
            return run
        except Exception as error:
            found |= {"outcome": "RAISED", "digest": f"{type(error).__name__}: {error}"[:200]}
            raise
        finally:
            with target.open("a") as out:
                print(json.dumps(found | {"starts": " ".join(LOG)}), file=out)

    today = route.repropagated
    route.run_v2_compiled = run_v2_compiled


def compare(before: str, after: str) -> None:
    old, new = (
        {(r["test"], r["run"]): r for r in map(json.loads, Path(p).read_text().splitlines())}
        for p in (before, after)
    )
    one = old.keys() ^ new.keys()
    print(f"{len(one)} runs in one file only (a time limit), not compared")
    old = {k: r for k, r in old.items() if k in new}
    good = [k for k, r in old.items() if r["outcome"] == "CONVERGED"]
    moved = [k for k in good if new[k]["digest"] != old[k]["digest"]]
    failed = [k for k, r in old.items() if r["outcome"] != "CONVERGED"]
    print(f"{len(old)} runs; converged today {len(good)}, of these moved {len(moved)}")
    for key in moved:
        print("  MOVED", key, old[key], new[key])
    for code in ("empty_start_used", "last_start_used"):
        told = [(k, r["outcome"]) for k, r in new.items() if code in r.get("notices", ())]
        print(f"{len(told)} runs with the notice {code}:", *told, sep="\n  ")
    print(f"failed today {len(failed)}; the other end:")
    for key in failed:
        a, b = old[key], new[key]
        if (a["outcome"], a["digest"]) != (b["outcome"], b["digest"]):
            print(f"  {key[0]} {key[1]}: {a['outcome']} -> {b['outcome']}/{b.get('status')}")
        elif b.get("starts", "").count(":") > 1:
            print(f"  {key[0]} {key[1]}: {a['outcome']}, the same bytes; starts {b['starts']}")


if __name__ == "__main__":
    compare(*sys.argv[1:3])
elif "X28F_LEDGER" in os.environ:
    install()
