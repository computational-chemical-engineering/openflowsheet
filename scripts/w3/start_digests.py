"""W3-WO4 step 1 (`docs/derivations/W3-cycle-start.md` §5, gate C1): the start's identity harness.

    PYTHONPATH=src:. python scripts/w3/start_digests.py <out.json>

For every admitted case of `scripts/coverage_matrix.py`'s generator (its verdict rows, its
`case_revision`), runs `run_v2_compiled` under `F6-compiled-v1` with `v2_compiled_run._start`
wrapped to capture x0, and writes `{case: [sha256(x0 float64 bytes), sha256(result.x float64
bytes), status, refusal tuple or null]}` to `<out.json>` (sorted keys). A case is
`<unit>@<unit_version>|<method>@<method_version>|<definition>`. `status` is the certificate's
`verification_status`, `refused` (a `V2RunRefusedError`: the refusal tuple is its refusals as
documents), or `error:<type>` (the refusal tuple is then `[str(error)]`); a digest the run never
reached is null. Prints one line `SUMMARY start_digests <N> cases` (N the admitted cases written).
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Final

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import coverage_matrix as cm  # type: ignore[import-not-found]  # noqa: E402


def _sha(array: Any) -> str:
    import numpy as np

    return hashlib.sha256(np.ascontiguousarray(array, dtype=np.float64).tobytes()).hexdigest()


def case_digest(unit: Any, method: Any, bases: Any) -> list[Any]:
    """One admitted case's `[x0 sha, x sha, status, refusals]`."""
    from openflowsheet.application import v2_compiled_run as route
    from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1

    seen: list[Any] = []
    start = route._start  # noqa: SLF001

    def recorded(problem: Any) -> Any:
        x0 = start(problem)
        seen.append(x0.copy())
        return x0

    entry = bases.get(method.id)
    if entry is None or unit.payload["coverage"]["feed"] not in entry["states"]:
        return [None, None, "missing", None]
    route._start = recorded  # noqa: SLF001
    try:
        found = route.run_v2_compiled(
            cm.case_revision(unit, method, entry),
            cm._store(),  # noqa: SLF001
            F6_COMPILED_V1,
        )
    except route.V2RunRefusedError as refused:
        x0 = _sha(seen[0]) if seen else None
        return [x0, None, "refused", [c.as_document() for c in refused.refusals]]
    except Exception as error:  # noqa: BLE001 - every failure is the case's outcome
        x0 = _sha(seen[0]) if seen else None
        return [x0, None, f"error:{type(error).__name__}", [str(error)]]
    finally:
        route._start = start  # noqa: SLF001
    status = found.certificate.as_document()["verification_status"]
    return [_sha(seen[0]), _sha(found.result.x), status, None]


def main(argv: list[str] | None = None) -> int:
    arguments = sys.argv[1:] if argv is None else argv
    if len(arguments) != 1:
        print("usage: start_digests.py <out.json>", file=sys.stderr)
        return 2
    registry = cm._builtin_registry()  # noqa: SLF001
    bases = cm.load_bases()
    units = {(u.id, u.version): u for u in registry.descriptors(("unit_model",))}
    methods = {(m.id, m.version): m for m in registry.descriptors(("property_method",))}
    digests: dict[str, list[Any]] = {}
    for row in cm.verdict_rows(registry):
        if not row["admitted"]:
            continue
        unit = units[(row["unit"], row["unit_version"])]
        method = methods[(row["method"], row["method_version"])]
        case = (
            f"{row['unit']}@{row['unit_version']}|{row['method']}@{row['method_version']}"
            f"|{row['definition']}"
        )
        digests[case] = case_digest(unit, method, bases)
        print(f"# {case} {digests[case][2]}", flush=True)
    text = json.dumps(digests, indent=1, sort_keys=True) + "\n"
    Path(arguments[0]).write_text(text, encoding="utf-8", newline="\n")
    print(f"SUMMARY start_digests {len(digests)} cases")
    return 0


if __name__ == "__main__":
    sys.exit(main())
