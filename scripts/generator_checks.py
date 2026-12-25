"""Run the reviewed generator checks of `scripts/generator_checks.yaml`.

    python scripts/generator_checks.py --all --workers 4      # every check
    python scripts/generator_checks.py --affected main        # the checks a change makes due
    python scripts/generator_checks.py --id x10g_reference    # one check (repeatable)
    python scripts/generator_checks.py --affected main --list # show the selection, run nothing

Per check one row, `PASS`, `FAIL` or `UNMET` (a named prerequisite is absent, so nothing was
checked), and one `SUMMARY` line at the end. The exit code is 1 when a check failed, 2 when the list
or the command line is wrong, otherwise 0; read the UNMET count too, it is not a pass. The list says
what each field means.

Every check runs in the repository root with one thread per process, `PYTHONPATH` = `src`, the root
and `scripts`, and a `TMPDIR` of its own; its output goes to `<log directory>/<id>.log`. It runs in
a process group of its own, and a timeout or an interrupted run ends the whole group.

`--affected BASE` selects the checks a changed file matches, and the checks whose row is new or
differs from the list at BASE; where BASE has no list, all of them.

A check only reads the tree. One that leaves `git status --porcelain` changed is a FAIL, so do not
edit the tree during a run. With several workers a change can belong to any check that was running
when it appeared: those are run again, alone, and the one that changes the tree again fails. When
none does, all of them fail, because the change is real and nothing clears any of them.
"""

from __future__ import annotations

import argparse
import contextlib
import functools
import glob
import importlib.util
import os
import re
import signal
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Final

import yaml

ROOT: Final = Path(__file__).resolve().parents[1]
LIST: Final = "scripts/generator_checks.yaml"
THREADS: Final = ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS")
TOP_KEYS: Final = {"version", "common_inputs", "requires", "checks", "not_a_check"}
CHECK_KEYS: Final = {"id", "argv", "env", "requires", "outputs", "inputs", "cost_s", "expect"}
PROBE_KINDS: Final = {"module", "path"}
#: A check is stopped after this many times its measured cost, and never before the floor.
TIMEOUT_FACTOR: Final = 10
TIMEOUT_FLOOR_S: Final = 900

#: What `git status` says of each path that differs from HEAD, with the file's size and mtime.
Tree = dict[str, tuple[Any, ...]]


class ListError(ValueError):
    """The list of checks breaks its own schema."""


@dataclass(frozen=True)
class Check:
    id: str
    argv: tuple[str, ...]
    env: Mapping[str, str]
    requires: tuple[str, ...]
    outputs: tuple[str, ...]
    inputs: tuple[str, ...] | None
    cost_s: float


@dataclass(frozen=True)
class Listing:
    common_inputs: tuple[str, ...]
    requires: Mapping[str, Mapping[str, str]]
    checks: tuple[Check, ...]
    not_a_check: Mapping[str, str]


@dataclass(frozen=True)
class Result:
    check: Check
    status: str
    seconds: float = 0.0
    note: str = ""


# -- the list --------------------------------------------------------------------------------------


def _strings(value: Any) -> bool:
    return isinstance(value, list) and all(isinstance(v, str) and v for v in value)


def _check_problems(row: Mapping[str, Any], requires: Mapping[str, Any]) -> list[str]:
    if set(row) != CHECK_KEYS:
        return [f"keys differ from {sorted(CHECK_KEYS)}: {sorted(set(row) ^ CHECK_KEYS)}"]
    env, cost = row["env"], row["cost_s"]
    rules = {
        "argv is [python, script, ...]": _strings(row["argv"])
        and len(row["argv"]) > 1
        and row["argv"][0] == "python",
        "env maps strings to strings": isinstance(env, dict)
        and all(isinstance(x, str) for pair in env.items() for x in pair),
        "requires names listed prerequisites": _strings(row["requires"])
        and set(row["requires"]) <= set(requires),
        "outputs is a list of paths": _strings(row["outputs"]),
        "inputs is null or a non-empty list of globs": row["inputs"] is None
        or (_strings(row["inputs"]) and bool(row["inputs"])),
        "cost_s is a positive number": isinstance(cost, int | float) and cost > 0,
        "expect is 0": row["expect"] == 0 and not isinstance(row["expect"], bool),
    }
    return [rule for rule, holds in rules.items() if not holds]


def _probe_problems(requires: Mapping[str, Any]) -> list[str]:
    return [
        f"requires.{name}: needs `what` and one probe of {sorted(PROBE_KINDS)}"
        for name, probe in requires.items()
        if "what" not in probe or len(set(probe) & PROBE_KINDS) != 1 or len(probe) != 2
    ]


