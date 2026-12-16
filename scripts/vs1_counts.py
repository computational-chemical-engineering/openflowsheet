"""ADR 0081 WO-VS1-4: the count harness and timing report on F5 cold (E-VS1-1.2, 1.4, 1.8, 10.4).

Solves F5 (the X08 decanter through `run_v2_compiled`, `tests/f6/test_std_decanter.py`'s case)
once, then certifies it: default mode `--repeats` times (wall time, median), once more counted,
and once with the audit (`certify(..., audit=True)`), counted and timed. Counts are by wrapping:
the PR face's `evaluate`, the bracketed searches `_bracketed`, `_spec_bracket`, the TP flash
`_tp`, the unrestricted flash `native_flash` and the fixed-set solve `solve_set`. One summary line;
`--json PATH` writes the numbers. Run with the thread pins of the replay tests
(`OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1`) and `PYTHONPATH=src`.
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
import time
from collections import Counter
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Final

import pytest

ROOT: Final = Path(__file__).resolve().parents[1]
for _path in (ROOT / "tests" / "f6", ROOT / "tests" / "f5", ROOT / "tests" / "f4"):
    sys.path.insert(0, str(_path))

#: E-VS1-1.2's wrapped functions, by module path.
WRAPPED: Final = (
    ("openflowsheet.phase.multiphase", "_bracketed"),
    ("openflowsheet.phase.multiphase", "_spec_bracket"),
    ("openflowsheet.phase.multiphase", "_tp"),
    ("openflowsheet.material.model", "native_flash"),
    ("openflowsheet.material.model", "solve_set"),
)


@contextmanager
def counted(patch: pytest.MonkeyPatch) -> Iterator[Counter[str]]:
    """The counters (wrapping, undone on exit)."""
    from openflowsheet.methods.cubic_pr import CubicPR  # noqa: PLC0415

    counts: Counter[str] = Counter()
    with patch.context() as inner:
        for module, name in WRAPPED:
            owner = sys.modules[module]
            original = getattr(owner, name)

            def wrapped(*args: Any, _name: str = name, _orig: Any = original, **kw: Any) -> Any:
                counts[_name] += 1
                return _orig(*args, **kw)

            inner.setattr(owner, name, wrapped)
        evaluate = CubicPR.evaluate

        def pr(self: Any, *args: Any, **kwargs: Any) -> Any:
            counts["pr_evaluate"] += 1
            return evaluate(self, *args, **kwargs)

        inner.setattr(CubicPR, "evaluate", pr)
        yield counts


def measure(repeats: int) -> dict[str, Any]:
    import test_std_decanter as td  # noqa: PLC0415

    import openflowsheet.material.model  # noqa: F401, PLC0415
    import openflowsheet.phase.multiphase  # noqa: F401, PLC0415
    from openflowsheet.verify.v2_certificate import certify  # noqa: PLC0415

    with pytest.MonkeyPatch.context() as patch:
        td.decanter_route.__wrapped__(patch)
        run = td._run(td.decanter_revision())
        walls = []
        for _ in range(repeats):
            start = time.perf_counter()
            status = certify(run.evidence).certificate.verification_status
            walls.append(time.perf_counter() - start)
        with counted(patch) as default:
            certify(run.evidence)
        with counted(patch) as audit:
            start = time.perf_counter()
            audited = certify(run.evidence, audit=True)
            audit_wall = time.perf_counter() - start
    rows = [c for c in audited.certificate.checks if c.id.startswith("audit.")]
    return {
        "status": status,
        "certify_wall_s": walls,
        "certify_median_s": statistics.median(walls),
        "default_counts": dict(default),
        "audit_status": audited.certificate.verification_status,
        "audit_wall_s": audit_wall,
        "audit_counts": dict(audit),
        "audit_rows": {c.id: c.result for c in rows},
        "load": os.getloadavg()[0],
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args(argv)
    found = measure(args.repeats)
    if args.json is not None:
        args.json.write_text(json.dumps(found, indent=2) + "\n", encoding="utf-8")
    default, audit = found["default_counts"], found["audit_counts"]
    flashes = sum(default.get(name, 0) for _, name in WRAPPED)
    passed = all(
        result == "pass" or result == "not_applicable" for result in found["audit_rows"].values()
    )
    print(
        f"{found['status']}: certify median {found['certify_median_s']:.4f} s of "
        f"{len(found['certify_wall_s'])}, PR evaluate {default.get('pr_evaluate', 0)}, wrapped "
        f"{flashes}; audit {found['audit_status']} {found['audit_wall_s']:.2f} s, PR evaluate "
        f"{audit.get('pr_evaluate', 0)}, wrapped {sum(audit.get(n, 0) for _, n in WRAPPED)}, "
        f"{len(found['audit_rows'])} rows {'all pass' if passed else 'NOT all pass'}; "
        f"load {found['load']:.2f}"
    )
    ok = found["status"] == "VERIFIED" and flashes == 0 and passed
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
