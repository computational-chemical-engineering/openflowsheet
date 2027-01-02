"""X28F-DC, claim 5: what closes the run when the held set's routing stands, and who sees it.

    PYTHONPATH=src:.:scripts:tests python docs/design/prototypes/x28f/check/held_phase.py <W ...>

The refused duties of cause 3 under the author's patch. Prints the closure's tm of the held set, the
set the flash finds at the accepted state, the near-threshold flags and the grade with its reasons.
"""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from held_set import held, held_set, probe, route  # noqa: E402


def main():
    for word in sys.argv[1:]:
        with held("hold"), held_set():
            made = probe.document(float(word))
            run = route.run_v2_compiled(made, probe.doc.stack({}), probe.F6_COMPILED_V1)
        problem, x = run.problem, np.asarray(run.result.x)
        point = "drum#drum"
        found = problem.model.discover(point, problem.point_inputs(point, x))
        inside = problem.model.evaluate(point, problem.point_inputs(point, x))
        closure = {p: (r.tm_min, r.witness, r.near_threshold) for p, r in run.result.closure}
        document = run.certificate.as_document()
        odd = [
            (c.id, c.result, getattr(c, "near_threshold", None))
            for c in run.certificate.checks
            if c.result not in ("pass", "not_applicable") or getattr(c, "near_threshold", None)
        ]
        print(f"{word} W: {run.result.outcome}/{run.certificate.verification_status}")
        print(
            "  held",
            problem.model.signature(point),
            "the flash finds",
            [p.phase.render() for p in found.phases],
            "closure",
            closure.get(point),
        )
        print("  amounts of the slots", [f"{sum(a):.3g}" for a in inside.phase_amounts])
        print("  flags", run.result.near_threshold, "odd checks", odd)
        print(
            "  ",
            {k: v for k, v in document.items() if "status" in k or "reason" in k or "limit" in k},
        )


main()
