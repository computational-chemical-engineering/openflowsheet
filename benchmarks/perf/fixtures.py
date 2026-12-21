"""LINE07 PERF-1: the P0 fixtures as change sets (`docs/derivations/PERF-plan.md` §3.1, amended by
§0.1 A1-A2), the change specifications c1 and c2 (A3), and the digests `protocol.json` pins.

Every fixture that runs through the public route is a change set committed to an empty project by
`api commit_change` (or `LocalApplication.commit_change`, which it dispatches); the runner
(`benchmarks/perf/run.py`) checks before sampling that each builder still gives the change set
whose digest `protocol.json` records. Pure: no solve, no store; `python benchmarks/perf/fixtures.py`
prints the digests `protocol.json` pins.
"""

from __future__ import annotations

import copy
import hashlib
import json
import math
import struct
import sys
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any, Final

ROOT: Final = Path(__file__).resolve().parents[2]
SYN001: Final = ROOT / "benchmarks/syn001/cases"
#: S1's sizes (PERF-plan §3.1: FB-04's unit terms duplicated U times).
S1_SIZES: Final = (10, 20, 40, 70, 100)
#: X2's method (CF-3 on the public route: `scripts/coverage_matrix.py`'s std.heater case on
#: FB-04's water method; DECISION PERF-1-2).
X2_METHOD: Final = "composed.iapws95-v1"

Document = dict[str, Any]


def _json(path: Path) -> Document:
    document: Document = json.loads(path.read_text(encoding="utf-8"))
    return document


def _set_edits(document: Mapping[str, Any], key: str) -> Document:
    """`document` as one change set on an empty project: one `set` per top-level key (as
    `scripts/t07_identity.py` `_commit` commits a registered revision)."""
    return {
        "edits": [
            {"operation": "set", "path": [name], "value": copy.deepcopy(value)}
            for name, value in document.items()
        ],
        "expected_revision": None,
        "idempotency_key": key,
    }


def _syn001(name: str) -> Callable[[], Document]:
    def build() -> Document:
        import yaml

        document: Document = yaml.safe_load((SYN001 / f"{name}.yaml").read_text("utf-8"))
        return _set_edits(document, f"perf-{name}")

    return build


def _committed(path: str) -> Callable[[], Document]:
    return lambda: _json(ROOT / path)


def x2_change_set() -> Document:
    """CF-3 (A2): `std.heater` with a dormant feed (every amount 0 mol/s) and its nonzero coverage
    duty, on FB-04's header, as `scripts/coverage_matrix.py` `case_revision` builds the heater's
    coverage case; expected `SPECIFICATION_CONFLICT` with `zero_flow_conflict(unit.htr_energy)`."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import coverage_matrix as cm  # type: ignore[import-not-found,import-untyped,unused-ignore]

    from openflowsheet.registry import default_registry

    registry = default_registry()
    unit = registry.resolve("unit_model", "std.heater")
    method = registry.resolve("property_method", X2_METHOD)
    document = cm.case_revision(unit, method, cm.load_bases()[X2_METHOD])
    for specification in document["specifications"]:
        if specification["kind"] == "molar_flow":
            specification["value"] = 0.0
    document["revision_id"] = "perf-x2-cf3"
    return _set_edits(document, "perf-x2-cf3")


def s1_change_set(units: int) -> Document:
    """S1 (codex §1.4): FB-04 (`benchmarks/f5/fb04/revision.json`) duplicated `units` times in one
    revision: instances `feed_k`, `turbine_k`, `sink_k`, connections `S1_k`, `S2_k` and the feed
    amount `n_feed_k`, k = 1..units; every other member as FB-04's."""
    base = _json(ROOT / "benchmarks/f5/fb04/revision.json")
    document = copy.deepcopy(base)
    instances, connections, specifications = [], [], []
    for k in range(1, units + 1):
        for instance in base["instances"]:
            instances.append({**copy.deepcopy(instance), "id": f"{instance['id']}_{k}"})
        for connection in base["connections"]:
            copied = copy.deepcopy(connection)
            copied["id"] = f"{connection['id']}_{k}"
            copied["from"]["instance"] = f"{connection['from']['instance']}_{k}"
            copied["to"]["instance"] = f"{connection['to']['instance']}_{k}"
            connections.append(copied)
        for specification in base["specifications"]:
            copied = copy.deepcopy(specification)
            copied["id"] = f"{specification['id']}_{k}"
            connection, rest = copied["target"]["variable"].split("@", 1)
            copied["target"]["variable"] = f"{connection}_{k}@{rest}"
            specifications.append(copied)
    document.update(
        revision_id=f"perf-s1-u{units}",
        instances=instances,
        connections=connections,
        specifications=specifications,
    )
    return _set_edits(document, f"perf-s1-u{units}")


