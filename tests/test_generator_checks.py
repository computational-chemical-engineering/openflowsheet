"""`scripts/generator_checks.yaml` and its runner (brief docs/briefs/LINE08-INFRA-1.md).

The list: its schema, and that no script with a `"--check"` is left out of it. The runner: its three
results, the dirty-tree rule and the selection by changed paths, on small scripts in a fixture
repository. The generators themselves are not run here.
"""

from __future__ import annotations

import copy
import importlib.util
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
SCRIPT_DIRS = ("scripts", "docs/derivations/scripts")
_spec = importlib.util.spec_from_file_location(
    "generator_checks", REPO / "scripts" / "generator_checks.py"
)
assert _spec is not None and _spec.loader is not None
gc = importlib.util.module_from_spec(_spec)
sys.modules["generator_checks"] = gc
_spec.loader.exec_module(gc)


# -- the committed list ----------------------------------------------------------------------------


@pytest.fixture(scope="module")
def document() -> dict[str, Any]:
    return yaml.safe_load((REPO / gc.LIST).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def listing() -> Any:
    return gc.load(REPO / gc.LIST)


def _with_check_flag() -> set[str]:
    return {
        path.relative_to(REPO).as_posix()
        for directory in SCRIPT_DIRS
        for path in (REPO / directory).rglob("*.py")
        if '"--check"' in path.read_text(encoding="utf-8")
    }


def test_every_script_with_a_check_flag_is_listed(listing: Any) -> None:
    listed = {check.argv[1] for check in listing.checks}
    left_out = _with_check_flag() - listed - set(listing.not_a_check)
    assert not left_out, "add a check, or a not_a_check row with its reason"
    assert not listed & set(listing.not_a_check)


def test_every_listed_path_exists(listing: Any) -> None:
    scripts = {check.argv[1] for check in listing.checks} | set(listing.not_a_check)
    outputs = {output for check in listing.checks for output in check.outputs}
    assert [p for p in sorted(scripts | outputs) if not (REPO / p).is_file()] == []


def test_every_input_glob_matches_a_file(listing: Any) -> None:
    tracked = subprocess.run(
        ["git", "ls-files", "-z"], cwd=REPO, capture_output=True, text=True, check=True
    ).stdout.split("\0")
    globs = {g for check in listing.checks for g in check.inputs or ()} | set(listing.common_inputs)
    dead = [g for g in sorted(globs) if not any(gc.matches(p, g) for p in tracked)]
    assert dead == []


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"expect": 1}, "expect is 0"),
        ({"expect": False}, "expect is 0"),
        ({"cost_s": 0}, "cost_s"),
        ({"argv": ["bash", "x.sh"]}, "argv"),
        ({"inputs": []}, "inputs"),
        ({"requires": ["not_listed"]}, "prerequisites"),
        ({"env": {"A": 1}}, "env"),
        ({"known_failure": "yes"}, "keys differ"),
    ],
)
def test_a_wrong_row_is_refused(
    document: dict[str, Any], change: dict[str, Any], message: str
) -> None:
    assert gc.problems(document) == []
    wrong = copy.deepcopy(document)
    wrong["checks"][0].update(change)
    assert any(message in problem for problem in gc.problems(wrong))


def test_a_repeated_id_and_an_empty_reason_are_refused(document: dict[str, Any]) -> None:
    wrong = copy.deepcopy(document)
    wrong["checks"].append(copy.deepcopy(wrong["checks"][0]))
    wrong["not_a_check"][next(iter(wrong["not_a_check"]))] = " "
    assert len(gc.problems(wrong)) == 2


# -- the runner, on a fixture repository -----------------------------------------------------------

SCRIPTS = {
    "good.py": "import os; assert os.environ['OMP_NUM_THREADS'] == '1'; print('fine')",
    "bad.py": "print('claim 3 fails'); raise SystemExit(1)",
    "writes.py": "open('left.txt', 'a').write('x')",
    "edits.py": "open('a.in', 'a').write('x')",
    "waits.py": "import time; time.sleep(1.0)",
    # Writes once and never again: running it a second time alone does not show it.
    "once.py": "import os, time\nif not os.path.exists('o'): open('o', 'w')\ntime.sleep(1.0)",
    "transient.py": (
        "import os, time\nopen('t', 'w').close(); time.sleep(0.6); os.remove('t'); time.sleep(0.6)"
    ),
    "tmpdir.py": "import tempfile; open(tempfile.mkdtemp() + '/x', 'w'); print(tempfile.tempdir)",
}


