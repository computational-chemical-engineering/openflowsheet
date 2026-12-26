"""One leg of the CI job `environments`: the `nlp` environment built and judged on this machine
(X07b design sections 5 to 7, gates G5 and G6).

    python scripts/environments_leg.py STEP --work DIR --report DIR

Each step of the job is one call, and `all` runs them in order, as the job does on GitHub; a step
that fails does not stop the later ones, and the exit status is 1 if any failed.

- `build`: `python -m openflowsheet.environments build nlp --project none`, and the test runner of
  `benchmarks/m03/nlp-test.lock` in a folder of its own;
- `verify`: the environment is its locks';
- `probe`: which modules import there, what they load, what `audited_solver` says. On Windows also
  without conda's folders on PATH, which is recorded and not judged;
- `tests`: the modules with `nlp`-marked tests, but for M05's, one process each, so that a crash
  costs one module; nothing may fail or be skipped;
- `runs`: NLP-1 four times on one thread, verified and bitwise equal but for the wall times (G5).
  NLP-INF is solved once for the record;
- `inventory`: the licence record is made and written, and compared with the committed one (G6). It
  fails on a platform without a committed record: the record it wrote is the one to review.

`--work` holds the environment, its downloads and the tests' folders; keep its path short, for
Windows. `--report` holds what the job uploads: a log, a verdict per step, the JUnit files, the
probe, the solves' reports and the inventory's record. The solver is refused on a platform that is
not admitted, so the environment's interpreters get `scripts/unadmitted` on their path; its
`sitecustomize.py` says what that does and how a report shows it.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import traceback
import xml.etree.ElementTree as ElementTree
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

ROOT: Final = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

from environment_inventory import activated_path  # noqa: E402

from openflowsheet import _platform  # noqa: E402
from openflowsheet.environments import RECORD_PATH, layout  # noqa: E402
from openflowsheet.run.manifest import THREAD_VARIABLES  # noqa: E402

CHILD: Final = ROOT / "scripts" / "environments_child.py"
TEST_LOCK: Final = ROOT / "benchmarks" / "m03" / "nlp-test.lock"
#: The slowest first, for two at a time. `tests/test_x07b_environments_leg.py` holds the list
#: against the marks.
MODULES: Final = (
    "test_opt_cost_lca_nlp",
    "test_opt_job_nlp",
    "test_opt_benchmarks_nlp",
    "test_m03_nlp_greybox",
    "test_opt_replay_nlp",
    "test_x06_solve_policies",
    "test_f2_amendment9",
    "test_e01_b_nlp",
    "test_e01_integration",
)
RUNS: Final = 4
VERIFIED: Final = "KKT_POINT_VERIFIED"
#: Unset for every solve: the recorded documents were made so (DECISION X07B-2-11).
UNSET: Final = frozenset({"MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"})
#: The modules that rerun a record and compare. ADR 0007 F4: a thread variable that is not set is
#: unknown, and unknown is never an exact replay, the only one a platform outside the registered
#: pair has. So here all three are set before the interpreter starts, as in the job `check`.
REPLAYS: Final = frozenset({"test_opt_replay_nlp", "test_x06_solve_policies"})
#: The records of the tests' optimisations that are uploaded, from the tests' own folders.
KEPT: Final = "optimization-report.json"
#: The folder in which a test leaves the documents it compared with committed ones.
EMITTED: Final = "emitted"
TIMED_OUT: Final = 124


@dataclass(frozen=True)
class Leg:
    work: Path
    report: Path
    platform_id: str

    @property
    def prefix(self) -> Path:
        return self.work / "env"

    @property
    def tools(self) -> Path:
        return self.work / "tools"

    @property
    def python(self) -> str:
        return str(layout.interpreter(self.prefix, "nlp", self.platform_id))


def nlp_variables(
    leg: Leg, environ: Mapping[str, str], *, activated: bool = True
) -> dict[str, str]:
    """The variables of the environment's interpreters, those of `scripts/m03_nlp_check.sh`: one
    OpenMP thread, no user site. Text files are read as UTF-8, and on Windows the packages' DLLs
    are on PATH, as conda's activation puts them."""
    kept = {
        name: value
        for name, value in environ.items()
        if name.upper() not in UNSET and not name.upper().startswith(("PYTHON", "PYTEST"))
    }
    if activated and leg.platform_id.startswith("windows-"):
        kept["PATH"] = activated_path(leg.prefix, kept.get("PATH", ""))
    folders = (ROOT / "src", leg.tools, ROOT / "scripts" / "unadmitted")
    return kept | {
        "OMP_NUM_THREADS": "1",
        "PYTHONNOUSERSITE": "1",
        "PYTHONUTF8": "1",
        "PYTHONPATH": os.pathsep.join(str(folder) for folder in folders),
        "PYOMO_CONFIG_DIR": str(leg.prefix / "share" / "pyomo"),
        # The hand models of `test_opt_cost_lca_nlp` need mpmath, which this interpreter has.
        "OPENFLOWSHEET_HAND_PYTHON": sys.executable,
    }


