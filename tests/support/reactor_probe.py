"""Measurements beside gates K1 to K5, for the CI job `reactor` (X07B-7;
`docs/design/X07b-c1-windows.md` sections 3 and 7): run as `python reactor_probe.py <out.json>`
with `tests` and `src` on `PYTHONPATH`.

It judges nothing. It records what decides the next step if a gate fails, because only three runs
on Windows are allowed: K1 without the bootstrap (for the record) and with the polling fallback;
K4's other route, the base interpreter with `__PYVENV_LAUNCHER__`; what a kill of the redirector
alone does; and whether an orphan sees its parent change. A step that fails records its error, and
the file is written after every step.
"""

from __future__ import annotations

import json
import platform
import subprocess
import sys
import tempfile
import time
import traceback
from collections.abc import Callable
from pathlib import Path
from typing import Any

from m02_child_support import SYNTHETIC, child_venv, ended

from openflowsheet._platform import child_job, cpu_features
from openflowsheet.adapters.external import child_process, launcher
from openflowsheet.canonical import file_sha256

WINDOWS = sys.platform == "win32"
HANG_S = 30.0
GONE_S = 10.0
POLLING = Path(__file__).resolve().with_name("polling_child.py")
#: Starts a second process and ends 1.5 s later: the second is then an orphan.
PARENT = (
    "import subprocess, sys, time; "
    "subprocess.Popen([sys.executable, '-c', sys.argv[1], sys.argv[2]]); time.sleep(1.5)"
)
ORPHAN = (
    "import os, sys, time; first = os.getppid(); time.sleep(3); "
    "open(sys.argv[1], 'w').write(f'{first} {os.getppid()}')"
)


