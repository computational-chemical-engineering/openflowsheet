"""K0 (ADR 0079 D7, D8; codex PERF-P2D-2's test point): the install proofs of Step 0.

    python scripts/k0_install_check.py --ofs-wheel W --out R.json reference
    python scripts/k0_install_check.py --ofs-wheel W --out R.json no-compiler
    python scripts/k0_install_check.py --ofs-wheel W --native-sdist S --out R.json sdist
    python scripts/k0_install_check.py --ofs-wheel W --native-wheels D --out R.json native

Each mode makes a fresh virtual environment outside the tree and installs with **normal
dependency resolution** (pip against the configured index; never `--no-deps` for OpenFlowsheet):

- `reference`: OpenFlowsheet's wheel alone, the kernel package unavailable. `OFS_KERNEL` unset
  selects the interpreted path, `OFS_KERNEL=native` is an error, `openflowsheet solve
  SYN-001-nominal` succeeds and its manifest carries no `environment.kernel`.
- `no-compiler`: the same with no compiler reachable (PATH holds the environment's own `bin`
  only, `CC`/`CXX` point nowhere; POSIX). Then `openflowsheet[native]` with only the kernel's
  sdist on offer must fail to install: the extra needs a wheel, and nothing falls back silently.
- `sdist`: the kernel's sdist unpacked and installed from the directory (compiler required), its
  self-test run, and `OFS_KERNEL=native` selects it beside OpenFlowsheet's wheel.
- `native`: `openflowsheet[native]` with the kernel's wheel on offer (`--find-links`), binary
  only for the kernel as `native/README.md` instructs: it resolves to the wheel, and
  `OFS_KERNEL=native` selects it.

The `no-compiler` mode also installs as `native/README.md` instructs (`--only-binary
openflowsheet-native`) with only the sdist on offer: pip refuses at once, without a build.

Prints one summary line; the JSON record lists every step with its exit code and output tail.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
COMPILERS = ("cc", "c++", "gcc", "g++", "clang", "clang++", "cl")

PROBE = """
import json, os
from openflowsheet import kernels
from openflowsheet.run.manifest import environment
selection = kernels.select("K1")
print(json.dumps({"backend": selection.backend, "reason": selection.reason,
                  "kernel": environment().as_document().get("kernel")}))
