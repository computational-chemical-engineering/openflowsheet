"""F0's archived outputs, for the guards that keep a policy value out of committed documents.

Ruling D15 (`docs/reviews/F0-review.md`, R-939): the three policy-literal guards
(`test_t05b_literal`, `test_t06_f4_literals`, `test_t06_w18_literal`) protect *registered input*
documents. The `artifacts/solve-policy.json` records of the 0.3.0 bundles that F0's M7 replays
(`tests/fixtures/f0/v0.3.0-bundles`) are archived *outputs* of a policy built in code; a replay
needs them as written. They are exempt only by registration: each is listed by path and SHA-256
in `benchmarks/f0/corpus.json` `archived_outputs` (written by `corpus_identity.py --record`), and a
guard skips a file only when both match. Every other file, in the bundles or elsewhere, is scanned.

R-939's addendum (OPT review M3, ADR 0071): plus the six `solve-policy.json` records of OPT's G13
fixture (`tests/fixtures/opt/replay/OPT-A2/starts/<k>/{start,resolve}`), which OPT's replay reads
as written (D-62 a); same mechanism.

Ruling SM-R1 (`docs/reviews/SM-R1-v17c3-records-ruling.md` §3.1, an addendum to R-939): the V17
campaign records `benchmarks/t07/v17/runs/<campaign>/V17-T??-?/store-export.json` are campaign
outputs, and every policy literal in them sits inside an archived `solve-policy.json` equal to
R-939's registered ones. They are exempt by the same mechanism, registered by path and SHA-256 in
the campaign's committed `runs/<campaign>.SHA256SUMS`, for the campaigns in
`V17_ARCHIVED_RECORDS` only, each with its count pinned; a later campaign enters only by a ruling
that edits that tuple.
"""

from __future__ import annotations

import hashlib
import json
import re
from functools import cache
from pathlib import Path
from typing import Final

REPO_ROOT: Final = Path(__file__).resolve().parents[1]
REGISTRY: Final = REPO_ROOT / "benchmarks" / "f0" / "corpus.json"
#: The number of registered archived outputs, and so of files each guard exempts: R-939's 36 of
#: the 0.3.0 bundles and its OPT addendum's 6.
N_V030_ARCHIVED_OUTPUTS: Final = 36
N_OPT_ARCHIVED_OUTPUTS: Final = 6
N_ARCHIVED_OUTPUTS: Final = N_V030_ARCHIVED_OUTPUTS + N_OPT_ARCHIVED_OUTPUTS
#: SM-R1: the V17 campaigns whose store exports are registered archived records, each with the
#: number of them that carry a policy literal (the count each guard exempts).
V17_ARCHIVED_RECORDS: Final = (("v17-c3", 30),)
N_V17_ARCHIVED_RECORDS: Final = sum(count for _, count in V17_ARCHIVED_RECORDS)
V17_RECORD_NAME: Final = re.compile(r"V17-T[0-9]{2}-[0-9]/store-export\.json")


@cache
def archived_outputs() -> dict[str, str]:
    """Repository-relative POSIX path -> SHA-256 of each registered archived output."""
    registered: dict[str, str] = json.loads(REGISTRY.read_text(encoding="utf-8"))[
        "archived_outputs"
    ]
    return registered


def is_archived_output(path: Path) -> bool:
    """`path` is a registered archived output, by path *and* by its bytes' SHA-256."""
    expected = archived_outputs().get(path.relative_to(REPO_ROOT).as_posix())
    return expected is not None and hashlib.sha256(path.read_bytes()).hexdigest() == expected


def v17_runs_root() -> Path:
    """The committed V17 runs tree, under `REPO_ROOT` as it stands (a test may move it)."""
    return REPO_ROOT / "benchmarks" / "t07" / "v17" / "runs"


def v17_record_sums(campaign: str) -> dict[str, str]:
    """`./<relpath>` -> SHA-256 of each file listed in `runs/<campaign>.SHA256SUMS`."""
    sums = v17_runs_root() / f"{campaign}.SHA256SUMS"
    listed: dict[str, str] = {}
    for line in sums.read_text(encoding="utf-8").splitlines():
        digest, _, relpath = line.partition("  ")
        listed[relpath] = digest
    return listed


def is_v17_archived_record(path: Path) -> bool:
    """`path` is a registered V17 store export (SM-R1): under `runs/<campaign>/` of a campaign in
    `V17_ARCHIVED_RECORDS`, named `V17-T??-?/store-export.json`, listed in the campaign's
    committed `SHA256SUMS`, and its bytes' SHA-256 the listed one."""
    for campaign, _ in V17_ARCHIVED_RECORDS:
        directory = v17_runs_root() / campaign
        if not path.is_relative_to(directory):
            continue
        relpath = path.relative_to(directory).as_posix()
        if V17_RECORD_NAME.fullmatch(relpath) is None:
            return False
        expected = v17_record_sums(campaign).get(f"./{relpath}")
        return expected is not None and hashlib.sha256(path.read_bytes()).hexdigest() == expected
    return False