def call(
    leg: Leg, log: str, command: Sequence[str | Path], *, seconds: float, environ: Mapping[str, str]
) -> int:
    """One command, its output in the report's `log`; the end of the log is shown if it fails."""
    path = leg.report / "logs" / f"{log}.log"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as output:
        try:
            status = subprocess.run(
                [str(part) for part in command], cwd=ROOT, env=dict(environ), check=False,
                stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT, timeout=seconds,
            ).returncode  # fmt: skip
        except subprocess.TimeoutExpired:
            status = TIMED_OUT
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    print(f"--- {log}: exit {status}", *lines[-40 if status else -3 :], sep="\n", flush=True)
    return status


def _in_environment(
    leg: Leg, log: str, *arguments: str | Path, seconds: float = 240, activated: bool = True
) -> list[str]:
    """`CHILD` in the environment's interpreter; its failure as a problem."""
    environ = nlp_variables(leg, os.environ, activated=activated)
    status = call(leg, log, [leg.python, CHILD, *arguments], seconds=seconds, environ=environ)
    return [f"{log}: exit {status}"] if status else []


# -- the steps: each returns its problems ---------------------------------------------------------


def _environments(leg: Leg, log: str, *arguments: str | Path, seconds: float) -> list[str]:
    environ = dict(os.environ) | {"PYTHONPATH": str(ROOT / "src")}
    command = [sys.executable, "-m", "openflowsheet.environments", *arguments]
    status = call(leg, log, command, seconds=seconds, environ=environ)
    return [f"{log}: exit {status}"] if status else []


def build(leg: Leg) -> list[str]:
    cache = leg.work / "cache"
    problems = _environments(
        leg, "build", "build", "nlp", "--prefix", leg.prefix, "--cache", cache, "--project", "none",
        seconds=420,
    )  # fmt: skip
    if problems:
        return problems
    shutil.copyfile(leg.prefix / RECORD_PATH, leg.report / "environment.json")
    options = ("--no-deps", "--no-cache-dir", "--require-hashes", "--only-binary=:all:")
    pip: list[str | Path] = [
        leg.python,
        "-I",
        "-m",
        "pip",
        "install",
        *options,
        "--target",
        leg.tools,
    ]
    environ = nlp_variables(leg, os.environ)
    status = call(leg, "test-tools", [*pip, "-r", TEST_LOCK], seconds=120, environ=environ)
    return [f"test-tools: exit {status}"] if status else []


def verify(leg: Leg) -> list[str]:
    return _environments(leg, "verify", "verify", leg.prefix, seconds=60)


def probe(leg: Leg) -> list[str]:
    if leg.platform_id.startswith("windows-"):
        out = leg.report / "probe-not-activated.json"
        _in_environment(leg, "probe-not-activated", "probe", out, seconds=80, activated=False)
    return _in_environment(leg, "probe", "probe", leg.report / "probe.json", seconds=80)


