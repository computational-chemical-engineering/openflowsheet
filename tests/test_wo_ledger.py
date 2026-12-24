"""scripts/wo_ledger.py: the work-order ledger check (brief docs/briefs/LINE07-LEDGER.md).

Each problem class runs against a small fixture tree in ``tmp_path``: four ADR stubs, one brief,
a decisions file and a git repository with a ``v0.6.0`` tag, a ``wp/`` merge into main and a
merge of main into a branch. The last test runs the live ledger.
"""

from __future__ import annotations

import contextlib
import copy
import importlib.util
import io
import subprocess
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

REPO = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("wo_ledger", REPO / "scripts" / "wo_ledger.py")
assert _spec is not None and _spec.loader is not None
wo_ledger = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(wo_ledger)

ADR_TEXT = {
    "docs/adr/0063-F4-property-methods.md": (
        "## Exit tests\n\n- **E-F4-1** one.\n\n## Work orders\n\n| 1 | **F4-WO1** x | y |\n"
    ),
    "docs/adr/0064-F5-phase-equilibrium.md": (
        "## Exit tests\n\n- **E-F5-1** one.\n\n## Work orders\n\n| 1 | **F5-WO1** x | y |\n"
    ),
    "docs/adr/0065-F6-unit-model-framework.md": (
        "## Exit tests\n\n- **E-F6-1** one.\n\n## Work orders\n\nWO1 is built as **S1**.\n\n"
        "| 1 | **F6-WO1** x | y |\n"
    ),
    "docs/adr/0067-F8-identity-replay-evidence.md": (
        "## Exit tests\n\n- **E-F8-1** out of scope.\n\n## Work orders\n\n"
        "| 1 | **F8-WO1** x | E-F8-1 |\n| 4 | **F8-WO4** x | E-F8-7 |\n"
        "| 6 | **F8-WO6** x | E-F8-2 |\n"
    ),
}


