"""The cold route on a `std.*` flash with a recycle, Peng-Robinson, by duty (X28F-COLD; the three
faults X28-F1 to F3, `docs/X28F_DECISIONS.md`).

feed (VC, EDC) -> mixer -> flash(duty Q) -> vapour product; liquid -> splitter -> recycle + product.
Only the public entry `run_v2_compiled` is used. One JSON line per duty (W):

    PYTHONPATH=src python tests/f6/probe_cold_recycle.py 375000 450000 900000 35554.664
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any

sys.path[:0] = [str(Path(__file__).resolve().parents[2] / "scripts")]

import f6_scaling as doc  # noqa: E402

from openflowsheet.application.v2_compiled_run import run_v2_compiled  # noqa: E402
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1  # noqa: E402

FEED = {"VC": 5.0, "EDC": 5.0}
T_FEED, P_FEED, SPLIT = 300.0, 5.0e5, 0.5


def document(duty: float, recycle: float = 5.0) -> dict[str, Any]:
    """The flowsheet at `duty` (W), its tear's hint holding `recycle` mol/s of each component."""
    components = doc.FEEDS
    doc.FEEDS = {c: ("w3", n, n) for c, n in FEED.items()}  # the builders' component list
    try:
        return _document(duty, recycle)
    finally:
        doc.FEEDS = components


def _document(duty: float, recycle: float) -> dict[str, Any]:
    feed, amounts = doc._feed("gas", "f", T_FEED, P_FEED, FEED)
    fraction = {"split_fraction": doc._quantity("dimensionless", "1", SPLIT)}
    level = {"pressure_drop": doc._quantity("pressure", "Pa", 0.0)}
    units = [
        feed,
        doc._instance("mix", "std.mixer", "mixer", {}),
        doc._instance("drum", "std.flash", "flash", level),
        doc._instance("split", "std.splitter", "splitter", fraction),
        doc._instance("top", "std.sink", "product_sink", {}),
        doc._instance("bottom", "std.sink", "product_sink", {}),
    ]
    hint = {f"r@mixed~n[{c}]": doc._quantity("molar_flow", "mol/s", recycle, "free") for c in FEED}
    hint["r~T"] = doc._quantity("temperature", "K", T_FEED, "free")
    hint["r~P"] = doc._quantity("pressure", "Pa", P_FEED, "free")
    tear = doc._connection("r", ("split", "outlet"), ("mix", "inlet"))
    links = [
        doc._connection("f", ("gas", "outlet"), ("mix", "inlet")),
        doc._connection("m", ("mix", "outlet"), ("drum", "inlet")),
        doc._connection("v", ("drum", "vapor"), ("top", "inlet")),
        doc._connection("l", ("drum", "liquid"), ("split", "inlet")),
        {**tear, "initialization_hint": hint},
        doc._connection("b", ("split", "outlet"), ("bottom", "inlet")),
    ]
    duty_row = doc._specification("duty", "drum~Q[duty]", "heat_rate", "W", duty)
    return doc._revision("x28-proto", units, links, [*amounts, duty_row])


def cold(duty: float, recycle: float = 5.0) -> dict[str, Any]:
    """The outcome of one cold run, or the exception the entry lets through."""
    began = time.process_time()
    try:
        run = run_v2_compiled(document(duty, recycle), doc.stack({}), F6_COMPILED_V1)
    except Exception as error:  # noqa: BLE001 - what the entry raises is the observation
        return {"duty": duty, "raised": type(error).__name__, "message": str(error)}
    state = run.state()
    return {
        "duty": duty,
        "outcome": run.result.outcome,
        "message": run.result.message,
        "certificate": run.certificate.verification_status,
        "vapour": sum(state[f"v@mixed~n[{c}]"] for c in FEED),
        "notices": [n.code for n in run.notices],
        "seconds": round(time.process_time() - began, 2),
    }


if __name__ == "__main__":
    for word in sys.argv[1:]:
        print(json.dumps(cold(float(word))), flush=True)