#: Fixture id -> its change set on an empty project (PERF-plan §3.1 as amended).
BUILDERS: Final[dict[str, Callable[[], Document]]] = {
    "F1": _committed("benchmarks/f5/fb04/changeset.json"),
    "F2": _committed("examples/rankine-cycle.changeset.json"),
    "F3": _syn001("SYN-001-nominal"),
    "F4": _syn001("SYN-001-A02-355-dew-guess-377"),
    "F5": _committed("benchmarks/x08/changeset.json"),
    "X1": _syn001("SYN-001-conflicting-heater-spec"),
    "X2": x2_change_set,
    **{f"S1-U{u}": (lambda u=u: s1_change_set(u)) for u in S1_SIZES},  # type: ignore[misc]
}


def document_of(change_set: Mapping[str, Any]) -> Document:
    """The revision document a change set of top-level `set` edits commits to an empty project."""
    return {
        edit["path"][0]: edit["value"] for edit in change_set["edits"] if len(edit["path"]) == 1
    }


def sha256_json(value: Any) -> str:
    """SHA-256 of `value` as sorted, compact JSON (the fixtures' input digest)."""
    text = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def bits(value: float) -> str:
    """The binary64 pattern of `value`, big-endian hex."""
    return struct.pack(">d", value).hex()


def first_fixed(document: Mapping[str, Any]) -> Mapping[str, Any]:
    """A3's target: the first `role: fixed` specification with a nonzero value."""
    for specification in document["specifications"]:
        value = specification.get("value")
        if specification.get("role") == "fixed" and isinstance(value, int | float) and value != 0:
            found: Mapping[str, Any] = specification
            return found
    raise ValueError("no fixed nonzero specification")


def changed_value(value: float, change: str) -> float:
    """c1 = the next double above `value`; c2 = `value` x 1.01 (PERF-plan §3.4)."""
    if change == "c1":
        return math.nextafter(float(value), math.inf)
    if change == "c2":
        return float(value) * 1.01
    raise ValueError(change)


def changed_specifications(document: Mapping[str, Any], change: str) -> list[Document]:
    """`document`'s specifications with A3's target changed by `change`."""
    target = first_fixed(document)["id"]
    out = copy.deepcopy(list(document["specifications"]))
    for specification in out:
        if specification["id"] == target:
            specification["value"] = changed_value(specification["value"], change)
    return out


def change_row(document: Mapping[str, Any], change: str) -> Document:
    """The protocol's row for `change` on `document` (A3): id, unit, kind, bits before and after."""
    target = first_fixed(document)
    before = float(target["value"])
    after = changed_value(before, change)
    return {
        "specification_id": target["id"],
        "target": target["target"],
        "kind": target["kind"],
        "unit": target["unit"],
        "value_before": before,
        "value_after": after,
        "bits_before": bits(before),
        "bits_after": bits(after),
    }


def main() -> int:
    for name, build in BUILDERS.items():
        change_set = build()
        document = document_of(change_set)
        print(name, sha256_json(change_set), len(document.get("specifications", [])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