def junit_problems(path: Path) -> list[str]:
    """What a JUnit file has beside passed tests: a failure, an error, a skipped test, no test."""
    try:
        suites = list(ElementTree.parse(path).getroot().iter("testsuite"))
    except (OSError, ElementTree.ParseError) as error:
        return [f"no JUnit file: {type(error).__name__}"]
    counts = {
        name: sum(int(suite.get(name, 0)) for suite in suites)
        for name in ("tests", "failures", "errors", "skipped")
    }
    problems = [f"{count} {name}" for name, count in counts.items() if name != "tests" and count]
    print(f"{path.stem}: {counts['tests']} tests", *problems)
    return problems if counts["tests"] else ["no test ran"]


def _keep_reports(folder: Path, target: Path) -> None:
    """The optimisation reports a module's tests wrote, one file each, without equal ones."""
    texts = {path.read_bytes() for path in sorted(folder.rglob(KEPT)) if path.is_file()}
    for text in texts:
        target.mkdir(parents=True, exist_ok=True)
        name = f"{hashlib.sha256(text).hexdigest()[:12]}.json"
        (target / name).write_bytes(text)


def _keep_emitted(folder: Path, target: Path) -> None:
    """The documents a module's tests made and compared, whatever the verdict, under their names."""
    for path in sorted(folder.rglob(f"{EMITTED}/*.json")):
        target.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target / path.name)


def run_module(leg: Leg, module: str) -> list[str]:
    junit = leg.report / "junit" / f"{module}.xml"
    junit.parent.mkdir(parents=True, exist_ok=True)
    junit.unlink(missing_ok=True)
    folder = leg.work / "t" / str(MODULES.index(module))
    folder.parent.mkdir(parents=True, exist_ok=True)
    options = ["-vv", "-rsfE", "-p", "no:cacheprovider", "-m", "nlp", f"--basetemp={folder}"]
    command = [leg.python, "-m", "pytest", *options, f"--junitxml={junit}", f"tests/{module}.py"]
    environ = nlp_variables(leg, os.environ)
    if module in REPLAYS:
        environ |= dict.fromkeys(THREAD_VARIABLES, "1")
    status = call(leg, module, command, seconds=420, environ=environ)
    _keep_reports(folder, leg.report / "optimisations" / module)
    _keep_emitted(folder, leg.report / EMITTED)
    problems = junit_problems(junit)
    if status and not problems:
        problems = [f"exit {status}"]
    return [f"{module}: {problem}" for problem in problems]


def tests(leg: Leg) -> list[str]:
    with ThreadPoolExecutor(max_workers=2) as pool:
        found = list(pool.map(lambda module: run_module(leg, module), MODULES))
    return [problem for problems in found for problem in problems]


def without_times(document: Any) -> Any:
    """The document without its measured wall times."""
    if isinstance(document, dict):
        kept = {name: value for name, value in document.items() if name != "wall_time_s"}
        return {name: without_times(value) for name, value in kept.items()}
    return [without_times(item) for item in document] if isinstance(document, list) else document


def leaves(document: Any, where: str = "report") -> dict[str, str]:
    """Each value of a document by its place, a float by its shortest exact text."""
    items: list[tuple[Any, Any]] = []
    if isinstance(document, dict):
        items = list(document.items())
    elif isinstance(document, list):
        items = list(enumerate(document))
    found = {} if items else {where: repr(document)}
    for name, value in items:
        found |= leaves(value, f"{where}.{name}")
    return found


def run_differences(first: Any, other: Any) -> list[str]:
    """Where two reports differ, but for the wall times."""
    a, b = leaves(without_times(first)), leaves(without_times(other))
    places = [place for place in a.keys() | b.keys() if a.get(place) != b.get(place)]
    return [f"{place}: {a.get(place)} against {b.get(place)}" for place in sorted(places)]


