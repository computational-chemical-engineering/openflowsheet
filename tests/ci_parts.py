"""LINE08-CI-SPLIT: run one half of the suite, by whole test files.

`OPENFLOWSHEET_TEST_PART=1/2` or `2/2` deselects the test files of the other part; unset, nothing
is registered and the collection is untouched. The files of `SLOW_SECONDS` are placed greedily in
the emptier part, every other file by a stable hash of its `/`-separated path, so the parts are the
same on every platform and in every process, also for a file the table does not know.
"""

from __future__ import annotations

import hashlib
import os
from typing import Any

import pytest

VARIABLE = "OPENFLOWSHEET_TEST_PART"
PARTS = {"1/2": 0, "2/2": 1}

#: Seconds per test file on the Windows leg, the files of 60 s or more (the junit of CI run
#: 52163123606, `junit-Windows-X64/pytest.xml`; the whole run's testcases sum to 14915 s).
#: TX's files, `f7/test_resume.py`, which TX extended, and the two `f6/test_coverage_*.py` are the
#: seconds of a run on the development machine (junit too, one core) times 1.11: the 28 files here
#: that TX left alone took 4058 s there and have 4508 s here, so 1.11 (TX-WO15); take the junit of
#: a CI run in their place when there is one.
SLOW_SECONDS: dict[str, int] = {
    "tests/test_s09_references.py": 1083,
    "tests/tx/test_resumed.py": 686,
    "tests/f6/test_saturated_inlet.py": 470,
    "tests/f6/test_coverage_ci.py": 457,
    "tests/f5/test_fl1_early_union.py": 416,
    "tests/tx/test_resumed_certificate.py": 378,
    "tests/test_s03_ours.py": 376,
    "tests/test_s03_references.py": 368,
    "tests/test_t07_v17_reference.py": 360,
    "tests/tx/test_certificate.py": 342,
    "tests/test_t07_r6_routes.py": 318,
    "tests/test_t08_w1_identity_substitution.py": 270,
    "tests/test_m04_prewarm.py": 269,
    "tests/x13/test_x13_pfr.py": 237,
    "tests/test_t07_identity.py": 211,
    "tests/test_m04_iterations.py": 210,
    "tests/test_t07_s3_validation.py": 207,
    "tests/tx/test_held_screen.py": 203,
    "tests/f5/test_boundary_diagnostics.py": 195,
    "tests/tx/test_start_step.py": 188,
    "tests/f7/test_resume.py": 186,
    "tests/test_t07_injection.py": 168,
    "tests/tx/test_set_events.py": 167,
    "tests/test_m07a_surface_chain.py": 165,
    "tests/test_t07_w6b_mcp.py": 164,
    "tests/tx/test_flowsheet.py": 161,
    "tests/test_m04_wo9_synthetic_loop.py": 160,
    "tests/tx/test_forced_replay.py": 159,
    "tests/tx/test_submit_run_cases.py": 156,
    "tests/test_t07_w4c_process_executor.py": 144,
    "tests/tx/test_resumed_job.py": 142,
    "tests/tx/test_cosimulated_unit.py": 135,
    "tests/f7/test_vessel_events.py": 132,
    "tests/x13/test_x13_nodes.py": 126,
    "tests/f5/test_f6gap_gap1.py": 123,
    "tests/tx/test_restart_rounding.py": 119,
    "tests/f4/test_convention.py": 116,
    "tests/f6/test_coverage_cases.py": 116,
    "tests/w3/test_w3s1_beta_point.py": 111,
    "tests/f7/test_drum_level.py": 111,
    "tests/f6/test_zero_flow_coverage.py": 110,
    "tests/test_m07_journey.py": 110,
    "tests/f5/test_dispatch.py": 105,
    "tests/tx/test_cubic_drum.py": 105,
    "tests/test_t08_w2_recovery_edges.py": 100,
    "tests/test_t07_conformance.py": 98,
    "tests/tx/test_held_state.py": 98,
    "tests/tx/test_resumed_cosimulation.py": 98,
    "tests/test_k05_replay.py": 94,
    "tests/x13/test_x13_recycle.py": 89,
    "tests/f5/test_stab1_coverage.py": 87,
    "tests/tx/test_controls.py": 86,
    "tests/tx/test_resumed_exchange.py": 86,
    "tests/x13/test_x13_second_start.py": 84,
    "tests/f6/test_template_energy.py": 83,
    "tests/test_rel_evidence_manifest.py": 83,
    "tests/test_m04_reference_values.py": 82,
    "tests/tx/test_exchange.py": 81,
    "tests/f6/test_heat_direction.py": 79,
    "tests/f7/test_composed_events.py": 77,
    "tests/f5/test_flash_specs_w2b.py": 75,
    "tests/w3/test_component_separator.py": 75,
    "tests/test_s16_test_impact.py": 73,
    "tests/test_s11_column_verifier.py": 71,
    "tests/test_k04f9_family.py": 71,
    "tests/test_s11_column_application.py": 67,
    "tests/test_f2_amendment9.py": 63,
    "tests/f6/test_energy_connections.py": 62,
    "tests/test_t07_w4a_jobs.py": 60,
    "tests/test_s11_column_solve.py": 60,
}


