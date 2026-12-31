"""The checks to run before a branch is pushed: lint, pins, counts, generator checks, tests.

    python scripts/prepush.py                  # base: the merge base with origin/main
    python scripts/prepush.py --base main --workers 4 --logs DIR

One line per step (`PASS|FAIL|UNMET name seconds log`, and for pytest the count of skipped tests)
and one `SUMMARY` line with the short HEAD sha; each step's full output is in its log. Every step
runs, also after a failure. The exit code is 1 when a step failed, 3 when none failed and something
was `UNMET`, otherwise 0. `UNMET` means a named prerequisite is absent, so something was not
checked; it is no pass, and the checks concerned are named under it.

The push sends HEAD and the steps read the working tree, so the first and the last step fail when
the two differ.

It catches what otherwise shows only in CI (whole-tree lint, stale identity pins, repository-wide
counts, generated files). It does not replace `scripts/check.sh`: the rest of the suite is not run.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Final

sys.path.insert(0, str(Path(__file__).resolve().parent))

import generator_checks  # noqa: E402

ROOT: Final = Path(__file__).resolve().parents[1]

#: Tests that pin an identity or a surface.
PIN_TESTS: Final = (
    "tests/test_f1_builtin_identity.py",
    "tests/f6/test_structure_v2.py",
    "tests/f6/test_template_run.py",
    "tests/test_perf2_reconstruct.py",
    "tests/test_t08_w2_surface_digest.py",
    "tests/test_m07a_surface_chain.py",
)
#: Tests that count over the whole repository, so that a new file or unit moves them.
COUNT_TESTS: Final = (
    "tests/test_m07a_harvest.py",
    "tests/test_rel_evidence_manifest.py",
    "tests/test_wo_ledger.py",
    "tests/test_generator_checks.py",
    "tests/test_generated_paths.py",
)
#: Tests of what has failed in CI only: surface snapshots, schema fixtures and the git separator,
#: the wheel's record counts, a pin that moves with the version.
SURFACE_TESTS: Final = (
    "tests/test_m02_schemas.py",
    "tests/test_m04_study_job.py",
    "tests/test_t07_w5e_application_results.py",
    "tests/test_x07a_git_show_separator.py",
    "tests/test_rel_wheel_f1_f3.py",
    "tests/test_rel_wheel_f2.py",
    "tests/test_rel_wheel_x17.py",
    "tests/test_rel_wheel_l08.py",
    "tests/x17/test_x17_exposure.py",
)
#: A line that lists files of the repository (one of a test's own temporary folder aside).
SCAN: Final = re.compile(
    r"^(?!.*tmp)(?=.*(?:\.r?glob\(|ls-files|os\.walk\(|\.iterdir\())"
    r".*(?:root|evidence|docs|src|schema|tests|benchmarks|mess)",
    re.IGNORECASE | re.MULTILINE,
)
#: Scanning tests of 15 s and more (2026-12-25, 19 files, 13 min): named in the output, left to CI.
SLOW_SCANS: Final = (
    "tests/test_adr_0002_a1_integers.py",
    "tests/test_f0_corpus_identity.py",
    "tests/test_f8_replay_v2.py",
    "tests/test_m04_prewarm.py",
    "tests/test_m04_study.py",
    "tests/test_rrc_candidates.py",
    "tests/test_s05_envelope.py",
    "tests/test_s10_provider.py",
    "tests/test_s16_test_impact.py",
    "tests/test_t03_contract.py",
    "tests/test_t04_homotopy.py",
    "tests/test_t07_interrupt.py",
    "tests/test_t07_s3_validation.py",
    "tests/test_t07_v17_c3_harness.py",
    "tests/test_t07_w2d_noncanonical.py",
    "tests/test_v03_semantic_roles.py",
    "tests/test_x06_branches.py",
    "tests/w3/test_w3_signals.py",
    "tests/w3/test_w3s1_beta_rows.py",
)
LEDGER_LINES: Final = ("0.7", "0.8")


@dataclass(frozen=True)
class Step:
    name: str
    argv: tuple[str, ...]
    #: The command prints `UNMET<tab>id` rows, as `scripts/generator_checks.py` does.
    rows: bool = False
    #: A pytest run: its count of skipped tests is shown.
    pytest: bool = False
    #: The command's output is short and is shown under the step's row.
    echo: bool = False
    #: A line shown after the step's row.
    note: Callable[[], str] | None = None


@dataclass(frozen=True)
class Result:
    step: Step
    status: str
    seconds: float
    log: Path
    #: Per check of a `rows` step that did not pass: (status, id).
    checks: tuple[tuple[str, str], ...] = ()
    skipped: int | None = None


def environment(root: Path) -> dict[str, str]:
    """One thread per process, the sources of the tree at `root`, this interpreter's tools first,
    and CoolProp required where CI requires it (`.github/workflows/ci.yml`: the Linux legs)."""
    path = os.pathsep.join((str(Path(sys.executable).parent), os.environ.get("PATH", os.defpath)))
    pins = dict.fromkeys(generator_checks.THREADS, "1")
    env = {**os.environ, **pins, "PYTHONPATH": str(root.resolve() / "src"), "PATH": path}
    env.pop("OPENFLOWSHEET_REQUIRE_COOLPROP", None)
    if sys.platform == "linux":
        env["OPENFLOWSHEET_REQUIRE_COOLPROP"] = "1"
    return env


def clean_tree() -> int:
    """1 when the working tree differs from HEAD or holds untracked files; names at most 10."""
    dirty = sorted(generator_checks.tree_state(Path.cwd()))
    for path in dirty[:10]:
        print(path)
    if len(dirty) > 10:
        print(f"and {len(dirty) - 10} more")
    return 1 if dirty else 0


def unmatched(root: Path, base: str) -> str:
    """The changed files that no row of the check list matches (a row with no inputs aside)."""
    try:
        listing = generator_checks.load(root / generator_checks.LIST)
    except (OSError, generator_checks.ListError):
        return "changed files that no row matches: not counted, the list cannot be read"
    rows = [check for check in listing.checks if check.inputs is not None]
    none = sorted(
        path
        for path in generator_checks.changed_paths(root, base)
        if not any(generator_checks.is_due(c, listing.common_inputs, [path]) for c in rows)
    )
    named = [p for p in none if not (p.startswith("docs/") or p.endswith(".md"))]
    line = f"changed files that no row matches: {len(none)}"
    if named:
        more = f" and {len(named) - 20} more" if len(named) > 20 else ""
        line += f"; not documents: {', '.join(named[:20])}{more}"
    return line


def skipped_tests(text: str) -> int | None:
    """The skip count of pytest's closing line; None where the run has no such line."""
    for line in reversed(text.splitlines()):
        if re.search(r" in \d+\.\d+s\b", line):
            found = re.search(r"\b(\d+) skipped\b", line)
            return int(found.group(1)) if found else 0
    return None