def problems(document: Mapping[str, Any]) -> list[str]:
    """What is wrong with the list, one line each."""
    if set(document) != TOP_KEYS or document["version"] != 1:
        return [f"the top level is version 1 with {sorted(TOP_KEYS)}"]
    found = _probe_problems(document["requires"])
    ids = [str(row.get("id")) for row in document["checks"]]
    found += [f"{i}: listed twice" for i in sorted({i for i in ids if ids.count(i) > 1})]
    for name, row in zip(ids, document["checks"], strict=True):
        found += [f"{name}: {p}" for p in _check_problems(row, document["requires"])]
    found += [
        f"not_a_check.{script}: no reason"
        for script, reason in document["not_a_check"].items()
        if not isinstance(reason, str) or not reason.strip()
    ]
    return found


def _check(row: Mapping[str, Any]) -> Check:
    return Check(
        id=row["id"],
        argv=tuple(row["argv"]),
        env=row["env"],
        requires=tuple(row["requires"]),
        outputs=tuple(row["outputs"]),
        inputs=None if row["inputs"] is None else tuple(row["inputs"]),
        cost_s=float(row["cost_s"]),
    )


def load(path: Path) -> Listing:
    document = yaml.safe_load(path.read_text(encoding="utf-8"))
    found = problems(document)
    if found:
        raise ListError("; ".join(found))
    checks = tuple(_check(row) for row in document["checks"])
    return Listing(
        tuple(document["common_inputs"]), document["requires"], checks, document["not_a_check"]
    )


# -- selection -------------------------------------------------------------------------------------


def _git(root: Path, command: str, *args: str) -> list[str]:
    command_line = ["git", "--no-optional-locks", "-C", str(root), command, "-z", *args]
    out = subprocess.run(command_line, capture_output=True, check=True).stdout
    return [os.fsdecode(part) for part in out.split(b"\0") if part]


def changed_paths(root: Path, base: str) -> set[str]:
    """The paths that differ between `base` and the working tree, untracked files included."""
    return {
        *_git(root, "diff", "--name-only", "--no-renames", base, "--"),
        *_git(root, "ls-files", "--others", "--exclude-standard"),
    }


@functools.cache
def _pattern(name: str) -> re.Pattern[str]:
    return re.compile(glob.translate(name, recursive=True, include_hidden=True, seps="/"))


def matches(path: str, name: str) -> bool:
    """Whether the glob `name` (`*` within a directory, `**` across) matches the whole path."""
    return _pattern(name).match(path) is not None


def is_due(check: Check, common: Sequence[str], changed: Iterable[str]) -> bool:
    if check.inputs is None:
        return True
    globs = (check.argv[1], *check.inputs, *check.outputs, *common)
    return any(matches(path, name) for path in changed for name in globs)


def checks_at(root: Path, base: str) -> dict[str, Check]:
    """The checks of the list as it is at `base`, by id; empty where `base` has none to read."""
    command = ["git", "--no-optional-locks", "-C", str(root), "show", f"{base}:{LIST}", "--"]
    shown = subprocess.run(command, capture_output=True)
    if shown.returncode:
        return {}
    try:
        return {row["id"]: _check(row) for row in yaml.safe_load(shown.stdout)["checks"]}
    except (yaml.YAMLError, KeyError, TypeError, ValueError):
        return {}


def select(listing: Listing, root: Path, affected: str | None, ids: Sequence[str]) -> list[Check]:
    unknown = set(ids) - {check.id for check in listing.checks}
    if unknown:
        raise ListError(f"no such check: {', '.join(sorted(unknown))}")
    if ids:
        return [check for check in listing.checks if check.id in ids]
    if affected is None:
        return list(listing.checks)
    changed = changed_paths(root, affected)
    before = checks_at(root, affected)
    return [
        check
        for check in listing.checks
        if before.get(check.id) != check or is_due(check, listing.common_inputs, changed)
    ]


def unmet(check: Check, listing: Listing, root: Path) -> list[str]:
    """The prerequisites of `check` that this machine does not have."""

    def present(probe: Mapping[str, str]) -> bool:
        if "module" in probe:
            return importlib.util.find_spec(probe["module"]) is not None
        return (root / probe["path"]).exists()

    return [name for name in check.requires if not present(listing.requires[name])]


# -- the tree --------------------------------------------------------------------------------------


def tree_state(root: Path) -> Tree:
    state: Tree = {}
    for row in _git(root, "status", "--porcelain", "--untracked-files=all", "--no-renames"):
        code, path = row[:2], row[3:]
        try:
            stat = (root / path).lstat()
            state[path] = (code, stat.st_size, stat.st_mtime_ns)
        except FileNotFoundError:
            state[path] = (code,)
    return state