class Probe:
    """The commands and the environment of one run, in its own directory `root`."""

    def __init__(self, root: Path) -> None:
        self.root = root.resolve()
        self.venv = child_venv(self.root / "venv")
        self.count = 0

    def command(self, python: Path, bootstrap: Path | None) -> list[str]:
        options = ["-B", "-X", "utf8"] if WINDOWS else []
        scripts = [str(SYNTHETIC)] if bootstrap is None else [str(bootstrap), str(SYNTHETIC)]
        return [str(python), "-I", *options, *scripts]

    def start(
        self, command: list[str], hooks: list[str], extra: dict[str, str] | None = None
    ) -> tuple[subprocess.Popen[bytes], Path]:
        self.count += 1
        attempt = self.root / f"attempt-{self.count}"
        attempt.mkdir()
        with open(attempt / "child.stderr", "wb") as stderr:
            process = subprocess.Popen(
                command,
                stdin=subprocess.PIPE,
                stderr=stderr,
                cwd=attempt,
                env=launcher.scrubbed_environment(attempt, self.root, extra),
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        assert process.stdin is not None
        request = {
            "deadline_s": 60.0,
            "expected": {"runner_sha256": file_sha256(SYNTHETIC)},
            "configuration": {"hooks": hooks},
            "tube_inlet": {"flow": 1.0, "composition": [0.2] * 5, "temperature": 700.0},
        }
        process.stdin.write(launcher.request_line(request)[0])
        process.stdin.flush()
        return process, attempt

    def imports(
        self,
        command: list[str],
        module: str,
        attempts: int,
        extra: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        """`attempts` children that import `module` beside their lifeline, up to a failure."""
        walls: list[float] = []
        for _ in range(attempts):
            started = time.monotonic()
            process, attempt = self.start(
                command, ["pid", "sleep(0.2)", f"import({module})"], extra
            )
            job = child_job(process.pid)
            try:
                code: int | None = process.wait(HANG_S)
            except subprocess.TimeoutExpired:
                code = None
                process.kill()
                process.wait()
            finally:
                if job is not None:
                    job.close()
            walls.append(round(time.monotonic() - started, 3))
            if code != 0:
                stderr = (attempt / "child.stderr").read_text(errors="replace")[-6000:]
                return {"hung": code is None, "exit": code, "wall_s": walls, "stderr": stderr}
        return {"answered": attempts, "of": attempts, "wall_s": walls}

    def ends(
        self,
        command: list[str],
        end: Callable[[subprocess.Popen[bytes], Any], None],
        extra: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        """How long the interpreter behind `command` outlives `end` of its first process."""
        process, attempt = self.start(command, ["pid", "sleep(60)"], extra)
        job = child_job(process.pid)
        try:
            deadline = time.monotonic() + HANG_S
            while not (attempt / "child.pid").is_file():
                if time.monotonic() > deadline:
                    raise TimeoutError("the interpreter did not write its pid")
                time.sleep(0.01)
            interpreter = int((attempt / "child.pid").read_text())
            end(process, job)
            started = time.monotonic()
            while not ended(interpreter) and time.monotonic() < started + GONE_S:
                time.sleep(0.005)
            return {
                "processes": len({process.pid, interpreter}),
                "interpreter_gone": ended(interpreter),
                "after_s": round(time.monotonic() - started, 3),
            }
        finally:
            process.kill()
            process.wait()
            if job is not None:
                job.close()


def _facts() -> dict[str, Any]:
    return {
        "platform": platform.platform(),
        "python": sys.version,
        "executable": sys.executable,
        "base_executable": getattr(sys, "_base_executable", None),
        "cpu_features": cpu_features(),
    }


def _orphan(root: Path) -> dict[str, Any]:
    """`os.getppid()` in a process before and after its parent ended (FINDING X07B-7-2)."""
    note = root / "orphan.txt"
    subprocess.run([sys.executable, "-c", PARENT, ORPHAN, str(note)], check=True, timeout=30)
    time.sleep(5)
    first, last = note.read_text().split()
    return {"parent_before": int(first), "parent_after": int(last), "sees_it": first != last}


def _steps(probe: Probe) -> dict[str, Callable[[], Any]]:
    bootstrap = child_process.WINDOWS_BOOTSTRAP
    base = Path(getattr(sys, "_base_executable", None) or sys.executable)
    route = {"__PYVENV_LAUNCHER__": str(probe.venv)}
    unshielded = probe.command(probe.venv, None)
    shielded = probe.command(probe.venv, bootstrap)
    routed = probe.command(base, bootstrap)
    steps: dict[str, Callable[[], Any]] = {
        "facts": _facts,
        "k1_without_bootstrap": lambda: probe.imports(unshielded, "numpy", 1),
        "k1_with_bootstrap": lambda: probe.imports(shielded, "numpy", 3),
        "k1_with_bootstrap_scipy": lambda: probe.imports(shielded, "scipy.linalg", 3),
        "redirector_killed_alone": lambda: probe.ends(shielded, lambda process, _: process.kill()),
        "orphan_getppid": lambda: _orphan(probe.root),
    }
    if WINDOWS:
        polled = probe.command(probe.venv, POLLING)
        steps |= {
            "k1_with_polling": lambda: probe.imports(polled, "numpy", 20),
            "job_closed": lambda: probe.ends(shielded, lambda _, job: job.close()),
            "job_terminated": lambda: probe.ends(shielded, lambda _, job: job.terminate(137)),
            "route_imports": lambda: probe.imports(routed, "numpy", 3, route),
            "route_job_closed": lambda: probe.ends(routed, lambda _, job: job.close(), route),
        }
    return steps


def main() -> None:
    out = Path(sys.argv[1])
    record: dict[str, Any] = {"judged": False}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as directory:
        for name, step in _steps(Probe(Path(directory))).items():
            try:
                record[name] = step()
            except Exception:  # one step's failure must not cost the run its other answers
                record[name] = {"error": traceback.format_exc()}
            out.write_text(json.dumps(record, indent=1), encoding="utf-8")
    print(json.dumps(record, indent=1))


if __name__ == "__main__":
    main()