def scanning_tests(root: Path) -> list[str]:
    """The pytest files that list files of the repository (`SCAN`) and are in no list above: a new
    document, record or test can fail them although none of its own tests does."""
    listed = {*PIN_TESTS, *COUNT_TESTS, *SURFACE_TESTS, *SLOW_SCANS}
    files = {p.relative_to(root).as_posix(): p for p in (root / "tests").rglob("test_*.py")}
    return sorted(
        name
        for name, path in files.items()
        if name not in listed and SCAN.search(path.read_text(encoding="utf-8"))
    )


def changed_tests(root: Path, base: str) -> list[str]:
    """The pytest files changed since `base` that no other step runs."""
    listed = {*PIN_TESTS, *COUNT_TESTS, *SURFACE_TESTS, *scanning_tests(root)}
    return sorted(
        path
        for path in generator_checks.changed_paths(root, base)
        if path.startswith("tests/")
        and Path(path).name.startswith("test_")
        and path.endswith(".py")
        and path not in listed
        and (root / path).is_file()
    )


def plan(root: Path, base: str, workers: int, logs: Path) -> list[Step]:
    python = sys.executable

    def pytest(name: str, args: Sequence[str], note: Callable[[], str] | None = None) -> Step:
        temp = f"--basetemp={scratch(logs, name)}"
        argv = (python, "-m", "pytest", "-q", "-rsfE", temp, *args)
        return Step(name, argv, pytest=True, note=note)

    def clean(name: str) -> Step:
        return Step(name, (python, str(Path(__file__).resolve()), "--clean-tree"), echo=True)

    generators = (python, "scripts/generator_checks.py", "--affected", base)
    generators += ("--workers", str(workers), "--logs", str(logs / "generators.d"))
    steps = [
        clean("clean-tree"),
        Step("ruff-check", ("ruff", "check", ".")),
        Step("ruff-format", ("ruff", "format", "--check", ".")),
        Step("mypy", ("mypy",)),
        Step("registry-builtin", (python, "scripts/registry_builtin.py", "--check")),
        pytest("collect-tests", ("--collect-only",)),
        pytest("pin-tests", PIN_TESTS),
        pytest("count-tests", COUNT_TESTS),
        pytest("surface-tests", SURFACE_TESTS),
        pytest(
            "scanning-tests",
            scanning_tests(root),
            lambda: f"not run, 15 s and more each: {', '.join(SLOW_SCANS)}",
        ),
        *(
            Step(f"wo-ledger-{line}", (python, "scripts/wo_ledger.py", "--check", "--line", line))
            for line in LEDGER_LINES
        ),
        Step("generators", generators, rows=True, note=lambda: unmatched(root, base)),
    ]
    tests = changed_tests(root, base)
    if tests:
        steps.append(pytest("changed-tests", tests))
    web = sorted(p.relative_to(root).as_posix() for p in root.glob("tests/web/*.test.mjs"))
    if web:
        steps.append(Step("web-tests", ("node", "--test", *web)))
    steps.append(clean("clean-tree-end"))
    return steps