def _greedy(seconds: dict[str, int]) -> dict[str, int]:
    loads = [0, 0]
    placed: dict[str, int] = {}
    for path, cost in sorted(seconds.items(), key=lambda item: (-item[1], item[0])):
        part = loads.index(min(loads))
        placed[path] = part
        loads[part] += cost
    return placed


_PLACED = _greedy(SLOW_SECONDS)

#: LINE08-CI-SPLIT-2: test files that share a thing two processes on one machine cannot both use
#: (a fixed port, a fixed file, a store) go into one part. Each row is (the thing, the files); every
#: file of a row goes where its first one goes. Empty: none was found (docs/X07b_DECISIONS.md,
#: CI-SPLIT-2).
ONE_PART: tuple[tuple[str, tuple[str, ...]], ...] = ()


def part_of(path: str) -> int:
    """The part (0 or 1) of a test file, given relative to the repository root."""
    path = path.replace("\\", "/")
    path = next((files[0] for _, files in ONE_PART if path in files), path)
    if path in _PLACED:
        return _PLACED[path]
    return hashlib.sha256(path.encode("utf-8")).digest()[0] % len(PARTS)


class _Selection:
    def __init__(self, part: str) -> None:
        self.part = part
        self.kept: set[str] = set()
        self.dropped: set[str] = set()

    @pytest.hookimpl(trylast=True)  # after `-m` and `-k`, so that the counts are of what runs
    def pytest_collection_modifyitems(self, config: Any, items: list[Any]) -> None:
        keep, drop = [], []
        for item in items:
            path = item.path.relative_to(config.rootpath).as_posix()
            if part_of(path) == PARTS[self.part]:
                keep.append(item)
                self.kept.add(path)
            else:
                drop.append(item)
                self.dropped.add(path)
        items[:] = keep
        config.hook.pytest_deselected(items=drop)

    def pytest_terminal_summary(self, terminalreporter: Any) -> None:
        terminalreporter.write_line(
            f"{VARIABLE}={self.part}: ran {len(self.kept)} test files, "
            f"deselected {len(self.dropped)} of the other part"
        )


def install(config: Any) -> None:
    """Called from `conftest.pytest_configure`."""
    part = os.environ.get(VARIABLE)
    if part is None:
        return
    if part not in PARTS:
        raise pytest.UsageError(f"{VARIABLE}={part!r}: expected one of {sorted(PARTS)}")
    config.pluginmanager.register(_Selection(part), "ci-parts")
    # A test that starts its own pytest names its nodes; the child must not drop half of them.
    # xdist workers collect by themselves and do need the variable.
    if not getattr(config.option, "numprocesses", None):
        del os.environ[VARIABLE]