"""


def _bin(venv: Path) -> Path:
    return venv / ("Scripts" if sys.platform == "win32" else "bin")


def _python(venv: Path) -> Path:
    return _bin(venv) / ("python.exe" if sys.platform == "win32" else "python")


class Record:
    def __init__(self) -> None:
        self.steps: list[dict[str, object]] = []
        self.ok = True

    def run(
        self,
        name: str,
        argv: list[str],
        *,
        expect: int | None = 0,
        env: dict[str, str] | None = None,
        cwd: Path | None = None,
    ) -> subprocess.CompletedProcess[str]:
        """Run one step; `expect=None` means any non-zero exit is the expected outcome."""
        started = time.perf_counter()
        done = subprocess.run(argv, capture_output=True, text=True, env=env, cwd=cwd, check=False)
        passed = done.returncode != 0 if expect is None else done.returncode == expect
        self.ok &= passed
        self.steps.append(
            {
                "step": name,
                "exit": done.returncode,
                "expected": "nonzero" if expect is None else expect,
                "passed": passed,
                "seconds": round(time.perf_counter() - started, 1),
                "stdout": done.stdout[-1500:],
                "stderr": done.stderr[-1500:],
            }
        )
        return done

    def check(self, name: str, condition: bool, detail: object) -> None:
        self.ok &= condition
        self.steps.append({"step": name, "passed": condition, "detail": detail})


def _venv(record: Record, where: Path) -> Path:
    record.run("venv", [sys.executable, "-m", "venv", str(where)])
    record.run("pip upgrade", [str(_python(where)), "-m", "pip", "install", "-q", "-U", "pip"])
    return where


def _environ(**extra: str) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k != "OFS_KERNEL"}
    env.update(extra)
    return env


def _probe(
    record: Record, venv: Path, name: str, env: dict[str, str], cwd: Path
) -> dict[str, object]:
    done = record.run(name, [str(_python(venv)), "-c", PROBE], env=env, cwd=cwd)
    try:
        return dict(json.loads(done.stdout.strip().splitlines()[-1]))
    except (ValueError, IndexError):
        record.check(f"{name} output", False, done.stdout[-500:])
        return {}


def _reference_run(record: Record, venv: Path, env: dict[str, str], cwd: Path) -> None:
    found = _probe(record, venv, "select (unset)", env, cwd)
    record.check(
        "interpreted path, no kernel member",
        found.get("backend") == "reference" and found.get("kernel") is None,
        found,
    )
    native = record.run(
        "OFS_KERNEL=native is an error",
        [str(_python(venv)), "-c", PROBE],
        expect=None,
        env=env | {"OFS_KERNEL": "native"},
        cwd=cwd,
    )
    record.check("the error is KernelError", "KernelError" in native.stderr, native.stderr[-300:])
    console = _bin(venv) / ("openflowsheet.exe" if sys.platform == "win32" else "openflowsheet")
    bundle = cwd / "bundle"
    record.run(
        "openflowsheet solve SYN-001-nominal",
        [str(console), "solve", "SYN-001-nominal", "--out", str(bundle)],
        env=env,
        cwd=cwd,
    )
    manifests = sorted(bundle.rglob("run-manifest.json"))
    environments = [json.loads(m.read_text("utf-8")).get("environment", {}) for m in manifests]
    record.check(
        "the bundle's manifest has no kernel member",
        bool(manifests) and all("kernel" not in e for e in environments),
        [str(m.relative_to(bundle)) for m in manifests],
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("mode", choices=["reference", "no-compiler", "sdist", "native"])
    parser.add_argument("--ofs-wheel", type=Path, required=True)
    parser.add_argument("--native-sdist", type=Path)
    parser.add_argument("--native-wheels", type=Path, help="a directory holding the kernel wheel")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    wheel = args.ofs_wheel.resolve()
    record = Record()
    with tempfile.TemporaryDirectory(prefix="k0-install-") as scratch:
        root = Path(scratch)
        venv = _venv(record, root / "venv")
        python = str(_python(venv))
        outside = root / "outside"
        outside.mkdir()
        env = _environ()
        if args.mode == "no-compiler":
            env = _environ(PATH=str(_bin(venv)), CC="/nonexistent/cc", CXX="/nonexistent/c++")
            reachable = {c: shutil.which(c, path=env["PATH"]) for c in COMPILERS}
            record.check("no compiler on PATH", not any(reachable.values()), reachable)
        if args.mode in ("reference", "no-compiler"):
            record.run(
                "pip install the OFS wheel", [python, "-m", "pip", "install", str(wheel)], env=env
            )
            _reference_run(record, venv, env, outside)
        if args.mode == "no-compiler":
            offer = root / "offer"
            offer.mkdir()
            if args.native_sdist is not None:
                (offer / args.native_sdist.name).write_bytes(args.native_sdist.read_bytes())
            record.run(
                "openflowsheet[native] without a kernel wheel fails",
                [python, "-m", "pip", "install", "--find-links", str(offer), f"{wheel}[native]"],
                expect=None,
                env=env,
            )
            record.run(
                "openflowsheet[native] binary-only without a kernel wheel fails",
                [
                    python,
                    "-m",
                    "pip",
                    "install",
                    "--find-links",
                    str(offer),
                    "--only-binary",
                    "openflowsheet-native",
                    f"{wheel}[native]",
                ],
                expect=None,
                env=env,
            )
            _reference_run(record, venv, env, outside)  # the failed attempts changed nothing
        if args.mode == "sdist":
            assert args.native_sdist is not None, "--native-sdist is required"
            with tarfile.open(args.native_sdist) as archive:
                archive.extractall(root / "unpacked", filter="data")
            (source,) = (root / "unpacked").iterdir()
            record.run(
                "pip install the unpacked sdist", [python, "-m", "pip", "install", str(source)]
            )
            record.run("pip install the OFS wheel", [python, "-m", "pip", "install", str(wheel)])
            record.run(
                "self-test from the sdist",
                [python, "-m", "pip", "install", "-q", "pytest==8.3.5"],
            )
            record.run(
                "native self-test",
                [python, "-m", "pytest", "-q", str(source / "tests")],
                cwd=outside,
            )
            found = _probe(record, venv, "select (native)", env | {"OFS_KERNEL": "native"}, outside)
            record.check("native selected", found.get("backend") == "native", found)
        if args.mode == "native":
            assert args.native_wheels is not None, "--native-wheels is required"
            record.run(
                "pip install openflowsheet[native]",
                [
                    python,
                    "-m",
                    "pip",
                    "install",
                    "--find-links",
                    str(args.native_wheels),
                    "--only-binary",
                    "openflowsheet-native",
                    f"{wheel}[native]",
                ],
            )
            found = _probe(record, venv, "select (native)", env | {"OFS_KERNEL": "native"}, outside)
            record.check("native selected", found.get("backend") == "native", found)
            found = _probe(record, venv, "select (auto)", env, outside)
            record.check(
                "auto: nothing qualified in Step 0", found.get("backend") == "reference", found
            )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        json.dumps({"mode": args.mode, "passed": record.ok, "steps": record.steps}, indent=1)
    )
    failed = [s["step"] for s in record.steps if not s["passed"]]
    print(
        f"k0_install_check {args.mode}: {'PASS' if record.ok else 'FAIL'}, "
        f"{len(record.steps)} steps" + (f", failed: {failed}" if failed else "")
    )
    return 0 if record.ok else 1


if __name__ == "__main__":
    sys.exit(main())
