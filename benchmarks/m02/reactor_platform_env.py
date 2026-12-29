"""The environment half of `reactor_platform.py`: the leg of one platform and its record, `env
build` and `env verify` watched, and the environment's libraries imported one by one. Nothing here
starts the reactor's child."""

from __future__ import annotations

import contextlib
import io
import json
import os
import platform
import shutil
import subprocess
import sys
import time
import traceback
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Final
from unittest import mock

from benchmarks.m02 import reactor_platform_gates as gates
from openflowsheet import _platform
from openflowsheet.adapters import variants
from openflowsheet.adapters.experiments import backends
from openflowsheet.adapters.external import launcher
from openflowsheet.adapters.pymrm import env
from openflowsheet.canonical import file_sha256

IMPORT_LIMIT_S: Final = 180.0
#: The most the diagnosis of a failed install may take, inside the job's limit for the step.
ONE_BY_ONE_LIMIT_S: Final = 480.0
LIBRARIES: Final = (
    "numpy",
    "scipy.linalg",
    "scipy.sparse.linalg",
    "pandas",
    "numba",
    "pymrm",
    "reactor",
    "reactor.paper.runner",
)
IMPORT: Final = (
    "import importlib, sys; sys.path.insert(0, sys.argv[1]); "
    "print(getattr(importlib.import_module(sys.argv[2]), '__file__', None))"
)
#: The start of the external root of a Windows user with a name of 20 characters (design section 4).
LONG_USER_ROOT: Final = len(r"C:\Users\12345678901234567890\.cache\openflowsheet\external" "\\")

Entry = dict[str, Any]


@dataclass
class Leg:
    """One run's folders, and its record, written after every change."""

    work: Path
    report: Path
    record: Entry = field(default_factory=dict)

    @property
    def path(self) -> Path:
        name = _platform.platform_id() or f"{sys.platform}-{platform.machine()}"
        return self.report / f"reactor-platform-{name}.json"

    @property
    def external(self) -> Path:
        return self.work / "x"

    @property
    def variant(self) -> variants.Variant:
        return variants.registered_variant(gates.VARIANT_ID)

    @property
    def root(self) -> Path:
        return env.environment_root(self.variant, self.external)

    def load(self) -> None:
        if self.path.is_file():
            self.record = json.loads(self.path.read_text(encoding="utf-8"))

    def save(self) -> None:
        text = json.dumps(self.record, indent=1, ensure_ascii=False) + "\n"
        self.path.write_text(text, encoding="utf-8", newline="\n")


def _long_paths_enabled() -> bool | None:
    """Windows' setting for paths over 260 characters; `None` elsewhere."""
    if sys.platform == "win32":
        import winreg

        key = r"SYSTEM\CurrentControlSet\Control\FileSystem"
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key) as handle:
            return bool(winreg.QueryValueEx(handle, "LongPathsEnabled")[0])
    else:
        return None


