"""The checks to run before a branch is pushed: lint, pins, counts, generator checks, tests.

    python scripts/prepush.py                  # base: the merge base with origin/main
    python scripts/prepush.py --base main --workers 4 --logs DIR

One line per step (`PASS|FAIL|UNMET name seconds log`) and one `SUMMARY` line; each step's full
output is in its log. Every step runs, also after a failure; the exit code is 1 when a step failed.
`UNMET` means a named prerequisite is absent, so something was not checked; it is no pass, and the
checks concerned are named under it.

It catches what otherwise shows only in CI (whole-tree lint, stale identity pins, repository-wide
counts, generated files). It does not replace `scripts/check.sh`: the rest of the suite is not run.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tempfile
import time
from collections.abc import Mapping, Sequence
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
)
LEDGER_LINES: Final = ("0.7", "0.8")


@dataclass(frozen=True)
class Step:
    name: str
    argv: tuple[str, ...]
    #: The command prints `UNMET<tab>id` rows, as `scripts/generator_checks.py` does.
    rows: bool = False


@dataclass(frozen=True)
class Result:
    step: Step
    status: str
    seconds: float
    log: Path
    #: Per check of a `rows` step that did not pass: (status, id).
    checks: tuple[tuple[str, str], ...] = ()


def environment() -> dict[str, str]:
    """One thread per process, the sources of this tree, this interpreter's tools first."""
    path = os.pathsep.join((str(Path(sys.executable).parent), os.environ.get("PATH", os.defpath)))
    pins = dict.fromkeys(generator_checks.THREADS, "1")
    return {**os.environ, **pins, "PYTHONPATH": "src", "PATH": path}


def changed_tests(root: Path, base: str) -> tuple[list[str], list[str]]:
    """The pytest and node test files changed since `base` that no other step runs."""
    listed = {*PIN_TESTS, *COUNT_TESTS}
    changed = sorted(
        path
        for path in generator_checks.changed_paths(root, base)
        if path.startswith("tests/") and path not in listed and (root / path).is_file()
    )
    python = [p for p in changed if Path(p).name.startswith("test_") and p.endswith(".py")]
    node = [p for p in changed if p.startswith("tests/web/") and p.endswith(".test.mjs")]
    return python, node


def plan(root: Path, base: str, workers: int, logs: Path) -> list[Step]:
    python = sys.executable

    def pytest(name: str, files: Sequence[str]) -> Step:
        temp = f"--basetemp={logs / f'tmp-{name}'}"
        return Step(name, (python, "-m", "pytest", "-q", "-rsfE", temp, *files))

    generators = (python, "scripts/generator_checks.py", "--affected", base)
    generators += ("--workers", str(workers), "--logs", str(logs / "generators.d"))
    steps = [
        Step("ruff-check", ("ruff", "check", ".")),
        Step("ruff-format", ("ruff", "format", "--check", ".")),
        Step("mypy", ("mypy",)),
        Step("registry-builtin", (python, "scripts/registry_builtin.py", "--check")),
        pytest("pin-tests", PIN_TESTS),
        pytest("count-tests", COUNT_TESTS),
        *(
            Step(f"wo-ledger-{line}", (python, "scripts/wo_ledger.py", "--check", "--line", line))
            for line in LEDGER_LINES
        ),
        Step("generators", generators, rows=True),
    ]
    tests, web = changed_tests(root, base)
    if tests:
        steps.append(pytest("changed-tests", tests))
    if web:
        steps.append(Step("changed-web-tests", ("node", "--test", *web)))
    return steps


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
    seconds = time.monotonic() - started
    checks: list[tuple[str, str]] = []
    if step.rows:
        for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
            status, _, rest = line.partition("\t")
            if status in ("FAIL", "UNMET"):
                checks.append((status, rest.partition("\t")[0]))
    unmet = any(status == "UNMET" for status, _ in checks)
    status = "FAIL" if code else "UNMET" if unmet else "PASS"
    return Result(step, status, seconds, log, tuple(dict.fromkeys(checks)))


def show(result: Result) -> None:
    print(f"{result.status} {result.step.name} {result.seconds:.1f} {result.log}")
    for status, name in result.checks:
        print(f"  {status} check {name}")
    sys.stdout.flush()


def run(steps: Sequence[Step], root: Path, logs: Path) -> int:
    """Run every step in order, print the rows and the summary; 1 when a step failed."""
    env = environment()
    results = []
    for step in steps:
        results.append(execute(step, root, logs, env))
        show(results[-1])
    count = {s: sum(r.status == s for r in results) for s in ("PASS", "FAIL", "UNMET")}
    total = sum(r.seconds for r in results)
    rest = total - sum(r.seconds for r in results if r.step.name == "generators")
    print(
        f"SUMMARY prepush: {count['PASS']} PASS, {count['FAIL']} FAIL, {count['UNMET']} UNMET "
        f"of {len(results)} steps, {total:.0f} s ({rest:.0f} s without generators), logs {logs}"
    )
    return 1 if count["FAIL"] else 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument(
        "--base", help="revision to compare with (default: merge base, origin/main)"
    )
    parser.add_argument("--workers", type=int, default=2, help="workers of the generator checks")
    parser.add_argument("--logs", type=Path, help="log directory (default: a new temporary one)")
    args = parser.parse_args(argv)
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
