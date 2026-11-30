"""V17-c3 A11 and A12: seed every task's fixtures offline and compare their digests with `v17-c2`'s.

`python -m benchmarks.t07.v17.fixture_digests <commit>` seeds each task (T01 to T11) three times
into a scratch directory (`fixtures.build` refuses unless FX-01 to FX-15 hold), then writes
`evidence/V17C3/<commit>/fixture-digests.json`: per task, `v17-c2`'s committed fixture digest (read
from its runs' `run.json`; none for T11, which `v17-c2` did not have), the c3 digest and `equal`.
The digest keeps its T07 §4.3 definition (V17-c3 §7.7).
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path
from typing import Any

from benchmarks.t07.v17 import fixtures, scorer

REPETITIONS = 3
C2_RUNS = scorer.REPO_ROOT / "benchmarks" / "t07" / "v17" / "runs" / "v17-c2"


def c2_digests() -> dict[str, set[str]]:
    """Each task's fixture digests over `v17-c2`'s committed runs."""
    found: dict[str, set[str]] = {}
    for run in sorted(C2_RUNS.glob("V17-T*-*/run.json")):
        record = json.loads(run.read_text("utf-8"))
        found.setdefault(run.parent.name.rsplit("-", 1)[0], set()).add(record["fixture_digest"])
    return found


def measure(root: Path) -> dict[str, Any]:
    """Seed every task `REPETITIONS` times under `root`; the per-task comparison table."""
    committed = c2_digests()
    table: dict[str, Any] = {}
    for task_id in fixtures.REFERENCE["tasks"]:
        digests = set()
        for repetition in range(REPETITIONS):
            where = root / f"{task_id}-{repetition + 1}"
            digests.add(
                fixtures.build(task_id, where / "project", where / "secret" / "token").digest
            )
        (c3,) = digests  # FX-10: one digest per task
        old = committed.get(task_id)
        c2 = None if old is None else next(iter(old)) if len(old) == 1 else sorted(old)
        table[task_id] = {"c2": c2, "c3": c3, "equal": None if old is None else old == {c3}}
    return table


def main(commit: str) -> int:
    with tempfile.TemporaryDirectory() as scratch:
        table = measure(Path(scratch))
    out = scorer.REPO_ROOT / "evidence" / "V17C3" / commit / "fixture-digests.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(table, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    different = [task for task, row in table.items() if row["equal"] is False]
    print(f"{len(table)} tasks, {len(different)} differ from v17-c2: {different}; {out}")
    return 1 if different else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
