"""The lower bound of `scripts/vs1_audit_preflight.py` (`docs/briefs/REL070-line-0.7.md` D-6, W-4):
a full run that does not audit every registered case is FAIL. The audit is stubbed; the live run is
the release candidate's (RP 6.11)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

import release_rc  # noqa: E402
import vs1_audit_preflight as preflight  # noqa: E402


def _entry(
    case: str,
    *,
    rows: bool = True,
    status: str = "VERIFIED",
    kind: str = "rediscovery",
    result: str = "pass",
) -> dict[str, Any]:
    row = {"id": f"audit.{kind}.stub", "result": result, "value": 0.0, "reason": ""}
    return {
        "case": case,
        "status": status,
        "audit_status": status,
        "rows": [row] if rows else [],
    }


F5, FB04 = _entry("registered/F5"), _entry("registered/FB-04")


@pytest.mark.parametrize(
    ("found", "arguments", "status", "missing"),
    [
        pytest.param(
            [F5, _entry("registered/FB-04", status="UNVERIFIED")],
            [],
            1,
            "['FB-04']",
            id="not-verified",
        ),
        pytest.param(
            [F5, _entry("registered/FB-04", result="unsupported")],
            [],
            1,
            "['FB-04']",
            id="rediscovery-unsupported",
        ),
        pytest.param(
            [F5, _entry("registered/FB-04", kind="stability")],
            [],
            1,
            "['FB-04']",
            id="no-rediscovery-row",
        ),
        pytest.param([], [], 1, "['F5', 'FB-04']", id="empty"),
        pytest.param([F5], [], 1, "['FB-04']", id="one-short"),
        pytest.param([F5, F5], [], 1, "['FB-04']", id="two-certificates-of-one-case"),
        pytest.param([F5, _entry("corpus/FB-04")], [], 1, "['FB-04']", id="another-run-set"),
        pytest.param([F5, _entry("registered/FB-04", rows=False)], [], 1, "['FB-04']", id="no-row"),
        pytest.param([F5, FB04], [], 0, None, id="both"),
        pytest.param([F5, FB04, _entry("corpus/x")], [], 0, None, id="both-and-a-corpus-run"),
        pytest.param([F5], ["--case", "F5"], 0, None, id="case-run"),
        pytest.param([], ["--case", "x"], 0, None, id="case-run-without-a-certificate"),
    ],
)
def test_a_full_run_audits_every_registered_case(
    found: list[dict[str, Any]],
    arguments: list[str],
    status: int,
    missing: str | None,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(preflight, "audit_corpus", lambda names: found)
    assert preflight.main(arguments) == status
    (line,) = capsys.readouterr().out.splitlines()
    assert line.startswith("FAIL: " if status else "PASS: ")
    assert ("registered cases not audited" in line) == (missing is not None)
    if missing is not None:
        assert line.endswith(f"registered cases not audited {missing}")


def test_the_line_item_leaves_every_audit_row_in_the_record(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """RP 6.11's rows at C: the item's own command, substituted and run by the RC runner, writes
    them under `$RC_OUT`, and the item's check lists the file."""
    found = [F5, FB04]
    monkeypatch.setattr(preflight, "audit_corpus", lambda names: found)
    (item,) = [i for i in release_rc._line_items("0.7") if i["id"] == "VS1-AUDIT"]

    def run(argv: list[str], log: Path, environment: dict[str, str]) -> int:
        assert argv[:2] == ["python-at-c", item["script"]]
        log.write_bytes(b"")
        return preflight.main(argv[2:])

    check = release_rc.item_check(
        item, tmp_path, {"coolprop": "python-at-c"}, {"RC_OUT": str(tmp_path)}, None, run
    )
    assert check["result"] == "pass"
    (path,) = check["records"]
    assert path == "step17/VS1-AUDIT/vs1-audit.json"
    assert json.loads((tmp_path / path).read_text(encoding="utf-8")) == found