def _git(root: Path, *args: str) -> None:
    who = ["-c", "user.name=t", "-c", "user.email=t@example.invalid"]
    subprocess.run(["git", "-C", str(root), *who, *args], check=True, capture_output=True)


def _row(name: str, **change: Any) -> dict[str, Any]:
    row = {
        "id": name,
        "argv": ["python", f"scripts/{name}.py"],
        "env": {},
        "requires": [],
        "outputs": [],
        "inputs": ["a.in"],
        "cost_s": 1,
        "expect": 0,
    }
    return {**row, **change}


class Repo:
    def __init__(self, root: Path) -> None:
        self.root = root

    def run(
        self, capsys: pytest.CaptureFixture[str], rows: list[dict[str, Any]], *args: str
    ) -> tuple[int, dict[str, str], str]:
        """Exit code, last status row per check id, and the whole output."""
        document = {
            "version": 1,
            "common_inputs": ["lock.txt"],
            "requires": {
                "a_module": {"what": "no such module", "module": "no_such_module_at_all"},
                "a_file": {"what": "a file", "path": "a.in"},
            },
            "checks": rows,
            "not_a_check": {},
        }
        (self.root / gc.LIST).write_text(yaml.safe_dump(document), encoding="utf-8")
        _git(self.root, "add", "-A")
        _git(self.root, "commit", "-q", "--allow-empty", "-m", "list")
        logs = self.root.parent / "logs"
        code = gc.main([*args, "--root", str(self.root), "--logs", str(logs)])
        out = capsys.readouterr().out
        rows_out = [line.split("\t") for line in out.splitlines() if "\t" in line]
        return code, {fields[1]: fields[0] for fields in rows_out if len(fields) > 2}, out


@pytest.fixture
def repo(tmp_path: Path) -> Repo:
    root = tmp_path / "repo"
    (root / "scripts").mkdir(parents=True)
    for name, text in SCRIPTS.items():
        (root / "scripts" / name).write_text(text + "\n", encoding="utf-8")
    for name in ("a.in", "b.in", "lock.txt", "out.json"):
        (root / name).write_text(name, encoding="utf-8")
    _git(root, "init", "-q", "-b", "main")
    return Repo(root)


def test_pass_fail_and_unmet(repo: Repo, capsys: pytest.CaptureFixture[str]) -> None:
    rows = [
        _row("good", requires=["a_file"]),
        _row("bad"),
        _row("absent", argv=["python", "scripts/bad.py"], requires=["a_file", "a_module"]),
    ]
    code, status, out = repo.run(capsys, rows, "--all")
    assert (code, status) == (1, {"good": "PASS", "bad": "FAIL", "absent": "UNMET"})
    assert "exit 1: claim 3 fails" in out
    assert "UNMET\tabsent\t0.0 s\ta_module\n" in out
    assert out.splitlines()[-1].startswith("SUMMARY generator_checks: 1 PASS, 1 FAIL, 1 UNMET of 3")


def test_unmet_alone_is_counted_and_is_not_a_failure(
    repo: Repo, capsys: pytest.CaptureFixture[str]
) -> None:
    code, status, out = repo.run(capsys, [_row("good", requires=["a_module"])], "--all")
    assert (code, status) == (0, {"good": "UNMET"})
    assert "0 PASS, 0 FAIL, 1 UNMET" in out


@pytest.mark.parametrize("name", ["writes", "edits"])
def test_a_check_that_changes_the_tree_fails(
    repo: Repo, capsys: pytest.CaptureFixture[str], name: str
) -> None:
    code, status, out = repo.run(capsys, [_row("good", cost_s=9), _row(name)], "--all")
    assert (code, status) == (1, {"good": "PASS", name: "FAIL"})
    assert "left the tree changed" in out