def scratch(logs: Path, name: str) -> Path:
    """Where the tests of a pytest step write; removed when the step ends."""
    return logs / f"tmp-{name}"


def remove_scratch(folder: Path) -> None:
    """Remove a step's test files, read-only folders too: about 41,000 files a run, which filled
    `/tmp`. The log says what failed; what cannot be removed stays and fails nothing."""
    for path, _, _ in os.walk(folder):
        os.chmod(path, stat.S_IRWXU)
    shutil.rmtree(folder, ignore_errors=True)


def execute(step: Step, root: Path, logs: Path, env: Mapping[str, str]) -> Result:
    log = logs / f"{step.name}.log"
    started = time.monotonic()
    with log.open("wb") as out:
        try:
            code = subprocess.run(
                step.argv,
                cwd=root,
                env=dict(env),
                stdin=subprocess.DEVNULL,
                stdout=out,
                stderr=subprocess.STDOUT,
            ).returncode
        except OSError as error:
            out.write(f"cannot run {step.argv[0]}: {error}\n".encode())
            code = 127
        finally:
            remove_scratch(scratch(logs, step.name))
    seconds = time.monotonic() - started
    text = log.read_text(encoding="utf-8", errors="replace")
    checks: list[tuple[str, str]] = []
    if step.rows:
        for line in text.splitlines():
            status, _, rest = line.partition("\t")
            if status in ("FAIL", "UNMET"):
                checks.append((status, rest.partition("\t")[0]))
    unmet = any(status == "UNMET" for status, _ in checks)
    status = "FAIL" if code else "UNMET" if unmet else "PASS"
    skipped = skipped_tests(text) if step.pytest else None
    return Result(step, status, seconds, log, tuple(dict.fromkeys(checks)), skipped)


def show(result: Result) -> None:
    skipped = "" if result.skipped is None else f" {result.skipped} skipped"
    print(f"{result.status} {result.step.name} {result.seconds:.1f} {result.log}{skipped}")
    if result.step.echo:
        for line in result.log.read_text(encoding="utf-8", errors="replace").splitlines():
            print(f"  {line}")
    for status, name in result.checks:
        print(f"  {status} check {name}")
    if result.step.note:
        print(f"  {result.step.note()}")
    sys.stdout.flush()


def run(steps: Sequence[Step], root: Path, logs: Path) -> int:
    """Run every step in order, print the rows and the summary; return the exit code."""
    env = environment(root)
    command = ["git", "-C", str(root), "rev-parse", "--short", "HEAD"]
    head = subprocess.run(command, capture_output=True, text=True).stdout.strip() or "unknown"
    results = []
    for step in steps:
        results.append(execute(step, root, logs, env))
        show(results[-1])
    count = {s: sum(r.status == s for r in results) for s in ("PASS", "FAIL", "UNMET")}
    total = sum(r.seconds for r in results)
    rest = total - sum(r.seconds for r in results if r.step.name == "generators")
    print(
        f"SUMMARY prepush: HEAD {head}, {count['PASS']} PASS, {count['FAIL']} FAIL, "
        f"{count['UNMET']} UNMET of {len(results)} steps, {total:.0f} s "
        f"({rest:.0f} s without generators), logs {logs}"
    )
    return 1 if count["FAIL"] else 3 if count["UNMET"] else 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument(
        "--base", help="revision to compare with (default: merge base, origin/main)"
    )
    parser.add_argument("--workers", type=int, default=2, help="workers of the generator checks")
    parser.add_argument("--logs", type=Path, help="log directory (default: a new temporary one)")
    parser.add_argument("--clean-tree", action="store_true", help="only the step of that name")
    args = parser.parse_args(argv)
    if args.clean_tree:
        return clean_tree()
    if args.workers < 1:
        parser.error("--workers is at least 1")
    base = args.base
    if base is None:
        command = ["git", "-C", str(ROOT), "merge-base", "HEAD", "origin/main"]
        base = subprocess.run(command, capture_output=True, check=True, text=True).stdout.strip()
    logs = (args.logs or Path(tempfile.mkdtemp(prefix="prepush-"))).resolve()
    logs.mkdir(parents=True, exist_ok=True)
    return run(plan(ROOT, base, args.workers, logs), ROOT, logs)


if __name__ == "__main__":
    sys.exit(main())
