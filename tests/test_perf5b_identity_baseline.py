"""PERF-5b (PERF-R finding 8b, codex PERF-R-RES A): `run.py --identity-baseline`.

A head run is judged against a baseline file (P1's count-run3) by the strict judge over both,
whose line is printed unchanged, and by one verdict line whose exit code passes exactly when every
head holds the samples its run declares (repeats included), the baseline holds a full run, and
every strict token is an enumerated historical deviation the baseline's own line carries. The head
here is count-run3's own F1-F3 samples (the PERF-5 head equals them on every digest, PERF-5
decisions); a fresh head is judged in PERF-5b's proof (`docs/PERF_DECISIONS.md`).
"""

from __future__ import annotations

import json
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any, Final

import pytest

ROOT: Final = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from benchmarks.perf.run import (  # noqa: E402
    BASELINE_DEVIATIONS,
    declared_samples,
    identity_across,
    identity_against_baseline,
    main,
)

PROTOCOL: Final = json.loads((ROOT / "benchmarks/perf/protocol.json").read_text("utf-8"))
BASELINE: Final = ROOT / "evidence/PERF/3e5620f198fc/count-run3/samples.jsonl"
HEAD_ROWS: Final = ("F1", "F2", "F3")


def _head(tmp_path: Path, edit: Callable[[dict[str, Any]], dict[str, Any] | None]) -> Path:
    """count-run3's F1-F3 samples, each passed through `edit` (`None` removes it)."""
    lines = []
    for line in BASELINE.read_text("utf-8").splitlines():
        sample = json.loads(line)
        if sample["fixture"] in HEAD_ROWS and (edited := edit(sample)) is not None:
            lines.append(json.dumps(edited))
    path = tmp_path / "head.jsonl"
    path.write_text("\n".join(lines) + "\n", "utf-8")
    return path


def _judge(head: Path, capsys: pytest.CaptureFixture[str]) -> tuple[int, list[str]]:
    code = identity_against_baseline(BASELINE, [head], PROTOCOL, "count", HEAD_ROWS, ())
    return code, capsys.readouterr().out.strip().splitlines()


def test_the_declaration_of_a_count_run_is_the_baseline_file() -> None:
    """A full count run declares 43 samples, which is count-run3's line count."""
    declared = declared_samples(PROTOCOL, "count", (), ())
    assert sum(declared.values()) == 43 == len(BASELINE.read_text("utf-8").splitlines())
    assert sum(declared_samples(PROTOCOL, "count", HEAD_ROWS, ()).values()) == 19


def test_the_head_equal_to_the_baseline_passes_and_the_raw_line_is_unchanged(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    head = _head(tmp_path, lambda s: s)
    code, lines = _judge(head, capsys)
    assert code == 0, lines[-1]
    assert lines[-1] == (
        "PASS identity-baseline baseline=3e5620f198fc heads=1 added=- lost=- extra=- crashed=- "
        "tolerated=pins:F5D:cold"
    )
    assert identity_across([BASELINE, head], PROTOCOL) == 1  # the raw judge, as before
    raw = capsys.readouterr().out.strip().splitlines()
    assert lines[:-1] == raw
    assert raw[-1].endswith(" pins=F5D:cold bundle=- canonical=-")


def test_a_head_crash_on_a_pair_the_baseline_holds_fails(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    def crash(sample: dict[str, Any]) -> dict[str, Any]:
        if (sample["fixture"], sample["kind"]) != ("F1", "cold"):
            return sample
        kept = ("fixture", "kind", "index", "mode", "git_sha", "protocol_sha256", "tag")
        return {k: sample[k] for k in kept} | {"outcome": "child_error", "flags": ["child_error"]}

    head = _head(tmp_path, crash)
    code, lines = _judge(head, capsys)
    assert code == 1
    assert f"crashed={head}@count:F1:cold:1" in lines[-1]
    assert f"lost={head}@count:F1:cold:1" in lines[-1]
    assert identity_across([BASELINE, head], PROTOCOL) == 1
    # The strict judge alone adds nothing for it: its line is the baseline's.
    assert capsys.readouterr().out.strip().splitlines()[-1] == lines[-2]


def test_a_removed_head_record_fails(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    head = _head(tmp_path, lambda s: None if (s["fixture"], s["kind"]) == ("F2", "c1") else s)
    code, lines = _judge(head, capsys)
    assert code == 1 and f"lost={head}@count:F2:c1:1 " in lines[-1]


def test_a_repeated_head_record_fails(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    head = _head(tmp_path, lambda s: s)
    first = head.read_text("utf-8").splitlines()[0]
    head.write_text(head.read_text("utf-8") + first + "\n", "utf-8")
    code, lines = _judge(head, capsys)
    assert code == 1 and f"extra={head}@count:F1:cold:1 " in lines[-1]


def test_a_changed_head_digest_fails(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    def changed(sample: dict[str, Any]) -> dict[str, Any]:
        if (sample["fixture"], sample["kind"]) == ("F3", "warm"):
            return sample | {"x_sha256": "0" * 64}
        return sample

    code, lines = _judge(_head(tmp_path, changed), capsys)
    assert code == 1 and " added=differing:F3:warm " in lines[-1]
    assert "tolerated=pins:F5D:cold" in lines[-1]


def test_a_deviation_is_tolerated_only_for_its_baseline(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """The same file under another `git_sha` is not the enumerated baseline: its pin drift fails."""
    other = tmp_path / "other.jsonl"
    other.write_text(
        "\n".join(
            json.dumps(json.loads(line) | {"git_sha": "f" * 40})
            for line in BASELINE.read_text("utf-8").splitlines()
        )
        + "\n",
        "utf-8",
    )
    code = identity_against_baseline(
        other, [_head(tmp_path, lambda s: s)], PROTOCOL, "count", HEAD_ROWS, ()
    )
    line = capsys.readouterr().out.strip().splitlines()[-1]
    assert code == 1 and " added=pins:F5D:cold " in line and line.endswith(" tolerated=-")
    assert set(BASELINE_DEVIATIONS) == {("3e5620f198fc", "pins", "F5D:cold")}


def test_the_cli_and_timing_mode(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    head = str(_head(tmp_path, lambda s: s))
    argv = ["--identity", head, "--identity-baseline", str(BASELINE), "--fixture", *HEAD_ROWS]
    assert main([*argv, "--mode", "count"]) == 0
    assert capsys.readouterr().out.strip().splitlines()[-1].startswith("PASS identity-baseline")
    with pytest.raises(SystemExit, match="unsupported for --mode timing"):
        main([*argv, "--mode", "timing"])