def test_a_change_beside_other_checks_is_charged_to_the_one_that_makes_it(
    repo: Repo, capsys: pytest.CaptureFixture[str]
) -> None:
    rows = [_row("waits", cost_s=9), _row("writes")]
    code, status, _ = repo.run(capsys, rows, "--all", "--workers", "2")
    assert (code, status) == (1, {"waits": "PASS", "writes": "FAIL"})


def test_a_change_that_nothing_explains_fails_every_suspect(
    repo: Repo, capsys: pytest.CaptureFixture[str]
) -> None:
    rows = [_row("waits", cost_s=9), _row("once")]
    code, status, _ = repo.run(capsys, rows, "--all", "--workers", "2")
    assert (code, status) == (1, {"waits": "FAIL", "once": "FAIL"})


def test_a_file_that_came_and_went_is_not_left_behind(
    repo: Repo, capsys: pytest.CaptureFixture[str]
) -> None:
    rows = [_row("transient", cost_s=9), _row("good")]
    code, _, _ = repo.run(capsys, rows, "--all", "--workers", "2")
    assert code == 0


def test_each_check_has_its_own_tmpdir(repo: Repo, capsys: pytest.CaptureFixture[str]) -> None:
    command = ["python", "scripts/tmpdir.py"]
    rows = [_row("t1", argv=command), _row("t2", argv=command)]
    assert repo.run(capsys, rows, "--all")[0] == 0
    used = {(repo.root.parent / "logs" / f"{i}.log").read_text().strip() for i in ("t1", "t2")}
    assert len(used) == 2 and not any(Path(path).exists() for path in used)


@pytest.mark.parametrize(("workers", "first"), [("1", "good"), ("2", "waits")])
def test_the_order(
    repo: Repo, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], workers: str,
    first: str,
) -> None:  # fmt: skip
    started: list[str] = []
    begin = gc.TreeWatch.begin
    monkeypatch.setattr(
        gc.TreeWatch, "begin", lambda self, name: (started.append(name), begin(self, name))
    )
    rows = [_row("good", cost_s=1), _row("waits", cost_s=9)]
    assert repo.run(capsys, rows, "--all", "--workers", workers)[0] == 0
    assert started[0] == first


def test_a_checks_own_processes_count_as_workers(listing: Any) -> None:
    """`s07_reference` starts 4: at 7 workers 3 others run beside it, not 6; at 2 none does."""
    several = {c.id: gc.processes(c) for c in listing.checks if gc.processes(c) > 1}
    assert several == {"s07_reference": 4}
    for count, beside in ((7, 3), (2, 0)):
        cores, most, lock, held = gc.Cores(count), [0, 0], threading.Lock(), threading.Event()

        def one(
            cores: Any = cores, most: list[int] = most, lock: Any = lock, held: Any = held
        ) -> None:
            with cores.taken(1):
                with lock:
                    most[0] += 1
                    most[1] = max(most[0], most[1])
                held.wait(0.05)
                with lock:
                    most[0] -= 1

        threads = [threading.Thread(target=one) for _ in range(12)]
        with cores.taken(4):
            for thread in threads:
                thread.start()
            held.wait(0.3)
            assert most[1] == beside
        for thread in threads:
            thread.join()
        assert most[0] == 0


@pytest.mark.parametrize(
    ("changed", "due"),
    [
        ("a.in", {"by_input", "unknown"}),
        ("out.json", {"by_output", "unknown"}),
        ("scripts/bad.py", {"by_script", "unknown"}),
        ("src/pkg/deep/m.py", {"by_glob", "unknown"}),
        ("README.md", {"unknown"}),
        ("lock.txt", {"by_input", "by_output", "by_script", "by_glob", "unknown"}),
    ],
)
def test_affected(
    repo: Repo, capsys: pytest.CaptureFixture[str], changed: str, due: set[str]
) -> None:
    good = ["python", "scripts/good.py"]
    rows = [
        _row("by_input", argv=good),
        _row("by_output", argv=good, inputs=["b.in"], outputs=["out.json"]),
        _row("by_script", argv=["python", "scripts/bad.py"], inputs=["b.in"]),
        _row("by_glob", argv=good, inputs=["src/**"]),
        _row("unknown", argv=good, inputs=None),
    ]
    repo.run(capsys, rows, "--list")
    path = repo.root / changed
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("changed", encoding="utf-8")  # untracked where it is new
    assert gc.main(["--affected", "HEAD", "--list", "--root", str(repo.root)]) == 0
    listed = {line.split("\t")[0] for line in capsys.readouterr().out.splitlines()}
    assert listed == due


