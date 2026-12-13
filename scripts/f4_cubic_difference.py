"""F4-WO5, E-F4-1 (iii) (ADR 0063 M2 (iii)): `cubic.pr-v1` against `pr-c1-v1`, the registered
difference record `benchmarks/f4/cubic-pr-vs-pr-c1.json`.

The comparison is K04's R2 class (blueprint §8.3: equivalent numerical, within tolerances), never
bitwise: the two are independent implementations of one model (Ω_a, Ω_b, κ(1976), vdW one-fluid,
k_ij = 0 on the m01 records, m01's c_p form), differing in root finding and in the order of
every sum. The harness maps the legacy phases onto the FLUID model's roots (Amendment 2):
VAPOR is the largest real root, LIQUID the smallest; each row records the root's character Π.
The legacy h carries the formation datum (`PR-C1-ref-v1`), so its h is compared after
subtracting Σ x_i Δf h°_i (and its n-derivatives after (Δf h°_j − Σ x_k Δf h°_k)/n_tot); the
cubic's h is native (datum 0 at the ideal gas at T°).

States: the m01 records (H2, N2, NH3, Ar, CH4) at every legacy request the provider answers
`ok` on a fixed grid (VAPOR mixtures; pure NH3 LIQUID), plus F0's M6 sample state. The record
holds, per (quantity, part), the largest relative difference |a − b| / max(|b|, floor) and the
registered bound (a derivative's floor is the value's divided by T, P or n_tot). `--check`
recomputes and fails if any difference exceeds the bound or the record's frame (states, mapping,
bound, floors, rows) moves; the measured floats are R2 and judged by the bound only.
Usage: `python scripts/f4_cubic_difference.py --write | --check` (one summary line).
"""

from __future__ import annotations

import itertools
import json
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any, Final

import numpy as np

from openflowsheet.compiled import EvaluationContext
from openflowsheet.methods.cubic_pr import CubicPR, parameters_from_records
from openflowsheet.records.importers.legacy import available_records, committed_index
from openflowsheet.records.stack import LegacyStore, StoreStack
from openflowsheet.records.store import RecordStore
from openflowsheet.thermo import PropertyRequest, StreamState
from openflowsheet.thermo.pr_c1 import PrC1Provider

ROOT: Final = Path(__file__).resolve().parents[1]
RECORD: Final = ROOT / "benchmarks" / "f4" / "cubic-pr-vs-pr-c1.json"
M01: Final = "benchmarks/m01/components.yaml"
#: The registered bound on every relative difference (DECISION F4-WO5-5).
BOUND: Final = 1e-8
#: The floor of the relative measure: below it a difference is judged absolutely.
FLOOR: Final = {"h": 1.0, "Z": 1e-6, "v": 1e-9, "lnphi": 1e-6}
GRID_T: Final = (250.0, 300.0, 450.0, 600.0, 750.0)
GRID_P: Final = (1.0e5, 1.0e6, 5.0e6, 2.0e7)
MIXTURES: Final = (
    (1.0, 1.0, 1.0, 1.0, 1.0),
    (0.6, 0.2, 0.15, 0.03, 0.02),
    (0.0, 0.0, 1.0, 0.0, 0.0),
    (0.74, 0.25, 0.0, 0.01, 0.0),
)


def m01_records() -> list[tuple[str, Any]]:
    """The m01 component records as v2 records, in file order (the legacy store's)."""
    store = StoreStack(RecordStore.in_memory(), LegacyStore(available_records))
    (entry,) = [e for e in committed_index()["files"] if e["path"] == M01]
    rows = sorted(
        (r for r in entry["records"] if r["record_type"] == "component"),
        key=lambda r: r["position"],
    )
    return [(r["id"], store.record(r["sha256"])) for r in rows]


def requests() -> Iterator[tuple[str, StreamState]]:
    yield "VAPOR", StreamState((1.0, 1.0, 1.0, 1.0, 1.0), 400.0, 1.0e6)
    for t, p, n in itertools.product(GRID_T, GRID_P, MIXTURES):
        yield "VAPOR", StreamState(n, t, p)
        if n == (0.0, 0.0, 1.0, 0.0, 0.0):
            yield "LIQUID", StreamState(n, t, p)


