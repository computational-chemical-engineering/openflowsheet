"""LINE07 SL-19: `scripts/slice_e2e.py`, the slice exit's harness (S-1 to S-8), without a full run.

The script itself is run by `.claude/skills/line07/run.sh sl19-e2e python scripts/slice_e2e.py
--work <dir>` (about four minutes: it builds the wheel and solves FB-04 several times). This test
holds what a fast check can: the argument parsing, the line and summary formats `run.sh` and CI
read, that the module imports nothing of `openflowsheet` at the top level (its workers import it
lazily, in the tree under test), that its S-8 table is `tests/test_f8_v2_public.py`'s, and that a
`--work` inside the tree is refused before anything is written.
"""

from __future__ import annotations

import ast
import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType
from typing import Final

import pytest

ROOT: Final = Path(__file__).resolve().parents[1]
SCRIPT: Final = ROOT / "scripts" / "slice_e2e.py"


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("slice_e2e_under_test", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # `@dataclass` resolves its module by name
    spec.loader.exec_module(module)
    return module


slice_e2e = _load()


def test_the_defaults_are_a_fresh_scratch_and_all_eight_checks() -> None:
    arguments = slice_e2e.parse_arguments([])
    assert (arguments.work, arguments.only, arguments.site, arguments.worker) == (
        None,
        None,
        None,
        None,
    )
    assert slice_e2e.CHECK_IDS == tuple(f"S-{n}" for n in range(1, 9))


def test_work_and_only_are_parsed() -> None:
    arguments = slice_e2e.parse_arguments(["--work", "/tmp/x", "--only", "S-1, S-5"])
    assert arguments.work == Path("/tmp/x")
    assert arguments.only == ["S-1", "S-5"]


def test_the_case_selection_is_parsed_and_summarised_over_s1_and_s5() -> None:
    """X08-WO3 (X08.A25): `--case x08-decanter`; no `--case` keeps the eight checks."""
    assert slice_e2e.parse_arguments(["--case", "x08-decanter"]).case == "x08-decanter"
    assert slice_e2e.parse_arguments([]).case is None
    for argv in (["--case", "x08-other"], ["--case", "x08-decanter", "--only", "S-1"]):
        with pytest.raises(SystemExit):
            slice_e2e.parse_arguments(argv)
    summary = slice_e2e.format_case_summary
    assert summary("x08-decanter", [True, True]) == "SUMMARY slice_e2e x08-decanter PASS 2/2"
    assert summary("x08-decanter", [True, False]) == "SUMMARY slice_e2e x08-decanter FAIL 1/2"
    assert summary("x08-decanter", [True]) == "SUMMARY slice_e2e x08-decanter FAIL 1/2"


def test_an_unknown_check_is_refused() -> None:
    with pytest.raises(SystemExit):
        slice_e2e.parse_arguments(["--only", "S-9"])


def test_a_check_line_is_one_line_with_its_verdict_first() -> None:
    assert slice_e2e.format_line("S-3", True, "1 passed\n 0 failed") == "S-3 PASS 1 passed 0 failed"
    assert slice_e2e.format_line("S-4", False, "x").startswith("S-4 FAIL ")


def test_the_summary_is_pass_only_when_all_eight_ran_and_passed() -> None:
    assert slice_e2e.format_summary([True] * 8) == "SUMMARY slice_e2e PASS 8/8"
    assert slice_e2e.format_summary([True] * 7 + [False]) == "SUMMARY slice_e2e FAIL 7/8"
    # A development subset is never a PASS, however it ran.
    assert slice_e2e.format_summary([True, True]) == "SUMMARY slice_e2e FAIL 2/8"
    assert slice_e2e.format_summary([]) == "SUMMARY slice_e2e FAIL 0/8"


def test_the_module_imports_nothing_of_openflowsheet_at_the_top_level() -> None:
    tree = ast.parse(SCRIPT.read_text(encoding="utf-8"))
    imported = {
        (node.module or "") if isinstance(node, ast.ImportFrom) else alias.name
        for node in tree.body
        if isinstance(node, ast.Import | ast.ImportFrom)
        for alias in (node.names if isinstance(node, ast.Import) else [None])
    }
    assert not [name for name in imported if name.split(".")[0] == "openflowsheet"]


def test_the_s8_table_is_the_public_suites() -> None:
    """§12.5.3's four refusal rows (DECISION LINE07-X08-R3-S8): the path and the strings, in the
    order `S8_PATHS` states them."""
    import test_f8_v2_public as public

    ours = [(path, strings) for _, path, strings in slice_e2e.S8_ROWS.values()]
    theirs = [(path, strings) for _, path, strings in public.S8_PATHS.values()]
    assert ours == theirs
    assert len(ours) == 4


def test_the_registered_tolerances_are_fb04_registration_section_4() -> None:
    assert slice_e2e.TOLERANCES == {"beta": 1e-10, "h": 1e-5, "T": 3e-9, "W_rel": 1e-9}
    reference = json.loads((slice_e2e.FB04 / "reference.json").read_text(encoding="utf-8"))
    assert {"outlet", "W"} <= set(reference)


def test_every_worker_the_checks_call_is_registered() -> None:
    assert set(slice_e2e.WORKERS) == {
        "admission",
        "outlet",
        "native",
        "reproduce",
        "s6write",
        "r0compare",
        "x08records",
    }


def test_a_work_directory_inside_the_tree_is_refused_before_anything_is_written() -> None:
    inside = ROOT / "slice-e2e-never-created"
    arguments = slice_e2e.parse_arguments(["--work", str(inside)])
    assert slice_e2e.execute(arguments) == 2
    assert not inside.exists()