def _selected(repo: Repo, capsys: pytest.CaptureFixture[str], base: str = "HEAD") -> set[str]:
    assert gc.main(["--affected", base, "--list", "--root", str(repo.root)]) == 0
    return {line.split("\t")[0] for line in capsys.readouterr().out.splitlines()}


def test_a_row_that_is_new_or_differs_from_the_base_is_due(
    repo: Repo, capsys: pytest.CaptureFixture[str]
) -> None:
    good = ["python", "scripts/good.py"]
    repo.run(capsys, [_row("same", argv=good), _row("misspelt", argv=good)], "--list")
    assert _selected(repo, capsys) == set()
    rows = [
        _row("same", argv=good),
        _row("misspelt", argv=[*good, "--rael"]),
        _row("new", argv=good),
    ]
    document = yaml.safe_load((repo.root / gc.LIST).read_text(encoding="utf-8"))
    document["checks"] = rows
    (repo.root / gc.LIST).write_text(yaml.safe_dump(document), encoding="utf-8")
    assert _selected(repo, capsys) == {"misspelt", "new"}


def test_every_row_is_due_where_the_base_has_no_list(
    repo: Repo, capsys: pytest.CaptureFixture[str]
) -> None:
    _git(repo.root, "add", "-A")
    _git(repo.root, "commit", "-q", "-m", "before the list")
    _git(repo.root, "branch", "before")
    repo.run(capsys, [_row("one"), _row("two")], "--list")
    assert _selected(repo, capsys, "before") == {"one", "two"}


SPAWNS = """import subprocess, sys, time
later = "import sys, time; time.sleep(2); open(sys.argv[1], 'w')"
subprocess.Popen([sys.executable, "-c", later, sys.argv[1]])
time.sleep(30)
"""


@pytest.mark.skipif(sys.platform == "win32", reason="process groups are POSIX")
def test_a_timeout_ends_the_whole_group(
    repo: Repo, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(gc, "TIMEOUT_FLOOR_S", 1)
    monkeypatch.setattr(gc, "TIMEOUT_FACTOR", 1)
    (repo.root / "scripts" / "spawns.py").write_text(SPAWNS, encoding="utf-8")
    left = repo.root.parent / "left-behind"
    rows = [_row("spawns", argv=["python", "scripts/spawns.py", str(left)])]
    code, status, out = repo.run(capsys, rows, "--all")
    assert (code, status) == (1, {"spawns": "FAIL"}) and "stopped after 1 s" in out
    time.sleep(2.5)
    assert not left.exists()


@pytest.mark.parametrize(
    ("row", "path"),
    [
        ("corpus_identity", "tests/fixtures/f0/x.json"),
        ("corpus_identity", "schemas/x.schema.json"),
        ("t08_support_matrix", "tests/test_x.py"),
        ("t08_support_matrix", "schemas/x.schema.json"),
        ("e01_d04_inventory", "assessment/lca/x.json"),
        ("e01_d04_inventory", "src/openflowsheet/_data/assessment/lca/x.json"),
        ("s07_reference", "benchmarks/s07/published_checks.yaml"),
        ("x10g_reference", "benchmarks/m01/components.yaml"),
        ("x10g_reference", "benchmarks/x08/components.yaml"),
        ("x10g_reference", "benchmarks/s10/records.yaml"),
    ],
)
def test_a_file_that_a_check_reads_makes_it_due(listing: Any, row: str, path: str) -> None:
    check = next(check for check in listing.checks if check.id == row)
    assert gc.is_due(check, listing.common_inputs, [path])


def test_an_unknown_id_is_an_error(repo: Repo, capsys: pytest.CaptureFixture[str]) -> None:
    assert repo.run(capsys, [_row("good")], "--id", "nope")[0] == 2
