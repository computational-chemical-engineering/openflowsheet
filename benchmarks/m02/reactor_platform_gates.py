"""The gates E1, E2 and R1 to R4 of `docs/design/X07b-c1-windows.md` section 5, computed from one
platform's record of `reactor_platform.py`. Nothing here runs the reactor.

The stored Linux x86-64 records are the reference: G10v3's for the eight points of
`g10_adapter_halves.py` and X09's (`run1`) for the two continuation points. A gate that has no
number is `met: null`, never met. The record stays `judged: false`: the verdict on a platform is
the design lane's, from these numbers.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Final

from openflowsheet.adapters import variants

REPO: Final = Path(__file__).resolve().parents[2]
G10V3: Final = REPO / "benchmarks" / "m02" / "g10-adapter-halves-v3.json"
REACTOR_BOX: Final = REPO / "benchmarks" / "x09" / "reactor-box.json"
VARIANT_ID: Final = "pymrm-6089593-g2-nz800-s123-v4"

HANDSHAKES: Final = 20
HANDSHAKE_S: Final = 60.0
ELEMENT_BOUND: Final = 1e-7
EPS_P: Final = 1e-3
REL_BOUND: Final = 1e-6

NOMINAL: Final = "direct nominal"
BACKFLOW: Final = "direct backflow [0,0,0,1,0]"
REPEATS: Final = ("boundary bypass repeat 1", "boundary bypass repeat 2")
#: The continuation points' labels, each with its inlet's key in X09's record.
CONTINUATION: Final = {"boundary i28": "i28", "boundary i14": "i14"}
STAGES: Final = ("S1", "S2", "S3")
HASHES: Final = ("export_tree", "database", "licence", "lock")

Document = Mapping[str, Any]


def _load(path: Path) -> dict[str, Any]:
    document: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return document


def reference_hashes() -> dict[str, str]:
    """The four hashes of design section 2: G10v3's environment and the variant's pins."""
    environment = _load(G10V3)["environment"]
    evaluation = variants.registered_variant(VARIANT_ID).evaluation
    return {
        "export_tree": environment["export_tree_sha256"],
        "database": environment["merged_database_sha256"],
        "licence": evaluation["reactor"]["licence_notice_sha256"],
        "lock": evaluation["environment"]["lock_sha256"],
    }


def reference_points() -> dict[str, dict[str, Any]]:
    """The ten points' stored answers by label: the tube outlet and, for the continuation points,
    the path."""
    points = {
        run["label"]: {"tube_outlet": run["tube_outlet"], "continuation": None}
        for run in _load(G10V3)["runs"]
    }
    stored = _load(REACTOR_BOX)["results"]["run1"]
    for label, key in CONTINUATION.items():
        names = ("tube_outlet", "continuation")
        points[label] = {name: stored[key][name] for name in names}
    return points


def outlet_hex(outlet: Document | None) -> list[str | None] | None:
    """Every number of a tube outlet as its float hex, the flows first."""
    if outlet is None:
        return None
    values = [*outlet["flows"], *(outlet[name] for name in sorted(outlet) if name != "flows")]
    return [None if value is None else float(value).hex() for value in values]


def relative(outlet: Document | None, stored: Document) -> float | None:
    """The largest relative difference from the stored record over the five flows and T_out."""
    if outlet is None:
        return None
    pairs = [*zip(outlet["flows"], stored["flows"], strict=True)]
    pairs.append((outlet["temperature"], stored["temperature"]))
    return float(max(abs(a - b) / abs(b) for a, b in pairs))


def _met(values: list[bool | None]) -> bool | None:
    """All of them: false if one is false, null if none is and one was not measured."""
    if any(value is False for value in values):
        return False
    return None if None in values or not values else True


def _within(value: float | None, bound: float) -> bool | None:
    return None if value is None else abs(value) <= bound


def accepted(point: Document) -> bool | None:
    """M01.A41: the solve ended with an outlet, S1 to S3 were accepted and the boundary, where the
    point goes through it, says `ok`."""
    if "status" not in point:
        return None
    stages = point.get("stages_accepted") or {}
    return (
        point["status"] == "completed"
        and point.get("stage") is None
        and all(stages.get(name) is True for name in STAGES)
        and point.get("envelope_status", "ok") == "ok"
    )


def _e1(record: Document) -> dict[str, Any]:
    build = record.get("build", {})
    measured = build.get("hashes") or {}
    wanted = reference_hashes()
    equal = {
        name: measured[name] == wanted[name] if measured.get(name) else None for name in HASHES
    }
    exits = {
        "env build": build.get("exit"),
        "env verify before": record.get("verify-before", {}).get("exit"),
        "env verify after": record.get("verify-after", {}).get("exit"),
    }
    zero = [None if status is None else status == 0 for status in exits.values()]
    return {"met": _met([*zero, *equal.values()]), "exits": exits, "hashes_equal": equal}


def _e2(record: Document) -> dict[str, Any]:
    runs = record.get("handshakes", {}).get("runs", [])
    good = [run for run in runs if run["status"] == "completed"]
    prints = sorted({run["fingerprint_sha256"] for run in good})
    slowest = max((run["wall_s"] for run in runs if run["wall_s"] is not None), default=None)
    complete = None if not runs else len(good) == HANDSHAKES
    one_print = None if not good else len(prints) == 1
    return {
        "met": _met([complete, one_print, _within(slowest, HANDSHAKE_S)]),
        "answered": len(good),
        "of": HANDSHAKES,
        "fingerprints": prints,
        "slowest_s": slowest,
        "bound_s": HANDSHAKE_S,
    }


def _r1(points: Document, labels: list[str]) -> dict[str, Any]:
    taken = {label: accepted(points.get(label, {})) for label in labels}
    defects = {label: points.get(label, {}).get("element_defect_max") for label in labels}
    drops = {label: points.get(label, {}).get("dP_over_P") for label in labels}
    nominal, switched = (points.get(name, {}).get("outlet_hex") for name in (NOMINAL, BACKFLOW))
    inert = None if nominal is None or switched is None else nominal == switched
    bounds = [_within(value, ELEMENT_BOUND) for value in defects.values()]
    bounds += [_within(value, EPS_P) for value in drops.values()]
    return {
        "met": _met([*taken.values(), *bounds, inert]),
        "accepted": taken,
        "element_defect_max": _largest(defects),
        "dP_over_P_max": _largest(drops),
        "backflow_switch_changes_no_bit": inert,
    }


def _largest(values: Document) -> float | None:
    return max((abs(value) for value in values.values() if value is not None), default=None)


def _r2(points: Document) -> dict[str, Any]:
    first, second = (points.get(label, {}) for label in REPEATS)
    bits = [first.get("outlet_hex"), second.get("outlet_hex")]
    equal = None if None in bits else bits[0] == bits[1]
    against = [run.get("repeat_bitwise_equal") for run in (first, second)]
    return {"met": _met([equal, *against]), "equal": equal, "equal_to_the_cached_run": against}


def _r3(points: Document, stored: Document) -> dict[str, Any]:
    differences = {
        label: relative(points.get(label, {}).get("tube_outlet"), stored[label]["tube_outlet"])
        for label in stored
    }
    return {
        "met": _met([_within(value, REL_BOUND) for value in differences.values()]),
        "max_rel_diff": _largest(differences),
        "bound": REL_BOUND,
        "per_point": differences,
        "bitwise_equal": {
            label: None
            if differences[label] is None
            else points[label]["outlet_hex"] == outlet_hex(stored[label]["tube_outlet"])
            for label in stored
        },
    }


def _r4(points: Document, stored: Document) -> dict[str, Any]:
    per: dict[str, Any] = {}
    for label in CONTINUATION:
        point = points.get(label, {})
        status, path = point.get("envelope_status"), point.get("continuation")
        same = None if path is None else path == stored[label]["continuation"]
        per[label] = {
            "ok": None if status is None else status == "ok",
            "same_path": same,
            "continuation": path,
        }
    return {
        "met": _met([entry[name] for entry in per.values() for name in ("ok", "same_path")]),
        "per_point": per,
    }


def gates(record: Document) -> dict[str, Any]:
    """Every gate's numbers and whether they are within its criterion."""
    stored = reference_points()
    points = record.get("points", {}).get("runs", {})
    return {
        "E1": _e1(record),
        "E2": _e2(record),
        "R1": _r1(points, list(stored)),
        "R2": _r2(points),
        "R3": _r3(points, stored),
        "R4": _r4(points, stored),
    }