def measure() -> dict[str, Any]:
    records = m01_records()
    cubic = CubicPR(parameters_from_records(records))
    formation = np.array([float(rec["formation"][0]["h"]["value"]) for _, rec in records])
    legacy = PrC1Provider()
    described = legacy.describe()
    context = EvaluationContext("pr-c1-v1", described.data_sha256)
    comps = described.components
    worst: dict[str, float] = {}
    rows = 0
    characters: list[float] = []
    for phase, state in requests():
        request = PropertyRequest(
            state, phase, described.properties, tuple(described.derivative_order)
        )
        result = legacy.evaluate_phase(request, context)
        if result.status != "ok":
            continue
        n = np.array([state.n])
        total = float(n.sum())
        x = n[0] / total
        values = cubic.evaluate(
            "FLUID", np.array([state.temperature]), np.array([state.pressure]), n
        )
        count = int(values.present[:, 0].sum())
        root = 0 if phase == "LIQUID" else count - 1
        characters.append(float(values.character[root, 0]))
        datum = float(x @ formation)
        fields = {
            "h": (values.h, None, datum, (formation - datum) / total),
            "v": (values.v, None, 0.0, 0.0 * formation),
        }
        for i, c in enumerate(comps):
            fields[f"lnphi_{c}"] = (values.ln_phi, i, 0.0, 0.0 * formation)
        z_value = values.v.value[root, 0] * state.pressure / (8.31446261815324 * state.temperature)
        legacy_z = result.values["Z"]
        units = {"value": 1.0, "d_T": state.temperature, "d_P": state.pressure, "d_n": total}
        _note(worst, "Z", "value", z_value, legacy_z, 1.0)
        for name, (field, index, offset, n_offset) in fields.items():
            kind = "lnphi" if name.startswith("lnphi") else name

            def pick(a: np.ndarray, r: int = root, i: int | None = index) -> Any:
                return a[r, 0] if i is None else a[r, 0, i]

            expected = result.values[name] - offset
            _note(worst, kind, "value", float(pick(field.value)), expected, 1.0)
            d = result.derivatives[name]
            _note(worst, kind, "d_T", float(pick(field.d_t)), d["T"], units["d_T"])
            _note(worst, kind, "d_P", float(pick(field.d_p)), d["P"], units["d_P"])
            for j, c in enumerate(comps):
                found = float(pick(field.d_n)[j])
                _note(worst, kind, "d_n", found, d[f"n_{c}"] - n_offset[j], units["d_n"])
        rows += 1
    return {
        "record": "openflowsheet-difference-record-v1",
        "subject": "cubic.pr-v1 vs pr-c1-v1 (ADR 0063 M2 (iii), E-F4-1 (iii))",
        "class": "R2",
        "records": M01,
        "mapping": "VAPOR -> largest real root, LIQUID -> smallest (FLUID, Amendment 2)",
        "rows": rows,
        "character_range": [min(characters), max(characters)],
        "bound_relative": BOUND,
        "floor": dict(FLOOR),
        "max_relative_difference": {key: worst[key] for key in sorted(worst)},
    }


def _note(
    worst: dict[str, float], kind: str, part: str, found: float, expected: float, unit: float
) -> None:
    """A derivative's floor is the value's over its input's scale (T, P or n_tot)."""
    scale = max(abs(expected), FLOOR[kind] / unit)
    key = f"{kind}:{part}"
    worst[key] = max(worst.get(key, 0.0), abs(found - expected) / scale)


def check() -> tuple[bool, str]:
    found = measure()
    held = json.loads(RECORD.read_text(encoding="utf-8"))
    over = [k for k, v in found["max_relative_difference"].items() if v > BOUND]
    # The measured floats are R2 (platform-dependent in their last bits): the record's frame
    # (states, mapping, bound, floors, row count) must hold exactly, the numbers only the bound.
    measured = ("max_relative_difference", "character_range")
    moved = {k: v for k, v in held.items() if k not in measured} != {
        k: v for k, v in found.items() if k not in measured
    } or set(held["max_relative_difference"]) != set(found["max_relative_difference"])
    worst = max(found["max_relative_difference"].items(), key=lambda kv: kv[1])
    summary = f"rows {found['rows']}, worst {worst[0]} {worst[1]:.3e} (bound {BOUND:.0e})"
    return not over and not moved, summary + (f", over {over}" if over else "") + (
        ", record moved" if moved else ""
    )


def main(argv: list[str]) -> int:
    if argv[1:] == ["--write"]:
        RECORD.parent.mkdir(parents=True, exist_ok=True)
        RECORD.write_text(json.dumps(measure(), indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(f"f4_cubic_difference --write {RECORD.relative_to(ROOT)}")
        return 0
    ok, summary = check()
    print(f"f4_cubic_difference --check {'PASS' if ok else 'FAIL'}: {summary}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
