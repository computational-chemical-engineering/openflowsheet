"""RP §4.4 (amendments A-15, R-1134, and A-18, R-1464): the V17 record of the 0.7 and 0.8 lines.

Every `run.json` under the run directory that a line's `gates.V17.documents` names records D_b, the
registered digest of the served tool descriptions at the record's base b (`scripts/m07a_rc.py`
`LINKS`): b = 13 for `v17-c3`, 33 judged runs. The record carries across c_14 to c_n, n = 21 at
0.7.0 and n = 33 at 0.8.0.

The lines 0.4 to 0.6 name `v17-c2` and are not asserted here: its runs
recorded `v17-c2`'s own digest, which the chain's last row reaches from D_0 (REL070-WC-1)."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
RUNS = "benchmarks/t07/v17/runs/"
#: RP §4.4: the record of the lines, its base b and its number of judged runs.
CAMPAIGN, BASE, JUDGED = "v17-c3", 13, 33
#: RP §4.4: each line's n and the register entry of link c_n.
LINES = {"0.7": (21, "F5-A11"), "0.8": (33, "R-1461")}


def _m07a_rc() -> Any:
    spec = importlib.util.spec_from_file_location("m07a_rc", REPO_ROOT / "scripts" / "m07a_rc.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


m07a_rc = _m07a_rc()


def _campaigns(line: str) -> list[str]:
    """The campaigns whose run directory the line's `gates.V17.documents` names."""
    path = REPO_ROOT / "release" / "lines" / f"{line}.json"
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


@pytest.mark.parametrize("line", sorted(LINES))
def test_the_carry_ends_at_c_n(line: str) -> None:
    n, register = LINES[line]
    assert m07a_rc.LINKS[n - 1].register == register


def test_no_link_follows_the_carry_of_the_newest_line() -> None:
    """Card `ofs-08-rel080-v17-carry` names c_14 to c_33: a link more would leave it."""
    assert len(m07a_rc.LINKS) == LINES["0.8"][0]


@pytest.mark.parametrize("line", sorted(LINES))
def test_every_run_of_the_line_s_record_records_d_b(line: str) -> None:
    assert _campaigns(line) == [CAMPAIGN]
    digests = _digests(CAMPAIGN)
    assert len(digests) == JUDGED
    assert _misses(digests) == []


def test_one_altered_digest_fails_the_record() -> None:
    digests = _digests(CAMPAIGN)
    run = next(iter(digests))
    assert _misses({**digests, run: "0" * 64}) == [run]