def facts() -> Entry:
    return {
        "platform_id": _platform.platform_id(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "cpu_count": os.cpu_count(),
        "worker_python": platform.python_version(),
        "long_paths_enabled": _long_paths_enabled(),
        "runner_image": [os.environ.get(name) for name in ("ImageOS", "ImageVersion")],
    }


def folder_facts(root: Path, environment: str) -> Entry:
    """The four hashes (`None` for a part that is not there) and the longest path of a built or a
    partial environment; also how long that path is for a user with a long name, under the stage's
    name and under the environment's."""
    parts: dict[str, tuple[Path, Callable[[Path], str]]] = {
        "export_tree": (root / env.EXPORT_DIR, env.tree_sha256),
        "database": (root / env.DATABASE_FILE, file_sha256),
        "licence": (root / env.EXPORT_DIR / env.LICENCE_NOTICE, file_sha256),
        "lock": (root / env.LOCK_FILE, file_sha256),
    }
    hashes = {name: hash_(path) if path.exists() else None for name, (path, hash_) in parts.items()}
    unreadable: list[str] = []
    names = [
        os.path.relpath(os.path.join(folder, name), root)
        for folder, _, files in os.walk(root, onerror=lambda error: unreadable.append(str(error)))
        for name in files
    ]
    longest = max(names, key=len, default="")
    return {
        "hashes": hashes,
        "files": len(names),
        "longest_path": {
            "relative": len(longest),
            "absolute_here": len(str(root)) + 1 + len(longest),
            "of_a_long_user_name": {
                "stage": LONG_USER_ROOT + len(".partial-12345678") + 1 + len(longest),
                "built": LONG_USER_ROOT + len(environment) + 1 + len(longest),
            },
            "path": longest,
            "unreadable_folders": unreadable,
        },
    }


def _pins(lock: str) -> list[str]:
    """The lock's requirements, each with its hashes."""
    lines = [line for line in lock.splitlines(keepends=True) if not line.startswith("#")]
    pins: list[str] = []
    for line in lines:
        if line[:1].isspace() and pins:
            pins[-1] += line
        elif line.strip():
            pins.append(line)
    return pins


def install_one_by_one(stage: Path, scratch: Path) -> Entry:
    """After a failed install: which pins fail, and why. pip installs all or nothing and names the
    first it cannot have. What does install lets `probe` answer for the libraries."""
    python = backends.environment_python(stage)
    refused: dict[str, str] = {}
    requirement = scratch / "one-pin.txt"
    options = ["--quiet", "--no-input", "--disable-pip-version-check", "--no-deps"]
    options += ["--only-binary=:all:", "--require-hashes", "-r", str(requirement)]
    started = time.monotonic()
    pins = _pins((stage / env.LOCK_FILE).read_text(encoding="utf-8"))
    for number, pin in enumerate(pins):
        if time.monotonic() - started > ONE_BY_ONE_LIMIT_S:
            return {"tried": number, "of": len(pins), "refused": refused}
        requirement.write_text(pin, encoding="utf-8")
        try:
            env._run_python(python, "-m", "pip", "install", *options)
        except env.EnvironmentBuildError as error:
            refused[pin.split()[0]] = str(error).partition(" exited ")[2]
    return {"tried": len(pins), "of": len(pins), "refused": refused}


@contextlib.contextmanager
def watched_build(leg: Leg, entry: Entry) -> Iterator[None]:
    """`env build` as it is, with each of its commands and its partial result recorded; each
    command is written when it ends, for a step that is stopped at its time limit."""
    root = leg.root
    commands: list[Entry] = entry.setdefault("commands", [])
    remove, log = env._remove, sys.stdout

    def run(command: Sequence[str], **options: Any) -> Any:
        print("running:", *command, file=log, flush=True)
        started = time.monotonic()
        completed = subprocess.run(command, **options)
        stderr = completed.stderr or ""
        commands.append(
            {
                "command": [str(item) for item in command],
                "exit": completed.returncode,
                "wall_s": round(time.monotonic() - started, 1),
                "stderr": stderr.decode(errors="replace") if isinstance(stderr, bytes) else stderr,
            }
        )
        leg.save()
        return completed

    def removed(stage: Path) -> None:
        try:
            entry["partial"] = folder_facts(stage, root.name)
            if "install" in commands[-1]["command"] and commands[-1]["exit"] != 0:
                count = len(commands)
                entry["one_by_one"] = install_one_by_one(stage, leg.work)
                del commands[count:]  # its own answer names each that failed
            if backends.environment_python(stage).exists() and not root.exists():
                shutil.copytree(stage, root, symlinks=True)
                entry["partial"]["kept"] = True
        except Exception:  # a note on a failed build must not hide why it failed
            entry["partial_error"] = traceback.format_exc()
        remove(stage)

    observed = SimpleNamespace(run=run, PIPE=subprocess.PIPE)
    with mock.patch.object(env, "subprocess", observed), mock.patch.object(env, "_remove", removed):
        yield


def _env(leg: Leg, command: str) -> Entry:
    """`python -m openflowsheet.adapters.pymrm.env <command>`, its exit status and its output."""
    arguments = [command, "--variant", gates.VARIANT_ID, "--root", str(leg.external)]
    output, errors = io.StringIO(), io.StringIO()
    started = time.monotonic()
    try:
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            status = env.main(arguments)
    except Exception:  # the command would end with this traceback and exit status 1
        status = 1
        errors.write(traceback.format_exc())
    return {
        "exit": status,
        "wall_s": round(time.monotonic() - started, 1),
        "stdout": output.getvalue().splitlines(),
        "stderr": errors.getvalue().splitlines(),
    }


def build(leg: Leg, entry: Entry) -> bool:
    if leg.root.exists():
        raise FileExistsError(f"{leg.root} exists: a new --work is needed")
    with watched_build(leg, entry):
        entry.update(_env(leg, "build"))
    if leg.root.is_dir():
        entry.update(folder_facts(leg.root, leg.root.name))
    else:
        entry.update(entry.get("partial") or folder_facts(leg.root, leg.root.name))
    wanted = gates.reference_hashes()
    entry["hashes_differ"] = [name for name in wanted if entry["hashes"][name] != wanted[name]]
    return entry["exit"] == 0 and not entry["hashes_differ"]


def verify(leg: Leg, entry: Entry) -> bool:
    entry.update(_env(leg, "verify"))
    return bool(entry["exit"] == 0)


def probe(leg: Leg, entry: Entry) -> bool:
    home = leg.work / "probe"
    home.mkdir(parents=True, exist_ok=True)
    source = str(leg.root / env.EXPORT_DIR / "src")
    command = [str(backends.environment_python(leg.root)), "-I", "-B", "-c", IMPORT, source]
    for library in LIBRARIES:
        started = time.monotonic()
        one: Entry
        try:
            ended = subprocess.run(
                [*command, library],
                cwd=home,
                env=launcher.scrubbed_environment(home, leg.root),
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                errors="replace",
                timeout=IMPORT_LIMIT_S,
            )
            one = {"exit": ended.returncode, "file": ended.stdout.strip()}
            if ended.returncode != 0:
                one["stderr"] = ended.stderr
        except (OSError, subprocess.TimeoutExpired) as error:
            one = {"exit": None, "error": repr(error)}
        entry[library] = {**one, "wall_s": round(time.monotonic() - started, 1)}
        leg.save()
    return all(one["exit"] == 0 for one in entry.values())
