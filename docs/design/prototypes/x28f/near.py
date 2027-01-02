"""X28F-WO4: the BUILT route by duty, near the bubble point and elsewhere, no patch of it.

    PYTHONPATH=src python docs/design/prototypes/x28f/near.py <duties in W>

One line per duty: the digest of `ledger.py`, the end, the vapour, the iterations of each attempt,
the notices, the limitation `near_threshold` with its value, and the seconds of the process.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(Path(__file__).parent), str(ROOT / "tests" / "f6")]

import probe_cold_recycle as probe  # noqa: E402
from ledger import line_of  # noqa: E402

from openflowsheet.application import v2_compiled_run as v2  # noqa: E402


def told(duty: float) -> str:
    document, store = probe.document(duty), probe.doc.stack({})
    began = time.process_time()
    try:
        run = v2.run_v2_compiled(document, store, probe.F6_COMPILED_V1)
    except v2.V2RunRefusedError as refused:
        return f"refused {refused} {time.process_time() - began:.1f} s"
    took, line, state = time.process_time() - began, line_of(run), run.state()
    vapour = sum(state[f"v@mixed~n[{c}]"] for c in probe.FEED)
    near = [
        (item.detail["check"], item.detail["value"], item.detail["threshold"])
        for item in run.certificate.limitations
        if item.kind == "near_threshold"
    ]
    return (
        f"{line['digest']} {line['outcome']}/{line['status']} v {vapour!r} {line['iterations']} "
        f"{line['notices']} near {near} {took:.1f} s"
    )


if __name__ == "__main__":
    for word in sys.argv[1:]:
        print(f"{word} W: {told(float(word))}", flush=True)
