"""X28F-DC2, point 1: does (g) accept a state whose liquid left and whose recycle is 0?

    PYTHONPATH=src:.:scripts:tests python docs/design/prototypes/x28f/check/left_phase.py <W> ...

The cold-recycle drum by the last start alone. In these runs the last step is not held, so the rule
as written judges nothing; here my own (g) judges every state after the first held step (`since` of
`last_loops.py`), which is stricter. Prints the end, the flows that leave and the judgements.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]

import last  # noqa: E402
import last_loops as loops  # noqa: E402
import second  # noqa: E402

from openflowsheet.application import v2_compiled_run as v2  # noqa: E402

probe, loops.tolerance = second.probe, last.by_id
for word in sys.argv[1:]:
    loops.WISH.clear()
    v2._phase_report = second.REPORT
    try:
        with loops.mine("since"), second.narrowed():
            found = v2.run_v2_compiled(
                probe.document(float(word)), probe.doc.stack({}), probe.F6_COMPILED_V1
            )
        state = found.state()
        v, r = (sum(x for k, x in state.items() if k.startswith(f"{s}@mixed~n[")) for s in "vr")
        end = (
            f"{found.result.outcome}/{found.certificate.verification_status} v {v!r} recycle {r!r}"
        )
    except Exception as error:  # noqa: BLE001
        end = f"RAISED {type(error).__name__}: {str(error)[:100]}"
    print(f"{word} W: {end}; judged {len(loops.WISH)}, refused {last.SEEN['again']}", flush=True)
