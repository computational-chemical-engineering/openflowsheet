"""RP §4.4 (amendment A-15, R-1134): the V17 record of the 0.7 line.

Every `run.json` under the run directory that line's `gates.V17.documents` names records D_b, the
registered digest of the served tool descriptions at the record's base b (`scripts/m07a_rc.py`
`LINKS`): b = 13 for `v17-c3`, 33 judged runs.

The lines 0.3 to 0.6 name `v17-c2` and are not asserted here: A-15 gives b = 0 (R-133's D_0) for it,
but its runs record R-137's digest (`docs/REL070_DECISIONS.md`, finding REL070-WC-1)."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
RUNS = "benchmarks/t07/v17/runs/"
#: RP §4.4: the record of line 0.7, its base b and its number of judged runs.
LINE, CAMPAIGN, BASE, JUDGED = "0.7", "v17-c3", 13, 33


def _m07a_rc() -> Any:
    spec = importlib.util.spec_from_file_location("m07a_rc", REPO_ROOT / "scripts" / "m07a_rc.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


m07a_rc = _m07a_rc()


def _campaigns() -> list[str]:
    """The campaigns whose run directory the 0.7 line's `gates.V17.documents` names."""
    path = REPO_ROOT / "release" / "lines" / f"{LINE}.json"
    documents = json.loads(path.read_text(encoding="utf-8"))["gates"]["V17"]["documents"]
    return [name.removeprefix(RUNS) for name in documents if name.startswith(RUNS)]


def _digests(campaign: str) -> dict[str, str]:
    return {
        path.parent.name: json.loads(path.read_text(encoding="utf-8"))["sha256"][
            "tool_descriptions"
        ]
        for path in sorted((REPO_ROOT / RUNS / campaign).rglob("run.json"))
    }


def _misses(digests: dict[str, str]) -> list[str]:
    """The runs whose recorded digest is not D_b, link c_b's registered digest."""
    expected = m07a_rc.LINKS[BASE - 1].digest
    return sorted(run for run, found in digests.items() if found != expected)


def test_the_base_is_r_1076_s_link() -> None:
    assert m07a_rc.LINKS[BASE - 1].register == "R-1076"


def test_every_run_of_the_line_s_record_records_d_b() -> None:
    assert _campaigns() == [CAMPAIGN]
    digests = _digests(CAMPAIGN)
    assert len(digests) == JUDGED
    assert _misses(digests) == []


def test_one_altered_digest_fails_the_record() -> None:
    digests = _digests(CAMPAIGN)
    run = next(iter(digests))
    assert _misses({**digests, run: "0" * 64}) == [run]