def _solved(leg: Leg, name: str, problem: str, *log: Path) -> tuple[Any, list[str]]:
    out = leg.report / f"{name}.json"
    out.unlink(missing_ok=True)
    problems = _in_environment(leg, name, "solve", problem, out, *log, seconds=90)
    if not out.is_file():
        return None, problems or [f"{name}: no report"]
    report = json.loads(out.read_text(encoding="utf-8"))["report"]
    for index, start in enumerate(report["starts"]):
        measured = f"Ipopt {start['ipopt_status']}, {start['iterations']} iterations"
        print(f"{name} start {index}: {start['classification']}, {measured}")
    return report, problems


def runs(leg: Leg) -> list[str]:
    solved = [_solved(leg, f"nlp-1-run-{n}", "NLP-1") for n in range(1, RUNS + 1)]
    problems = [problem for _, found in solved for problem in found]
    reports = [report for report, _ in solved if report is not None]
    for number, report in enumerate(reports, 1):
        if report["status"] != VERIFIED:
            problems.append(f"run {number} ended {report['status']}: {report['reasons']}")
        differences = run_differences(reports[0], report)
        problems += [f"run 1 against run {number}: {line}" for line in differences]
    if len(reports) == RUNS and not problems:
        print(f"{RUNS} runs of NLP-1 are bitwise equal but for the wall times")
    return problems + _infeasible(leg)


def _infeasible(leg: Leg) -> list[str]:
    """NLP-INF twice, the second time with Ipopt's log of each start in the report: printing must
    change nothing."""
    plain, problems = _solved(leg, "nlp-inf", "NLP-INF")
    log = leg.report / "logs" / "nlp-inf-ipopt"
    logged, found = _solved(leg, "nlp-inf-logged", "NLP-INF", log)
    problems += found
    if plain is not None and logged is not None:
        problems += [f"with Ipopt's log: {line}" for line in run_differences(plain, logged)]
    return problems


def inventory(leg: Leg) -> list[str]:
    out = leg.report / f"nlp-inventory-{leg.platform_id}.json"
    out.unlink(missing_ok=True)
    return _in_environment(leg, "inventory", "inventory", leg.prefix, out, seconds=330)


STEPS: Final[Mapping[str, Callable[[Leg], list[str]]]] = {
    "build": build,
    "verify": verify,
    "probe": probe,
    "tests": tests,
    "runs": runs,
    "inventory": inventory,
}


# -- the command ----------------------------------------------------------------------------------


def judge(leg: Leg, name: str) -> bool:
    """One step, its verdict printed and written. An exception is a failure of that step only."""
    print(f"=== {name} ({leg.platform_id}) ===", flush=True)
    try:
        problems = STEPS[name](leg)
    except Exception:  # the later steps still run
        problems = [traceback.format_exc()]
    verdict = f"{name} on {leg.platform_id}: {'FAILED' if problems else 'PASS'}"
    text = "\n".join([verdict, *problems])
    print(text, flush=True)
    (leg.report / f"{name}.txt").write_text(text + "\n", encoding="utf-8", newline="\n")
    return not problems


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("step", choices=[*STEPS, "all"])
    parser.add_argument("--work", type=Path, required=True, help="the environment goes here")
    parser.add_argument("--report", type=Path, required=True, help="what the job uploads")
    arguments = parser.parse_args(argv)
    platform_id = _platform.platform_id()
    if platform_id is None:
        parser.error("the machine has no platform id, so there is no environment for it")
    report = arguments.report.resolve()
    report.mkdir(parents=True, exist_ok=True)
    leg = Leg(arguments.work.resolve(), report, platform_id)
    names = list(STEPS) if arguments.step == "all" else [arguments.step]
    passed = [judge(leg, name) for name in names]
    return 0 if all(passed) else 1


if __name__ == "__main__":
    sys.exit(main())