def changes(before: Tree, after: Tree) -> set[str]:
    return {path for path in before.keys() | after.keys() if before.get(path) != after.get(path)}


@dataclass
class TreeWatch:
    """Which checks may have changed which path, sampled at the end of every check."""

    root: Path
    start: Tree = field(init=False)
    last: Tree = field(init=False)
    running: set[str] = field(default_factory=set)
    #: Check id to the paths that changed while it ran alone.
    charged: dict[str, set[str]] = field(default_factory=dict)
    #: Path to the ids of the checks that were running together when it changed.
    suspects: dict[str, set[str]] = field(default_factory=dict)
    lock: threading.Lock = field(default_factory=threading.Lock)

    def __post_init__(self) -> None:
        self.start = self.last = tree_state(self.root)

    def begin(self, name: str) -> None:
        with self.lock:
            self.running.add(name)

    def end(self, name: str) -> None:
        with self.lock:
            now = tree_state(self.root)
            # A path that is back in its first state is somebody's tidying up, not a change.
            for path in changes(self.last, now) & changes(self.start, now):
                if self.running == {name}:
                    self.charged.setdefault(name, set()).add(path)
                else:
                    self.suspects.setdefault(path, set()).update(self.running)
            self.last = now
            self.running.discard(name)

    def charges(self, rerun: Callable[[str], set[str]]) -> dict[str, set[str]]:
        """Check id to the paths it is charged with; `rerun` runs one check alone.

        A path that is back in its first state came and went beside other checks: no charge."""
        left = changes(self.start, self.last)
        cases = {path: ids for path, ids in self.suspects.items() if path in left}
        seen = {name: rerun(name) for name in sorted(set().union(*cases.values()))}
        for path, ids in cases.items():
            for name in {name for name in ids if path in seen[name]} or ids:
                self.charged.setdefault(name, set()).add(path)
        return self.charged


# -- running ---------------------------------------------------------------------------------------


def environment(root: Path, check: Check, tmp: Path) -> dict[str, str]:
    path = os.pathsep.join(str(root / part) for part in ("src", ".", "scripts"))
    pins = dict.fromkeys(THREADS, "1")
    return {**os.environ, **pins, "PYTHONPATH": path, "TMPDIR": str(tmp), **check.env}


#: The process groups of the checks that are running, each started here.
_groups: set[int] = set()


def _end_group(group: int) -> None:
    if sys.platform != "win32":
        with contextlib.suppress(ProcessLookupError):
            os.killpg(group, signal.SIGKILL)


def _run_grouped(command: list[str], limit: float, **options: Any) -> int:
    """The exit code of `command`, run in a process group of its own, which ends as a whole when
    it runs past `limit` seconds or the wait is interrupted."""
    with subprocess.Popen(command, process_group=0, **options) as child:
        _groups.add(child.pid)
        try:
            return child.wait(timeout=limit)
        finally:
            if child.returncode is None:
                _end_group(child.pid)
                child.kill()  # Windows has no process group to end
            _groups.discard(child.pid)


def execute(check: Check, root: Path, logs: Path) -> Result:
    """Run the check's command; PASS on exit code 0, FAIL on anything else."""
    log = logs / f"{check.id}.log"
    limit = max(TIMEOUT_FLOOR_S, TIMEOUT_FACTOR * check.cost_s)
    started = time.monotonic()
    with tempfile.TemporaryDirectory(dir=logs, prefix=f"{check.id}-") as tmp, log.open("wb") as out:
        try:
            code = _run_grouped(
                [sys.executable, *check.argv[1:]],
                limit,
                cwd=root,
                env=environment(root, check, Path(tmp)),
                stdin=subprocess.DEVNULL,
                stdout=out,
                stderr=subprocess.STDOUT,
            )
            note = f"exit {code}"
        except subprocess.TimeoutExpired:
            code, note = -1, f"stopped after {limit:.0f} s"
    seconds = time.monotonic() - started
    if code == 0:
        return Result(check, "PASS", seconds)
    lines = log.read_text(encoding="utf-8", errors="replace").strip().splitlines()
    return Result(check, "FAIL", seconds, f"{note}: {lines[-1][:160] if lines else 'no output'}")


def processes(check: Check) -> int:
    """The processes a check starts itself: the number after `--jobs` in its command, else 1."""
    argv = check.argv
    return int(argv[argv.index("--jobs") + 1]) if "--jobs" in argv else 1


