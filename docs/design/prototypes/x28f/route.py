"""X28F-BOUND, cause 1: more starts after the ones of today, a patch on the v2 route from outside.

    python docs/design/prototypes/x28f/route.py <starts> <duties in W> [--split 0.5] [--hot]

`<starts>`: `today`, or letters tried in order after every start of today failed: `e` the start from
empty tears for any flowsheet with a tear (today only with a `std.cstr`), `h` the first start's
state again, with the hold rule (`hold.py`) and the routing of the held set (`held_set.py`), when
the first solve ended `BOUND_BLOCKED`. `--mixed`: the tear is the drum's inlet, not the recycle.
`--hot`: the vapour comes back instead of the liquid, the feed is gas (450 K) and the duty negative.
"""

from __future__ import annotations

import argparse
import sys
import time
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(Path(__file__).parent), str(ROOT / "tests" / "f6")]

import probe_cold_recycle as probe  # noqa: E402
from held_set import held_set  # noqa: E402
from hold import held  # noqa: E402

from openflowsheet.application import v2_compiled_run as route  # noqa: E402
from openflowsheet.application import v2_repropagation as later  # noqa: E402

TODAY = route.repropagated
#: How the last run ended: the starts tried, in order, with the outcome of each.
LOG: list[str] = []


@contextmanager
def more_starts(letters: str, rule="hold"):
    def repropagated(first, composed, start, solved, refilled=None):
        x0, result, discarded = first
        LOG[:] = [f"1:{result.outcome}"]
        found = TODAY(first, composed, start, _told(solved, "today"), refilled)
        if found is not None or result.outcome not in later.RETRY or letters == "today":
            return found
        for letter in letters:
            if letter == "e":
                if not discarded or refilled is not None:
                    continue
                tried = later._Later(composed, _told(solved, "e"), result, {x0.tobytes()})
                found = tried.tried(route._refilled, later.emptied(discarded))
            else:
                if result.outcome != "BOUND_BLOCKED":
                    continue
                tried = later._Later(composed, _told(solved, "h"), result, set())
                with held(rule), held_set():
                    found = tried.tried(lambda problem, tears: x0.copy(), {})
            if found is not None:
                return found
        return None

    def _told(solved, name):
        def told(problem, x):
            try:
                got = solved(problem, x)
            except Exception as error:
                LOG.append(f"{name}:{type(error).__name__}")
                raise
            LOG.append(f"{name}:{got.outcome}")
            return got

        return told

    route.repropagated = repropagated
    try:
        yield LOG
    finally:
        route.repropagated = TODAY


def turned(document: dict) -> dict:
    """The drum's two outlets changed round: the vapour is split and comes back."""
    for link in document["connections"]:
        if link["from"]["instance"] == "drum":
            other = {"vapor": "liquid", "liquid": "vapor"}
            link["from"]["port"] = other[link["from"]["port"]]
    return document


def torn_at_the_mixer(document: dict) -> dict:
    """The same hint on the mixed inlet of the drum (stream `m`) instead of the recycle."""
    by_name = {c["id"]: c for c in document["connections"]}
    hint = by_name["r"].pop("initialization_hint")
    by_name["m"]["initialization_hint"] = {k.replace("r", "m", 1): v for k, v in hint.items()}
    return document


def main() -> None:
    ask = argparse.ArgumentParser()
    ask.add_argument("starts")
    ask.add_argument("duty", type=float, nargs="+")
    ask.add_argument("--split", type=float, default=0.5)
    ask.add_argument("--recycle", type=float, default=5.0)
    ask.add_argument("--hot", action="store_true")
    ask.add_argument("--mixed", action="store_true", help="the tear is the drum's inlet")
    ask.add_argument("--rule", default="hold")
    o = ask.parse_args()
    probe.SPLIT = o.split
    if o.hot:
        probe.T_FEED = 450.0
    for duty in o.duty:
        document = probe.document(duty, o.recycle)
        document = turned(document) if o.hot else document
        document = torn_at_the_mixer(document) if o.mixed else document
        began = time.process_time()
        with more_starts(o.starts, o.rule):
            try:
                run = route.run_v2_compiled(document, probe.doc.stack({}), probe.F6_COMPILED_V1)
                state = run.state()
                end = f"{run.result.outcome}/{run.certificate.verification_status}"
                end += f" product {sum(state[f'v@mixed~n[{c}]'] for c in probe.FEED):.6g}"
            except Exception as error:  # noqa: BLE001
                end = f"RAISED {type(error).__name__}: {str(error)[:120]}"
        took = time.process_time() - began
        where = f"{'hot ' * o.hot}{'tear m ' * o.mixed}split {o.split:g} duty {duty:g}"
        print(f"{where} [{o.starts}] {end} | {' '.join(LOG)} | {took:.1f} s", flush=True)


if __name__ == "__main__":
    main()
