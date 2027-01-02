"""X28F-BOUND, cause 3: a solve refused at its re-seed is repeated with the routing of the held set.

    python docs/design/prototypes/x28f/held_set.py <none|rule> <duties in W>

`rule`: where today's run is refused `reactivation_seed_unavailable`, the same start is solved once
more; in that solve `V2Problem.phase_routing` keeps the open assignment wherever its flash finds
another phase set than the point holds. The hold rule (`hold.py`) is on as well, as in the note.
This is the rule of the note's Revision 1; `second.py` has the narrower one of Revision 2.
"""

from __future__ import annotations

import sys
import time
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(Path(__file__).parent), str(ROOT / "tests" / "f6")]

import probe_cold_recycle as probe  # noqa: E402
from hold import held  # noqa: E402

from openflowsheet.application import v2_compiled_run as route  # noqa: E402

ROUTING = route.V2Problem.phase_routing
SEEN = {"asked": 0, "kept": 0}


@contextmanager
def held_set():
    SEEN.update(asked=0, kept=0)

    def phase_routing(self, instance, x):
        routed = ROUTING(self, instance, x)
        SEEN["asked"] += 1
        point = self.compiled.routed[instance].point
        opened = self._assignments.get(instance)
        set_at_x = {
            p.phase.render() for p in self.model.discover(point, self.point_inputs(point, x)).phases
        }
        holds = set(self.model.signature(point) or ())
        if opened is None or set_at_x == holds or set(opened.order) != holds:
            return routed
        SEEN["kept"] += 1
        return replace(routed, assignment=opened)

    route.V2Problem.phase_routing = phase_routing
    try:
        yield SEEN
    finally:
        route.V2Problem.phase_routing = ROUTING


def told(run, began):
    state = run.state()
    v = sum(state[f"v@mixed~n[{c}]"] for c in probe.FEED)
    bad = [
        (c.id, c.result)
        for c in run.certificate.checks
        if c.result not in ("pass", "not_applicable")
    ]
    path = [f"{a.core_outcome}({a.iterations}) {a.cause}" for a in run.result.attempts]
    return (
        f"{run.result.outcome}/{run.certificate.verification_status} v={v:.3e} "
        f"{time.process_time() - began:.1f} s checks {bad[:6]} | {' ; '.join(path)}"
    )


def main() -> None:
    for word in sys.argv[2:]:
        document, began = probe.document(float(word)), time.process_time()
        store = probe.doc.stack({})
        try:
            end = told(route.run_v2_compiled(document, store, probe.F6_COMPILED_V1), began)
        except route.V2RunRefusedError as refused:
            end = f"refused {str(refused)[:90]}"
            if sys.argv[1] == "rule" and "reactivation_seed_unavailable" in str(refused):
                with held("hold"), held_set():
                    run = route.run_v2_compiled(document, store, probe.F6_COMPILED_V1)
                end += f" -> {told(run, began)} {SEEN}"
        print(f"{word} [{sys.argv[1]}] {end}", flush=True)


if __name__ == "__main__":
    main()