class Cores:
    """The workers of a run as cores: a check that starts several processes takes as many."""

    def __init__(self, count: int) -> None:
        self._count = self._free = count
        self._changed = threading.Condition()

    @contextlib.contextmanager
    def taken(self, wanted: int) -> Iterator[None]:
        """Hold `wanted` cores, at most all of them."""
        wanted = min(wanted, self._count)
        with self._changed:
            self._changed.wait_for(lambda: self._free >= wanted)
            self._free -= wanted
        try:
            yield
        finally:
            with self._changed:
                self._free += wanted
                self._changed.notify_all()


def run_checks(
    due: Sequence[Check],
    root: Path,
    logs: Path,
    workers: int,
    report: Callable[[Result], None] = lambda _: None,
) -> list[Result]:
    """Run `due`, cheapest first with one worker and longest first with more; at most `workers`
    processes at a time, a check's own (`processes`) counted."""
    watch, cores = TreeWatch(root), Cores(workers)
    interrupted = threading.Event()

    def one(check: Check) -> Result:
        with cores.taken(processes(check)):
            if interrupted.is_set():
                return Result(check, "FAIL", note="interrupted")
            watch.begin(check.id)
            try:
                result = execute(check, root, logs)
            finally:
                watch.end(check.id)
        report(result)
        return result

    def rerun(name: str) -> set[str]:
        before = tree_state(root)
        execute(next(check for check in due if check.id == name), root, logs)
        return changes(before, tree_state(root))

    order = sorted(due, key=lambda check: check.cost_s, reverse=workers > 1)
    with ThreadPoolExecutor(workers) as pool:
        try:
            results = list(pool.map(one, order))
        except BaseException:
            # A group of its own gets no signal from the terminal: end each one here.
            interrupted.set()
            for group in tuple(_groups):
                _end_group(group)
            raise
    charged = watch.charges(rerun)
    for i, result in enumerate(results):
        if paths := charged.get(result.check.id):
            note = f"left the tree changed: {', '.join(sorted(paths)[:5])}"
            note = f"{result.note}; {note}" if result.note else note
            results[i] = replace(result, status="FAIL", note=note)
            report(results[i])
    return results


# -- command line ----------------------------------------------------------------------------------


def show(result: Result) -> None:
    row = f"{result.status}\t{result.check.id}\t{result.seconds:.1f} s\t{result.note}"
    print(row.rstrip(), flush=True)


def _arguments(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    which = parser.add_mutually_exclusive_group()
    which.add_argument("--all", action="store_true", help="every check of the list")
    which.add_argument("--affected", metavar="BASE", help="checks due since the revision BASE")
    which.add_argument("--id", action="append", default=[], help="this check (repeatable)")
    parser.add_argument("--list", action="store_true", help="print the selection, run nothing")
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--logs", type=Path, help="log directory (default: a new temporary one)")
    parser.add_argument("--root", type=Path, default=ROOT, help="the checkout to check")
    args = parser.parse_args(argv)
    if not (args.all or args.affected or args.id or args.list):
        parser.error("one of --all, --affected, --id or --list is needed")
    if args.workers < 1:
        parser.error("--workers is at least 1")
    return args


def main(argv: Sequence[str] | None = None) -> int:
    args = _arguments(argv)
    root = args.root.resolve()
    try:
        listing = load(root / LIST)
        due = select(listing, root, args.affected, args.id)
    except ListError as error:
        print(f"{LIST}: {error}", file=sys.stderr)
        return 2
    missing = {check.id: unmet(check, listing, root) for check in due}
    if args.list:
        for check in due:
            needs = f"\tUNMET {', '.join(missing[check.id])}" if missing[check.id] else ""
            print(f"{check.id}\t{check.cost_s:g} s\t{' '.join(check.argv)}{needs}")
        return 0
    logs = args.logs or Path(tempfile.mkdtemp(prefix="generator-checks-"))
    logs.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    results = [Result(c, "UNMET", note=", ".join(missing[c.id])) for c in due if missing[c.id]]
    for result in results:
        show(result)
    ready = [check for check in due if not missing[check.id]]
    results += run_checks(ready, root, logs.resolve(), args.workers, show)
    count = {s: sum(r.status == s for r in results) for s in ("PASS", "FAIL", "UNMET")}
    print(
        f"SUMMARY generator_checks: {count['PASS']} PASS, {count['FAIL']} FAIL, "
        f"{count['UNMET']} UNMET of {len(due)} due ({len(listing.checks)} listed), "
        f"{time.monotonic() - started:.0f} s, {args.workers} worker(s), logs {logs}"
    )
    return 1 if count["FAIL"] else 0


if __name__ == "__main__":
    # A signal to this program must reach the groups it started: take it as an interrupt.
    for _name in ("SIGTERM", "SIGHUP"):
        if hasattr(signal, _name):
            signal.signal(getattr(signal, _name), signal.default_int_handler)
    sys.exit(main())
