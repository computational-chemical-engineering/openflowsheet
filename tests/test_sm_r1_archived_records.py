"""SM-R1 §3.1: the V17 store exports the three policy-literal guards exempt, and why.

Ruling `docs/reviews/SM-R1-v17c3-records-ruling.md` (an addendum to R-939): the guards
(`test_t05b_literal`, `test_t06_f4_literals`, `test_t06_w18_literal`) exempt the 30 `v17-c3`
`store-export.json` records that carry a policy literal, by path and by the SHA-256 the campaign's
committed `runs/v17-c3.SHA256SUMS` lists (`f0_support.is_v17_archived_record`). This module holds
SM-R1-A2 to A5: the registration is live for every export (A2); every literal in the exports sits
in an archived `solve-policy.json` equal to R-939's registered outputs, and nowhere else (A3);
each clause of the predicate bites (A4); the registered campaigns and count are pinned (A5).
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Final

import f0_support
import pytest
from f0_support import (
    N_V17_ARCHIVED_RECORDS,
    REPO_ROOT,
    V17_ARCHIVED_RECORDS,
    archived_outputs,
    is_v17_archived_record,
)
from test_t05b_literal import V2
from test_t06_f4_literals import RESTART
from test_t06_w18_literal import REFINED

C3_RUNS: Final = REPO_ROOT / "benchmarks" / "t07" / "v17" / "runs" / "v17-c3"
LITERALS: Final = (V2, RESTART, REFINED)
#: The key of an archived `solve-policy.json` inside a store export's `artifact_documents`.
POLICY_KEY: Final = re.compile(r"^(job|import)-[0-9]{6}:(bundle|rerun)/solve-policy\.json$")


def _exports() -> list[Path]:
    return sorted(C3_RUNS.glob("*/store-export.json"))


def _policy_entries(document: dict[str, Any]) -> dict[str, Any]:
    return {
        key: value for key, value in document["artifact_documents"].items() if POLICY_KEY.match(key)
    }


def test_sm_r1_a2_every_c3_store_export_is_registered() -> None:
    exports = _exports()
    assert len(exports) == 33
    assert sum(map(is_v17_archived_record, exports)) == 33


def test_sm_r1_a3_the_literals_are_confined_to_archived_policy_documents() -> None:
    registered = [
        json.loads((REPO_ROOT / path).read_text(encoding="utf-8")) for path in archived_outputs()
    ]
    files = entries = 0
    split = {"job:bundle": 0, "job:rerun": 0, "import:bundle": 0}
    occurrences = dict.fromkeys(LITERALS, 0)
    for path in _exports():
        raw = path.read_text(encoding="utf-8")
        for literal in LITERALS:
            occurrences[literal] += raw.count(f'"{literal}"')
        document = json.loads(raw)
        policies = _policy_entries(document)
        files += bool(policies)
        entries += len(policies)
        for key, policy in policies.items():
            match = POLICY_KEY.match(key)
            assert match is not None
            split[f"{match[1]}:{match[2]}"] += 1
            assert all(policy == output for output in registered), (path, key)
        stripped = {
            **document,
            "artifact_documents": {
                key: value
                for key, value in document["artifact_documents"].items()
                if key not in policies
            },
        }
        serialized = json.dumps(stripped, ensure_ascii=False)
        assert [literal for literal in LITERALS if literal in serialized] == [], path
    assert (files, entries) == (30, 66)
    assert split == {"job:bundle": 58, "job:rerun": 5, "import:bundle": 3}
    assert occurrences == dict.fromkeys(LITERALS, 66)


@pytest.fixture
def moved_c3(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """`REPO_ROOT` in `tmp_path`, with a copy of `runs/v17-c3.SHA256SUMS` there."""
    runs = tmp_path / "benchmarks" / "t07" / "v17" / "runs"
    (runs / "v17-c3").mkdir(parents=True)
    sums = "v17-c3.SHA256SUMS"
    (runs / sums).write_bytes((C3_RUNS.parent / sums).read_bytes())
    monkeypatch.setattr(f0_support, "REPO_ROOT", tmp_path)
    return runs


def test_sm_r1_a4_each_clause_of_the_registration_bites(moved_c3: Path) -> None:
    carrying = next(path for path in _exports() if _policy_entries(json.loads(path.read_bytes())))
    relpath = carrying.relative_to(C3_RUNS)
    original = carrying.read_bytes()
    copy = moved_c3 / "v17-c3" / relpath
    copy.parent.mkdir(parents=True)
    copy.write_bytes(original)
    assert is_v17_archived_record(copy)
    copy.write_bytes(original[:-1] + bytes([original[-1] ^ 0x01]))
    assert not is_v17_archived_record(copy)
    # Listed in the sums file, with its listed bytes, but not a store export.
    result = moved_c3 / "v17-c3" / "V17-T08-1" / "result.json"
    result.parent.mkdir(parents=True)
    result.write_bytes((C3_RUNS / "V17-T08-1" / "result.json").read_bytes())
    assert not is_v17_archived_record(result)
    # A store export of a campaign that no ruling registers.
    other = moved_c3 / "v17-c2" / relpath
    other.parent.mkdir(parents=True)
    other.write_bytes(original)
    assert not is_v17_archived_record(other)


def test_sm_r1_a5_the_registered_campaigns_and_count() -> None:
    assert V17_ARCHIVED_RECORDS == (("v17-c3", 30),)
    assert N_V17_ARCHIVED_RECORDS == 30