def _git(root: Path, *args: str) -> str:
    cmd = ["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
    out = subprocess.run([*cmd, *args], capture_output=True, text=True, check=True)
    return out.stdout.strip()


def _commit(root: Path, name: str) -> None:
    (root / name).write_text(name, encoding="utf-8")
    _git(root, "add", name)
    _git(root, "commit", "-q", "-m", f"add {name}")


@pytest.fixture(scope="module")
def tree(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, dict[str, str]]:
    """A fixture repository; returns its root and the merge shas by name."""
    root = tmp_path_factory.mktemp("ledger")
    _git(root, "init", "-q", "-b", "main")
    for path, text in ADR_TEXT.items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(text, encoding="utf-8")
    (root / "docs/briefs").mkdir(parents=True)
    (root / "docs/briefs/LINE07-A.md").write_text("# LINE07-A\n", encoding="utf-8")
    (root / "docs/DEC.md").write_text("# log\n- F4-WO1 judged PASS\n", encoding="utf-8")
    _git(root, "add", "docs")
    _git(root, "commit", "-q", "-m", "base")
    _git(root, "tag", "v0.6.0")
    _git(root, "checkout", "-q", "-b", "wp/A")
    _commit(root, "a.txt")
    _git(root, "checkout", "-q", "main")
    _git(root, "merge", "-q", "--no-ff", "wp/A", "-m", "Merge wp/A: the A work")
    shas = {"A": _git(root, "rev-parse", "HEAD")}
    _git(root, "checkout", "-q", "-b", "wp/B", "v0.6.0")
    _commit(root, "b.txt")
    _git(root, "merge", "-q", "--no-ff", "main", "-m", "Merge main into wp/B")
    _git(root, "checkout", "-q", "main")
    _git(root, "merge", "-q", "--no-ff", "wp/B", "-m", "Merge wp/B: the B work")
    shas["B"] = _git(root, "rev-parse", "HEAD")
    _git(root, "checkout", "-q", "-b", "wp/C", "v0.6.0")
    _commit(root, "c.txt")
    shas["C"] = _git(root, "rev-parse", "HEAD")
    _git(root, "checkout", "-q", "main")
    return root, shas


def _wo(rid: str, status: str, **kw: object) -> dict:
    row = {"id": rid, "aliases": [], "lane": "Opus", "status": status, "order": None}
    row.update(kw)
    return row


@pytest.fixture
def clean(tree: tuple[Path, dict[str, str]]) -> dict:
    _, shas = tree
    a = shas["A"][:8]
    return {
        "format": "wo-ledger-v1",
        "line": "0.7",
        "workorders": [
            _wo(
                "F4-WO1",
                "merged",
                merge=a,
                brief="docs/briefs/LINE07-A.md",
                judgment="docs/DEC.md:2",
            ),
            _wo("F5-WO1", "open", order=1, closes=["E-F5-1"]),
            _wo("F6-WO1", "merged", merge=a),
            _wo("F6-S1", "merged", merge=a),
            _wo("F8-WO1", "merged", merge=a),
            _wo("F8-WO4", "merged", merge=a),
            _wo("F8-WO6", "merged", merge=a),
        ],
        "exits": [
            {"id": "E-F4-1", "status": "met", "by": []},
            {"id": "E-F5-1", "status": "open", "by": ["F5-WO1"]},
            {"id": "E-F6-1", "status": "met", "by": []},
            {"id": "E-F8-7", "status": "met", "by": []},
            {"id": "E-F8-2", "status": "met", "by": []},
        ],
        "line_items": [{"id": "L1", "status": "met", "by": []}],
        "non_wo_merges": [{"merge": shas["B"][:8], "reason": "fixture"}],
    }


def _run(root: Path, ledger: dict, tmp_path: Path, *args: str) -> tuple[int, list[str]]:
    path = tmp_path / "ledger.yaml"
    path.write_text(yaml.safe_dump(ledger, sort_keys=False), encoding="utf-8")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = wo_ledger.main([*args, "--root", str(root), "--ledger", str(path)])
    return code, buf.getvalue().splitlines()


def _problems(tree, ledger, tmp_path) -> list[str]:
    code, out = _run(tree[0], ledger, tmp_path, "--check")
    assert out[0].startswith("WO-LEDGER 0.7: wo ")
    assert (code == 0) == (len(out) == 1)
    return out[1:]


def test_clean_fixture_passes(tree, clean, tmp_path):
    code, out = _run(tree[0], clean, tmp_path, "--check")
    assert code == 0, out
    assert out == [
        "WO-LEDGER 0.7: wo 7 (merged 6, judged-pass 0, running 0, briefed 0, open 1, moved 0, "
        "dropped 0, judged-miss 0); exits 5 (met 4, partly 0, open 1, moved 0); "
        "line items 1 (met 1, open 0); problems 0"
    ]


def test_unknown_status(tree, clean, tmp_path):
    led = copy.deepcopy(clean)
    led["workorders"][2]["status"] = "done"
    led["exits"][0]["status"] = "closed"
    probs = _problems(tree, led, tmp_path)
    assert "wo F6-WO1: unknown status 'done'" in probs
    assert "exit E-F4-1: unknown status 'closed'" in probs


def test_duplicate_id_or_alias(tree, clean, tmp_path):
    led = copy.deepcopy(clean)
    led["workorders"][2]["aliases"] = ["F5-WO1"]
    assert "wo: duplicate id or alias F5-WO1" in _problems(tree, led, tmp_path)


def test_bold_adr_id_unresolved(tree, clean, tmp_path):
    led = copy.deepcopy(clean)
    led["workorders"][3]["id"] = "F6-S1x"
    assert "adr: bold WO id S1 (F6-S1) is neither an id nor an alias" in _problems(
        tree, led, tmp_path
    )


def test_bare_bold_id_resolves_by_alias(tree, clean, tmp_path):
    led = copy.deepcopy(clean)
    led["workorders"][3] = _wo("F6-W4b", "merged", merge=tree[1]["A"], aliases=["F6-S1"])
    assert _problems(tree, led, tmp_path) == []


def test_exit_missing_twice_and_unknown(tree, clean, tmp_path):
    led = copy.deepcopy(clean)
    led["exits"][4]["id"] = "E-F8-9"
    led["exits"].append({"id": "E-F4-1", "status": "met", "by": []})
    probs = _problems(tree, led, tmp_path)
    assert "exit E-F8-2: in an ADR exit section, missing from exits" in probs
    assert "exit E-F4-1: listed 2 times" in probs
    assert "exit E-F8-9: named in none of the line's ADRs" in probs


def test_open_exit_needs_live_owner(tree, clean, tmp_path):
    led = copy.deepcopy(clean)
    led["exits"][1]["by"] = []
    led["line_items"].append({"id": "L2", "status": "open", "by": ["F9-WO1"]})
    led["line_items"].append({"id": "L3", "status": "open", "by": ["F6-WO1"]})
    probs = _problems(tree, led, tmp_path)
    assert "exit E-F5-1: status open with empty by" in probs
    assert "line item L2: by names unknown WO F9-WO1" in probs
    assert "line item L3: by names only merged/moved/dropped WOs" in probs


def test_partly_with_rest_moved_needs_no_owner(tree, clean, tmp_path):
    led = copy.deepcopy(clean)
    led["exits"][0] = {"id": "E-F4-1", "status": "partly", "by": [], "moved_by": "docs/DEC.md:2"}
    assert _problems(tree, led, tmp_path) == []


def test_merged_not_ancestor_of_main(tree, clean, tmp_path):
    led = copy.deepcopy(clean)
    led["workorders"][2]["merge"] = tree[1]["C"][:8]
    led["workorders"][4]["merge"] = "deadbeef"
    probs = _problems(tree, led, tmp_path)
    assert f"wo F6-WO1: merge {tree[1]['C'][:8]} is not an ancestor of main" in probs
    assert "wo F8-WO1: merge deadbeef is not an ancestor of main" in probs


def test_briefed_without_brief_file(tree, clean, tmp_path):
    led = copy.deepcopy(clean)
    led["workorders"][1].update(status="briefed", brief="docs/briefs/LINE07-none.md")
    led["workorders"].append(_wo("F5-WO2", "running", order=2))
    probs = _problems(tree, led, tmp_path)
    assert "wo F5-WO1: brief docs/briefs/LINE07-none.md does not exist" in probs
    assert "wo F5-WO2: status running without a brief" in probs


def test_judgment_anchor(tree, clean, tmp_path):
    led = copy.deepcopy(clean)
    led["workorders"][0]["judgment"] = "docs/DEC.md:1"
    led["workorders"][2]["judgment"] = "docs/NONE.md:1"
    probs = _problems(tree, led, tmp_path)
    assert "wo F4-WO1: judgment anchor docs/DEC.md:1 does not mention the WO or an alias" in probs
    assert "wo F6-WO1: judgment anchor docs/NONE.md:1 names no existing file" in probs


def test_order_duplicated_or_missing(tree, clean, tmp_path):
    led = copy.deepcopy(clean)
    led["workorders"].append(_wo("F5-WO2", "open", order=1))
    led["workorders"].append(_wo("F5-WO3", "open"))
    probs = _problems(tree, led, tmp_path)
    assert "wo F5-WO2: order 1 duplicated among open WOs" in probs
    assert "wo F5-WO3: status open without an order" in probs


def test_brief_without_ledger_row(tree, clean, tmp_path):
    led = copy.deepcopy(clean)
    del led["workorders"][0]["brief"]
    probs = _problems(tree, led, tmp_path)
    assert "brief without ledger row: docs/briefs/LINE07-A.md" in probs
    led["non_wo_briefs"] = ["docs/briefs/LINE07-A.md"]
    assert _problems(tree, led, tmp_path) == []


def test_merge_without_ledger_row(tree, clean, tmp_path):
    led = copy.deepcopy(clean)
    del led["non_wo_merges"]
    probs = _problems(tree, led, tmp_path)
    assert probs == [f"merge without ledger row: {tree[1]['B'][:8]} Merge wp/B: the B work"]
    led["non_wo_merges"] = [{"merge": tree[1]["B"][:8]}]
    assert _problems(tree, led, tmp_path) == [f"non_wo_merges: {tree[1]['B'][:8]} without a reason"]


def test_ready(tree, clean, tmp_path):
    code, out = _run(tree[0], clean, tmp_path, "--ready")
    assert code == 1
    assert out == ["WO-LEDGER 0.7 ready: NO (2 blocking)", "F5-WO1", "E-F5-1"]
    led = copy.deepcopy(clean)
    led["workorders"][1]["status"] = "merged"
    led["workorders"][1]["merge"] = tree[1]["A"]
    led["exits"][1]["status"] = "met"
    assert _run(tree[0], led, tmp_path, "--ready") == (0, ["WO-LEDGER 0.7 ready: YES (0 blocking)"])
    led["workorders"][0].update(status="judged-pass", branch="wp/A", merge=None)
    code, out = _run(tree[0], led, tmp_path, "--ready")
    assert code == 1
    assert out[1:] == ["F4-WO1 (judged-pass, wp/A not merged)"]


def test_ready_counts_a_miss_until_it_is_closed(tree, clean, tmp_path):
    led = copy.deepcopy(clean)
    led["workorders"][1].update(status="judged-miss", closed_by=["F5-WO2"])
    led["exits"][1]["status"] = "met"
    led["workorders"].append(_wo("F5-WO2", "judged-miss", closed_by=["F5-WO3"]))
    led["workorders"].append(_wo("F5-WO3", "running", order=2, brief="docs/briefs/LINE07-A.md"))
    _, out = _run(tree[0], led, tmp_path, "--ready")
    assert out[1:] == ["F5-WO1", "F5-WO2", "F5-WO3"]
    led["workorders"][-1]["status"] = "judged-pass"
    assert _run(tree[0], led, tmp_path, "--ready")[0] == 0
    assert "judged-miss 2" in _run(tree[0], led, tmp_path, "--check")[1][0]
    led["workorders"][-2]["closed_by"] = ["F5-WO1"]  # a cycle closes nothing
    _, out = _run(tree[0], led, tmp_path, "--ready")
    assert out[1:] == ["F5-WO1", "F5-WO2"]
    del led["workorders"][-2]["closed_by"]
    _, out = _run(tree[0], led, tmp_path, "--ready")
    assert out[1:] == ["F5-WO1", "F5-WO2"]


def test_closed_by_names_known_wos_of_a_miss(tree, clean, tmp_path):
    led = copy.deepcopy(clean)
    led["workorders"][0]["closed_by"] = ["F9-WO1"]
    probs = _problems(tree, led, tmp_path)
    assert "wo F4-WO1: closed_by on status merged" in probs
    assert "wo F4-WO1: closed_by names unknown WO F9-WO1" in probs


def test_state_file_quotes_summary(tree, clean, tmp_path):
    state = tmp_path / "STATE.md"
    state.write_text("stale: WO-LEDGER 0.7: wo 1\n", encoding="utf-8")
    probs = _problems(tree, clean, tmp_path)
    assert probs == []
    code, out = _run(tree[0], clean, tmp_path, "--check", "--state", str(state))
    assert code == 1
    assert out[1:] == [f"state {state}: does not quote the current summary line"]
    good = _run(tree[0], clean, tmp_path, "--check")[1][0]
    state.write_text(f"Ledger: {good}\n", encoding="utf-8")
    assert _run(tree[0], clean, tmp_path, "--check", "--state", str(state)) == (0, [good])


def test_next_lists_open_in_order(tree, clean, tmp_path):
    led = copy.deepcopy(clean)
    led["workorders"].append(_wo("F5-WO0", "running", order=0, brief="docs/briefs/LINE07-A.md"))
    code, out = _run(tree[0], led, tmp_path, "--next")
    assert code == 0
    assert out == ["0 F5-WO0 Opus running -", "1 F5-WO1 Opus open E-F5-1"]


def test_unknown_line_is_one_problem(tree, clean, tmp_path):
    led = {**clean, "line": "0.1"}
    code, out = _run(tree[0], led, tmp_path, "--check")
    assert code == 1
    assert out[1:] == ["ledger: line '0.1' is not one of 0.7, 0.8"]


def test_merges_after_the_end_tag_belong_to_the_next_line(tree, clean, tmp_path):
    led = {**clean, "non_wo_merges": []}
    missing = f"merge without ledger row: {tree[1]['B'][:8]} Merge wp/B: the B work"
    assert missing in _problems(tree, led, tmp_path)
    _git(tree[0], "tag", "v0.7.0", tree[1]["A"])
    try:
        assert _problems(tree, led, tmp_path) == []
    finally:
        _git(tree[0], "tag", "-d", "v0.7.0")


@pytest.mark.parametrize("line", sorted(wo_ledger.LINES))
def test_live_ledger_passes(line):
    cfg = wo_ledger.LINES[line]
    if not (REPO / cfg.ledger).is_file():
        pytest.skip(f"no live {line} ledger in this tree")
    for ref in (cfg.base_tag, "main"):
        probe = ["git", "-C", str(REPO), "rev-parse", "--verify", "-q", ref]
        if subprocess.run(probe, capture_output=True, check=False).returncode != 0:
            pytest.skip(f"{ref} absent in this clone")
    shallow = ["git", "-C", str(REPO), "rev-parse", "--is-shallow-repository"]
    if (
        subprocess.run(shallow, capture_output=True, text=True, check=False).stdout.strip()
        == "true"
    ):
        pytest.skip("shallow clone")
    ledger = yaml.safe_load((REPO / cfg.ledger).read_text(encoding="utf-8"))
    assert wo_ledger.check(REPO, ledger) == []
