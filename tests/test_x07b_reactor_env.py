"""X07B-8: the reactor environment is built and verified the same way on every platform
(`docs/design/X07b-c1-windows.md` section 4), judged without the 800 MB of its distributions.

The build test makes a real environment from a small repository of its own: real git, a real
`venv`, real read-only bits and the real rename, with only pip's two commands replaced. It runs on
every CI leg, so the parts Windows does differently are judged there too.
"""

from __future__ import annotations

import base64
import hashlib
import json
import stat
import subprocess
import sys
from collections.abc import Callable, Iterator
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from conftest import REPO_ROOT

from openflowsheet.adapters import variants
from openflowsheet.adapters.experiments import backends
from openflowsheet.adapters.external import launcher
from openflowsheet.adapters.pymrm import env
from openflowsheet.canonical import file_sha256

REAL = "pymrm-6089593-g2-nz800-s123-v4"
#: What the export must hold byte for byte: LF, and CRLF where the repository itself has it.
SOURCES = {
    "LICENSE": b"MIT\nas is\n",
    "data/cases.csv": b"a,b\r\n1,2\r\n",
    "src/reactor/__init__.py": b"VALUE = 1\nOTHER = 2\n",
    env.CLONE_DATABASE.as_posix(): b'{"species_properties": {"data": {}},\n'
    b' "binary_properties": {"data": {}}}\n',
}


@pytest.fixture
def repository(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, str]:
    """A repository holding `SOURCES`, its commit, and a user whose git says `autocrlf=true`."""
    config = tmp_path / "gitconfig"
    config.write_text("[core]\n\tautocrlf = true\n[user]\n\tname = t\n\temail = t@t\n")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    root = tmp_path / "repository"
    for name, content in SOURCES.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)

    def git(*arguments: str) -> str:
        command = ["git", "-c", "core.autocrlf=false", "-C", str(root), *arguments]
        return subprocess.run(command, capture_output=True, text=True, check=True).stdout.strip()

    git("init", "-q")
    git("add", ".")
    git("commit", "-q", "-m", "one")
    return root, git("rev-parse", "HEAD")


def _contents(root: Path) -> dict[str, bytes]:
    files = (path for path in root.rglob("*") if path.is_file())
    found = {path.relative_to(root).as_posix(): path.read_bytes() for path in files}
    found.pop(env.EXPORT_TREE_FILE, None)
    return found


