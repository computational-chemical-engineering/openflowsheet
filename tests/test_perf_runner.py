"""LINE07 PERF-1: the P0 runner's own logic (`benchmarks/perf/run.py`), without a solve.

- The boundary stack partitions exclusively (A1): a nested boundary's time leaves its parent's,
  a pass-through target inside `certify.*` stays with the enclosing frame, a `when` guard skips.
- A boundary scoped `only_directly_inside` counts only under that parent (PERF-2-1).
- The upper bound is `max(10 ms, 5 % of total)` (PERF-2-1).
- The P2-0a capture's exact encoding re-proves the digest (PERF-2-2).
- The profile report's groups sum to one in both partitions.
- Count identity ignores walls only.
- A loaded warm process is rerun on a fresh project copy, never on the first attempt's (PERF-6).
- A replay binds the certificate of the rerun it wrote, also after earlier replays (PERF-6b).
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any, Final

ROOT: Final = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from benchmarks.perf.run import (  # noqa: E402
    CERTIFICATE_FILE,
    Boundaries,
    Runner,
    child_replay,
    compare_counts,
    file_sha256,
    profile_report,
    within_upper_bound,
)


def _spin(seconds: float) -> None:
    end = time.perf_counter() + seconds
    while time.perf_counter() < end:
        pass


def test_perf_boundaries_are_exclusive_and_nested_time_leaves_the_parent() -> None:
    stack = Boundaries()
    inner = stack.wrap("solve", lambda: _spin(0.02))
    passed = stack.wrap("compile", lambda: _spin(0.01), pass_inside="certify.")

    def certified() -> None:
        _spin(0.01)
        passed()

    certify = stack.wrap("certify.other", certified)
    guarded = stack.wrap("store", lambda flag: _spin(0.01), when=lambda flag: flag)

    def outer() -> None:
        _spin(0.01)
        inner()
        certify()
        guarded(False)

    started = time.perf_counter_ns()
    stack.wrap("bundle", outer)()
    total = time.perf_counter_ns() - started
    exclusive = dict(stack.exclusive)
    assert set(exclusive) == {"bundle", "solve", "certify.other"}
    assert stack.calls["compile"] == 0 and stack.calls["store"] == 0
    assert 0 <= total - sum(exclusive.values()) < 2_000_000
    assert exclusive["solve"] >= 20_000_000
    assert exclusive["certify.other"] >= 20_000_000  # its own 10 ms and the passed-through 10 ms
    assert 20_000_000 <= exclusive["bundle"] < 30_000_000  # its own 10 ms and the guarded 10 ms


def test_perf_only_directly_inside_counts_under_its_parent_alone() -> None:
    """PERF-2-1's `stage`: counted when its innermost enclosing frame is `glue`, else its time
    stays with the enclosing frame."""
    stack = Boundaries()
    stage = stack.wrap("stage", lambda: _spin(0.01), inside="glue")

    def routed() -> None:
        stage()
        stack.wrap("solve", stage)()

    stack.wrap("glue", routed)()
    stack.wrap("job", stage)()
    stage()
    assert stack.calls["stage"] == 1
    assert 10_000_000 <= stack.exclusive["stage"] < 15_000_000
    assert stack.exclusive["solve"] >= 10_000_000 and stack.exclusive["job"] >= 10_000_000
    assert stack.exclusive["glue"] < 5_000_000


def test_perf_upper_bound_is_ten_ms_or_five_percent() -> None:
    assert within_upper_bound({"total_s": 0.1, "other_s": 0.010}) is True
    assert within_upper_bound({"total_s": 0.1, "other_s": 0.0101}) is False
    assert within_upper_bound({"total_s": 2.0, "other_s": 0.1}) is True
    assert within_upper_bound({"total_s": 2.0, "other_s": 0.1001}) is False
    assert within_upper_bound({"total_s": None, "other_s": None}) is None


def test_perf_capture_encoding_loses_no_bit_and_re_proves_the_digest() -> None:
    """PERF-2-2: `digest_encoded(encode_exact(x)) == digest(x)`; -0.0, nan and a one-ulp change
    keep distinct encodings."""
    from dataclasses import dataclass

    import numpy as np

    from benchmarks.perf.capture import digest_encoded, encode_exact
    from benchmarks.perf.run import digest

    @dataclass(frozen=True, slots=True)
    class Leaf:
        a: float
        b: Any

    value = (
        Leaf(-0.0, np.array([[1.0, float("nan")], [np.nextafter(1.0, 2.0), 3.0]])),
        [1, "x", None, True, {"k": 0.1, 2: (0.0,)}],
        np.arange(3, dtype=np.int64),
    )
    encoded = json.loads(json.dumps(encode_exact(value)))
    assert digest_encoded(encoded) == digest(value)
    assert encode_exact(-0.0) != encode_exact(0.0)
    assert encode_exact(np.nextafter(1.0, 2.0)) != encode_exact(1.0)


def test_perf_profile_groups_sum_to_one() -> None:
    pr = "/x/openflowsheet/methods/cubic_pr.py"
    newton = "/x/openflowsheet/numerics/newton.py"
    stats = {
        (pr, 1, "evaluate"): (1, 1, 2.0, 3.0, {}),
        (newton, 1, "step"): (1, 1, 1.0, 2.0, {}),
        ("~", 0, "<built-in method numpy.dot>"): (
            5,
            5,
            1.0,
            1.0,
            {(pr, 1, "evaluate"): (5, 5, 1.0, 1.0)},
        ),
    }
    report = profile_report(stats)
    for partition in ("groups_by_file", "groups_attributed"):
        assert abs(sum(report[partition].values()) - 1.0) < 1e-4
    assert report["groups_by_file"]["newton_linear_algebra"] == 0.5
    assert report["groups_attributed"]["peng_robinson"] == 0.75


def test_perf_count_identity_ignores_walls_only(tmp_path: Path) -> None:
    first, second = tmp_path / "a", tmp_path / "b"
    first.mkdir()
    second.mkdir()
    document: dict[str, Any] = {
        "cold#1": {"flashes": [{"pr": 3, "wall_s": 1.0}], "calls": {"tp": 2}}
    }
    (first / "F1.json").write_text(json.dumps(document))
    document["cold#1"]["flashes"][0]["wall_s"] = 2.0
    (second / "F1.json").write_text(json.dumps(document))
    assert compare_counts(first, second) == 0
    document["cold#1"]["calls"]["tp"] = 3
    (second / "F1.json").write_text(json.dumps(document))
    assert compare_counts(first, second) == 1


def test_perf_loaded_warm_process_reruns_on_a_fresh_project(tmp_path: Path) -> None:
    runner = object.__new__(Runner)
    spawned: list[str] = []
    added: list[list[str]] = []
    first = tmp_path / "warm"
    fresh = tmp_path / "warm-rerun"

    def spawn(spec: dict[str, Any]) -> tuple[Any, None, float, float, str]:
        spawned.append(spec["project"])
        return [], None, 9.0, 9.0, "log"

    def add(*args: Any) -> None:
        added.append(args[-1])

    for name, value in (
        ("spawn", spawn),
        ("add", add),
        ("rerunning", lambda: True),
        ("loaded", lambda load: True),
    ):
        setattr(runner, name, value)
    spec = {"row": "F2", "project": str(first)}
    runner.warm_process("F2", {}, spec, False, lambda: fresh)
    assert spawned == [str(first), str(fresh)]
    assert spec["project"] == str(first)


def test_perf_replay_binds_its_own_rerun(tmp_path: Path) -> None:
    for job in ("j1", "j2"):
        (tmp_path / "jobs" / job / "rerun" / CERTIFICATE_FILE).parent.mkdir(parents=True)
        (tmp_path / "jobs" / job / "rerun" / CERTIFICATE_FILE).write_text(job, encoding="utf-8")
    new = tmp_path / "jobs" / "j3" / "rerun"

    class FakeChild:
        def measured(self, call: Any, label: str) -> dict[str, Any]:
            (new / CERTIFICATE_FILE).parent.mkdir(parents=True)
            (new / CERTIFICATE_FILE).write_text("j3", encoding="utf-8")
            return {"label": label}

    spec = {"project": str(tmp_path), "index": 3, "job_id": "j0"}
    [record] = child_replay(FakeChild(), spec)  # type: ignore[arg-type]
    assert record["bundle_certificate_sha256"] == file_sha256(new / CERTIFICATE_FILE)