def test_the_export_keeps_its_line_ends_under_autocrlf(
    repository: tuple[Path, str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    clone, commit = repository
    env._export(clone, commit, tmp_path / "export")
    assert _contents(tmp_path / "export") == SOURCES
    # The control: without the option the user's configuration converts what is exported.
    monkeypatch.setattr(env, "GIT", ("git",))
    env._export(clone, commit, tmp_path / "converted")
    assert _contents(tmp_path / "converted")["LICENSE"] == b"MIT\r\nas is\r\n"
    assert env.tree_sha256(tmp_path / "converted") != env.tree_sha256(tmp_path / "export")


@pytest.fixture
def variant(repository: tuple[Path, str], tmp_path: Path) -> Any:
    """What `build` and `verify` read of a variant, pinning the small repository."""
    root, commit = repository
    overlay = tmp_path / "overlay.json"
    overlay.write_text('{"species_properties": {}, "binary_properties": {}}', encoding="utf-8")
    evaluation = {
        "reactor": {
            "repository": str(root),
            "commit": commit,
            "licence_notice_sha256": file_sha256(root / "LICENSE"),
        },
        "environment": {
            "env_id": "small-environment",
            "lock_sha256": file_sha256(env.packaged_lock()),
            "python": ".".join(map(str, sys.version_info[:3])),
        },
        "overlay_sha256": file_sha256(overlay),
    }
    return SimpleNamespace(
        kind="out_of_process", variant_id="small", evaluation=evaluation, overlay=overlay
    )


@pytest.fixture
def pip(monkeypatch: pytest.MonkeyPatch) -> list[tuple[Path, tuple[str, ...]]]:
    """pip's commands, recorded with the interpreter that was to run them; `freeze` answers the
    lock. Every other start of the environment's Python is real."""
    calls: list[tuple[Path, tuple[str, ...]]] = []
    run = env._run_python

    def answer(python: Path, *arguments: str) -> str:
        if arguments[:2] != ("-m", "pip"):
            return run(python, *arguments)
        assert python.is_file()
        calls.append((python, arguments))
        return env.packaged_lock().read_text(encoding="utf-8")

    monkeypatch.setattr(env, "_run_python", answer)
    return calls


@pytest.fixture
def base(tmp_path: Path) -> Iterator[Path]:
    root = tmp_path / "external"
    yield root
    env._remove(root)  # its parts are read-only


def test_an_environment_is_built_renamed_and_verified(
    variant: Any, pip: list[tuple[Path, tuple[str, ...]]], base: Path
) -> None:
    root = env.build(variant, overlay=variant.overlay, base=base)
    assert [path.name for path in base.iterdir()] == ["small-environment"]  # no stage is left
    assert _contents(root / env.EXPORT_DIR) == SOURCES
    python, install = pip[0]
    stage = python.relative_to(base).parts[0]
    assert stage.startswith(".partial-") and len(stage) == len(".partial-") + 8
    assert install[2] == "install"
    assert {"--only-binary=:all:", "--require-hashes", "--no-deps"} <= set(install)
    assert backends.environment_python(root).is_file()
    for _ in range(2):  # `verify` leaves nothing behind that a second one would find
        assert env.verify(variant, base=base, overlay=variant.overlay) == []
    manifest = json.loads((root / env.MANIFEST_FILE).read_text(encoding="utf-8"))
    assert manifest["export_tree_sha256"] == env.tree_sha256(root / env.EXPORT_DIR)


MADE = {"made/__init__.py": b"VALUE = 1\n", "made/data.bin": b"abc\n"}


def _plant(site: Path) -> None:
    """A distribution in `site` with its `RECORD` as pip writes it, one row without a hash."""
    info = site / "made-1.0.dist-info"
    rows = []
    for name, content in MADE.items():
        digest = base64.urlsafe_b64encode(hashlib.sha256(content).digest()).rstrip(b"=")
        rows.append(f"{name},sha256={digest.decode()},{len(content)}")
    rows += ["made/__init__.pyc,,", "made-1.0.dist-info/RECORD,,"]
    written = dict(MADE)
    written["made/__init__.pyc"] = b"not compared"
    written["made-1.0.dist-info/METADATA"] = b"Metadata-Version: 2.1\nName: made\nVersion: 1.0\n"
    written["made-1.0.dist-info/RECORD"] = "\n".join(rows).encode() + b"\n"
    site.chmod(site.stat().st_mode | stat.S_IWUSR)
    info.mkdir()
    (site / "made").mkdir()
    for name, content in written.items():
        (site / name).write_bytes(content)
    env._read_only(site)


def _writable(path: Path) -> None:
    for item in (path.parent, path):
        item.chmod(item.stat().st_mode | stat.S_IWUSR)


def _change(path: Path) -> None:
    _writable(path)
    path.write_bytes(path.read_bytes().replace(b"1", b"2"))
    env._read_only(path.parent)


def _delete(path: Path) -> None:
    _writable(path)
    path.unlink()
    env._read_only(path.parent)


@pytest.mark.parametrize(
    ("damage", "differences"),
    [
        (None, []),
        (_change, ["installed files: 1 not as in RECORD, the first made/__init__.py (changed)"]),
        (_delete, ["installed files: 1 not as in RECORD, the first made/__init__.py (missing)"]),
    ],
    ids=["sound", "one byte changed", "one file missing"],
)
def test_verify_compares_the_installed_files_with_their_record(
    variant: Any,
    pip: list[tuple[Path, tuple[str, ...]]],
    base: Path,
    damage: Callable[[Path], None] | None,
    differences: list[str],
) -> None:
    """Every case also holds a row without a hash, whose file is not what was installed."""
    root = env.build(variant, overlay=variant.overlay, base=base)
    site = env._site_packages(root)
    _plant(site)
    if damage is not None:
        damage(site / "made" / "__init__.py")
    assert env.verify(variant, base=base, overlay=variant.overlay) == differences


def test_a_failed_build_leaves_no_stage(
    variant: Any, base: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def refuse(python: Path, *arguments: str) -> str:
        if "install" in arguments:
            raise env.EnvironmentBuildError("no wheel")
        return ".".join(map(str, sys.version_info[:3]))

    monkeypatch.setattr(env, "_run_python", refuse)
    with pytest.raises(env.EnvironmentBuildError, match="no wheel"):
        env.build(variant, overlay=variant.overlay, base=base)
    assert list(base.iterdir()) == []


@pytest.mark.parametrize(
    ("platform_id", "python", "site"),
    [
        ("windows-x86_64", "venv/Scripts/python.exe", "venv/Lib/site-packages"),
        ("macos-arm64", "venv/bin/python", "venv/lib/python3.13/site-packages"),
        ("linux-aarch64", "venv/bin/python", "venv/lib/python3.13/site-packages"),
        ("linux-x86_64", "venv/bin/python", "venv/lib/python3.13/site-packages"),
        (None, "venv/bin/python", "venv/lib/python3.13/site-packages"),
    ],
)
def test_the_environments_paths_are_the_platforms(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    platform_id: str | None,
    python: str,
    site: str,
) -> None:
    for module in (backends, env):
        monkeypatch.setattr(module, "platform_id", lambda: platform_id)
    monkeypatch.setenv(backends.EXTERNAL_ROOT_VARIABLE, str(tmp_path))
    program = backends.pinned_program(variants.registered_variant(REAL))
    root = program.environment_root
    assert program.python == root / python
    with pytest.raises(env.EnvironmentBuildError, match="site-packages"):
        env._site_packages(root)
    (root / site).mkdir(parents=True)
    assert env._site_packages(root) == root / site


@pytest.mark.parametrize(("windows", "flags"), [(True, ["-B"]), (False, [])])
def test_only_windows_starts_the_environments_python_with_b(
    monkeypatch: pytest.MonkeyPatch, windows: bool, flags: list[str]
) -> None:
    commands: list[list[str]] = []
    monkeypatch.setattr(env, "is_windows", lambda: windows)

    def record(command: list[str], **_: Any) -> str:
        commands.append(command)
        return ""

    monkeypatch.setattr(env, "_run", record)
    env._python_version(Path("python"))
    env._freeze(Path("python"))
    assert [command[: 1 + len(flags)] for command in commands] == [["python", *flags]] * 2
    assert commands[1] == ["python", *flags, "-m", "pip", "freeze", "--all"]
    monkeypatch.setattr(launcher, "is_windows", lambda: windows)
    program = launcher.ChildProgram(Path("python"), Path("child.py"), Path("root"))
    assert ("-B" in launcher.child_command(program, handshake=True)) is windows


def test_the_callers_pythonpath_stays_out_of_the_environment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    metadata = tmp_path / "stray-1.0.dist-info" / "METADATA"
    metadata.parent.mkdir()
    metadata.write_text("Metadata-Version: 2.1\nName: stray\nVersion: 1.0\n")
    monkeypatch.setenv("PYTHONPATH", str(tmp_path))
    listing = "import importlib.metadata as m; print(*(d.name for d in m.distributions()))"
    assert "stray" in env._run([sys.executable, "-c", listing]).split()  # the control
    assert "stray" not in env._run_python(Path(sys.executable), "-c", listing).split()


@pytest.mark.parametrize("windows", [True, False])
def test_an_import_from_a_writable_export_moves_its_tree_hash_without_b(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, windows: bool
) -> None:
    export = tmp_path / "export"
    (export / "reactor").mkdir(parents=True)
    (export / "reactor" / "__init__.py").write_text("VALUE = 1\n")
    script = tmp_path / "child.py"
    script.write_text(f"import sys\nsys.path.insert(0, {str(export)!r})\nimport reactor\n")
    before = env.tree_sha256(export)
    monkeypatch.setattr(launcher, "is_windows", lambda: windows)
    program = launcher.ChildProgram(Path(sys.executable), script, tmp_path)
    command = launcher.child_command(program, handshake=False)
    subprocess.run(command, check=True, stdin=subprocess.DEVNULL)
    assert (env.tree_sha256(export) == before) is windows


def test_the_packaged_overlay_is_m01s() -> None:
    assert env.OVERLAY.parent == env.packaged_lock().parent
    assert (
        env.OVERLAY.read_bytes()
        == (REPO_ROOT / "benchmarks" / "m01" / "reactor-overlay.json").read_bytes()
    )
    pinned = variants.registered_variant(REAL).evaluation["overlay_sha256"]
    assert file_sha256(env.OVERLAY) == pinned
