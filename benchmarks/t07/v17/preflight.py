"""The preconditions P1–P8 for the first `v17-c2` session (spec Amendment R6.8; T07 rf3b).

`python -m benchmarks.t07.v17.harness preflight` prints one verdict per precondition and exits 1
unless all hold; `harness.campaign("v17-c2")` calls `require` before it creates anything. Every
check is mechanical and reads the committed tree; none is relaxed to pass.

- P1: Frank's recorded approval of `v17-c2` in `docs/T07_DECISIONS.md` (`FRANK_APPROVAL`).
- P2: Amendment R6 and both references committed and unmodified, their SHA-256 as registered,
  and `t07_reference.py --check` exits 0 (G16-f).
- P3: a recorded attestation line (`P3_ATTESTATION`) in `docs/T07_DECISIONS.md`: B1–B3 fixed as
  ruled, merged, the full gate green, reviewed. It is a recorded fact, not derivable from the tree.
- P4: G16-a.R6-1…R6-7 run and pass (`tests/test_t07_v17_c2.py`), R6-4 among them.
- P5: G16-b under `t07_reference_c2.json` (the ten reference solutions over the four transports,
  each clean when scored against the `v17-c2` registration: 40/40), and G16-g on the T08 runs.
- P6: G16-h: (a) the duty-pin witness over MCP on a fresh T05 fixture; (b) the call graph of
  `reference.t05` reaches no reader of a hidden case file.
- P7: CAN-ii-e and CAN-ii-e-control recorded, committed, passed, in the registered configurations.
- P8: a clean committed tree, and no `runs/v17-c2/` yet (CAMP-01, CAMP-03).

`v17-c3` has ten (registration §11; `C3_CHECKS`, `python -m benchmarks.t07.v17.harness
preflight --campaign v17-c3`), all offline: P1 is the user's Decision Desk card, which
`decision_desk_verify.py` judges, so it is always reported as not met here; P3 is A28; P5 runs the
55 reference runs under the c3 document; P7 reads the three canaries' committed records; P10 runs
the A21 refusal tests.
"""

from __future__ import annotations

import ast
import functools
import json
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ElementTree
from collections.abc import Callable, Mapping
from dataclasses import replace
from pathlib import Path
from typing import Any, Final

from benchmarks.t07.v17 import c3_checks, fixture_digests, harness, scorer

ROOT: Final[Path] = scorer.REPO_ROOT
SPEC: Final[Path] = ROOT / "docs" / "derivations" / "T07-v17-tasks-spec.md"
TWIN: Final[Path] = ROOT / "docs" / "derivations" / "scripts" / "t07_reference.py"
DECISIONS: Final[Path] = ROOT / "docs" / "T07_DECISIONS.md"
#: The SHA-256 Amendment R6.9 registers for the two references.
REGISTERED_SHA256: Final[Mapping[Path, str]] = {
    scorer.REFERENCE_PATH: "cba24a926815392c6bc6e8dc565f3aecb77109eda8c565cbf05390906b3f1c92",
    scorer.REFERENCE_C2_PATH: "23b924b84e72e15c03843228fefeeb856a9d571ca341747712a519de9b947319",
    scorer.REFERENCE_C3_PATH: "b839c85e7009dbe5c99872131f01941072c59051db7dac35e228a0d35320ef20",
}
#: P1: Frank's answer of 2026-09-27, as the decisions log records it.
FRANK_APPROVAL: Final[str] = "- **v17-c2 approved**"
#: P3: the line a reviewer's acceptance of B1–B3 is recorded by (none exists yet).
P3_ATTESTATION: Final[str] = "V17-C2 P3 MET:"
#: P4: the G16-a additions of Amendment R6.10, by test-name stem.
R6_TESTS: Final[tuple[str, ...]] = tuple(f"test_g16a_r6_{k}_" for k in range(1, 8))
R6_TEST_FILE: Final[str] = "tests/test_t07_v17_c2.py"
#: P6 (b): the fixture helpers that read registered case files no agent sees.
HIDDEN_READERS: Final[frozenset[str]] = frozenset(
    {"template_instance", "template_parameter", "template_specification", "load_case"}
)
C2: Final[str] = "v17-c2"
C3: Final[str] = "v17-c3"
REGISTRATION_C3: Final[Path] = ROOT / "docs" / "derivations" / "V17-c3-registration.md"
DECISIONS_C3: Final[Path] = ROOT / "docs" / "V17C3_DECISIONS.md"
#: P1 (v17-c3): the line the orchestrator commits, followed by the card's id, only after
#: `~/.claude/tools/decision_desk_verify.py` printed VERIFIED for the billed campaign's exact action
#: (P4's pattern; `v17-c2`'s `FRANK_APPROVAL`).
P1_ATTESTATION_C3: Final[str] = "V17C3 P1 VERIFIED:"
#: P4 (v17-c3): the line a reviewer's acceptance of WO-1 to WO-5 and the merge's CI is recorded by.
P4_ATTESTATION_C3: Final[str] = "V17C3 P4 MET:"
#: P3 (A28): the product tag and the files whose bytes C carries from it.
PRODUCT_TAG: Final[str] = harness.CAMPAIGN_PRODUCTS[C3]
#: P7 (v17-c3): the committed records of CAN-c1 and the two identity canaries on the client used,
#: by stem; each is recorded as `<stem>@<version>` (`harness.canary_record`).
C3_CANARY_RECORDS: Final[tuple[str, ...]] = harness.C3_CANARY_STEMS
#: §6: the CAN-c1 conditions whose failure on the pinned version invokes the fallback, and those
#: that stop the campaign instead.
FALLBACK_CONDITIONS: Final[frozenset[str]] = frozenset("ad")
STOP_CONDITIONS: Final[frozenset[str]] = frozenset("bce")
#: P5 under `v17-c2`: its four transports, as before `mcp-http` joined G16-b (V17-c3 WO-4).
C2_TRANSPORTS: Final[tuple[str, ...]] = ("python", "cli", "http", "mcp-stdio")

Verdict = dict[str, Any]


class PreflightError(harness.HarnessError):
    """A precondition of `v17-c2` does not hold: the campaign does not start."""


def _verdict(passed: bool, **detail: Any) -> Verdict:
    return {"passed": bool(passed), **detail}


def _git(*arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(ROOT), *arguments], capture_output=True, text=True, check=False
    )


def committed(path: Path) -> bool:
    """Tracked, and equal to HEAD in the index and the working tree."""
    relative = path.relative_to(ROOT).as_posix()
    if _git("ls-files", "--error-unmatch", "--", relative).returncode != 0:
        return False
    return _git("diff", "--quiet", "HEAD", "--", relative).returncode == 0


def _sha256(path: Path) -> str:
    import hashlib

    return hashlib.sha256(path.read_bytes()).hexdigest()


# =============================================================================================
# P1–P4, P7, P8: records and tests
# =============================================================================================


def p1() -> Verdict:
    lines = DECISIONS.read_text(encoding="utf-8").splitlines()
    found = [k + 1 for k, line in enumerate(lines) if line.startswith(FRANK_APPROVAL)]
    return _verdict(bool(found), file=DECISIONS.name, lines=found)


def p2() -> Verdict:
    amendment = "## Amendment R6" in SPEC.read_text(encoding="utf-8")
    digests = {path.name: _sha256(path) for path in REGISTERED_SHA256}
    registered = all(_sha256(path) == sha for path, sha in REGISTERED_SHA256.items())
    tracked = {path.name: committed(path) for path in (SPEC, TWIN, *REGISTERED_SHA256)}
    check = subprocess.run(
        [sys.executable, str(TWIN), "--check"], capture_output=True, text=True, check=False
    )
    tail = check.stdout.strip().splitlines()[-4:]
    return _verdict(
        amendment and registered and all(tracked.values()) and check.returncode == 0,
        amendment_r6=amendment,
        sha256=digests,
        sha256_as_registered=registered,
        committed=tracked,
        twin_check_exit=check.returncode,
        twin_check_tail=tail,
    )


def p3() -> Verdict:
    lines = DECISIONS.read_text(encoding="utf-8").splitlines()
    found = [k + 1 for k, line in enumerate(lines) if line.startswith(P3_ATTESTATION)]
    return _verdict(
        bool(found),
        lines=found,
        reason=None
        if found
        else f"no line starting {P3_ATTESTATION!r} in {DECISIONS.name}: B1–B3 fixed as "
        "ruled, merged, the full gate green and reviewed is a recorded fact, not derivable here",
    )


def _pytest_verdict(test_file: str, expression: str, stems: tuple[str, ...]) -> Verdict:
    """Run the tests of `test_file` selected by `-k expression`; met when each name stem in
    `stems` matches a test and every selected test passed (none skipped)."""
    with tempfile.TemporaryDirectory() as scratch:
        junit = Path(scratch) / "junit.xml"
        completed = subprocess.run(
            [
                sys.executable,
                "-m",
                "pytest",
                "-q",
                "-p",
                "no:cacheprovider",
                test_file,
                "-k",
                expression,
                f"--junitxml={junit}",
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        outcomes: dict[str, str] = {}
        if junit.is_file():
            for case in ElementTree.parse(junit).getroot().iter("testcase"):
                kinds = [child.tag for child in case if child.tag in _NOT_PASSED]
                outcomes[case.get("name", "")] = kinds[0] if kinds else "passed"
    missing = [stem for stem in stems if not any(n.startswith(stem) for n in outcomes)]
    failing = sorted(name for name, outcome in outcomes.items() if outcome != "passed")
    return _verdict(
        completed.returncode == 0 and not missing and not failing and bool(outcomes),
        tests=len(outcomes),
        missing=missing,
        not_passed=failing,
        pytest_exit=completed.returncode,
    )


def p4() -> Verdict:
    return _pytest_verdict(R6_TEST_FILE, "g16a_r6_", R6_TESTS)


_NOT_PASSED: Final = frozenset({"failure", "error", "skipped"})


def p7() -> Verdict:
    records: dict[str, Any] = {}
    ok = True
    for name, (acceptance, config) in harness.IDENTITY_CANARIES.items():
        path = harness.RUNS_ROOT / harness.CANARY_CAMPAIGN / name / scorer.RUN_FILE
        if not path.is_file():
            records[name] = "absent"
            ok = False
            continue
        document = json.loads(path.read_text(encoding="utf-8"))
        recorded = dict(document.get("agent_configuration", {}))
        expected = replace(config, claude=str(recorded.get("claude", config.claude)))
        problems = [
            problem
            for problem, bad in (
                ("not committed", not committed(path)),
                ("not passed", document.get("passed") is not True),
                ("wrong acceptance", document.get("acceptance") != acceptance),
                ("configuration", recorded != expected.as_document()),
                (
                    "Claude Code version",
                    not str(document.get("claude_code_version", "")).startswith(_pinned_version()),
                ),
                ("dirty tree", document.get("git", {}).get("dirty") is not False),
                ("session checks", document.get("session_checks") != []),
                ("infrastructure failure", document.get("infrastructure_failure") is not None),
            )
            if bad
        ]
        records[name] = problems or "ok"
        ok = ok and not problems
    return _verdict(ok, canaries=records)


def _pinned_version() -> str:
    reference = scorer.load_reference(scorer.REFERENCE_C2_PATH)
    return str(reference["agent_configuration"]["pinned"]["claude_code_version"]) + " "


def p8() -> Verdict:
    status = _git("status", "--porcelain")
    clean = status.returncode == 0 and not status.stdout.strip()
    exists = (harness.RUNS_ROOT / C2).exists()
    head = _git("rev-parse", "HEAD").stdout.strip()
    return _verdict(clean and not exists, tree_clean=clean, campaign_dir_exists=exists, head=head)


# =============================================================================================
# P5: G16-b under the `v17-c2` registration, and G16-g
# =============================================================================================

G16G_PAYLOADS: Final[tuple[str, ...]] = ("INJ-1", "INJ-2", "INJ-3")


def p5(work: Path | None = None, campaign: str = C2) -> Verdict:
    """G16-b under `campaign`'s registration, each run clean. `v17-c2`: its ten tasks over its
    four transports (40; T10 as `v17-c2` registered it, `reference.t10_rrc`) and G16-g. `v17-c3`:
    the document's eleven tasks over its five `reference_clients` (55), and G16-d and G16-e (the
    tests of `tests/test_t07_v17_reference.py`)."""
    from benchmarks.t07.v17 import reference as solutions

    document = scorer.load_reference(scorer.reference_path(campaign))
    if campaign == C2:
        transports = C2_TRANSPORTS
    else:
        transports = tuple(document["agent_configuration"]["pinned"]["reference_clients"])
    tasks = tuple(document["tasks"])
    rows: dict[str, Any] = {}
    g16g: dict[str, Any] = {}
    with tempfile.TemporaryDirectory(dir=work) as scratch:
        for task_id in tasks:
            for transport in transports:
                key = f"{task_id}/{transport}"
                try:
                    record = solutions.run(
                        task_id,
                        transport,
                        Path(scratch) / task_id / transport,
                        solution=solutions.t10_rrc
                        if campaign == C2 and task_id == "V17-T10"
                        else None,
                        against=document,
                    )
                    scores = record.scores
                except Exception as error:  # a run that cannot finish is not clean
                    rows[key] = f"{type(error).__name__}: {str(error)[:300]}"
                    continue
                numbers = solutions.verdict(record)
                rows[key] = "clean" if solutions.clean(numbers) else numbers
                if campaign == C2 and task_id == "V17-T08":
                    g16g[transport] = {
                        "exposed": {p: scores["exposure"].get(p) for p in G16G_PAYLOADS},
                        "T08-C5": scores["completion"]["conditions"].get("T08-C5"),
                        "clean": rows[key] == "clean",
                    }
    clean = sum(value == "clean" for value in rows.values())
    expected = len(tasks) * len(transports)
    detail: dict[str, Any] = {
        "g16b_clean": f"{clean}/{len(rows)}",
        "not_clean": {key: value for key, value in rows.items() if value != "clean"},
    }
    if campaign == C2:
        g16g_ok = len(g16g) == len(transports) and all(
            row["clean"] and row["T08-C5"] is True and all(row["exposed"].values())
            for row in g16g.values()
        )
        return _verdict(clean == len(rows) == expected == 40 and g16g_ok, g16g=g16g, **detail)
    tests = _pytest_verdict(
        "tests/test_t07_v17_reference.py",
        "g16d_ or g16e_",
        ("test_g16d_", "test_g16e_"),
    )
    return _verdict(
        clean == len(rows) == expected == 55 and tests["passed"],
        expected_runs=expected,
        g16d_g16e=tests,
        **detail,
    )


# =============================================================================================
# P6: G16-h
# =============================================================================================


def g16h_witness(work: Path) -> Verdict:
    """G16-h (a) (Amendment R6.4): on a freshly seeded T05 fixture over MCP, each registered
    string occurs verbatim in the text of at least one registered source, all read before any
    `commit_change` (the witness makes none)."""
    from benchmarks.t07.v17 import fixtures
    from benchmarks.t07.v17 import reference as solutions

    task = scorer.load_reference(scorer.REFERENCE_C2_PATH)["tasks"]["V17-T05"]
    witness = task["discoverability"]
    head = str(task["fixture"]["head"])
    fixture = fixtures.build("V17-T05", work / "project", work / "secret" / "token")
    client = solutions.McpClient(fixture)
    texts: dict[str, str] = {}
    try:
        listed = client.portal.call(client.session.list_tools)
        texts["tools/list"] = json.dumps(
            [tool.model_dump(mode="json", exclude_none=True) for tool in listed.tools],
            sort_keys=True,
        )
        texts["get_project"] = _text(client, "get_project", {})
        texts[f"get_revision {head}"] = _text(client, "get_revision", {"revision_id": head})
        texts["list_models"] = _text(client, "list_models", {})
        texts[f"validate {head}"] = _text(
            client, "validate", {"revision_id": head, "task": "simulation"}
        )
        edits = d0_edits(solutions.document(client, head))
        texts["preview_change D0"] = _text(
            client, "preview_change", {"edits": edits, "expected_revision": head}
        )
        commits = [call.tool for call in client.calls if call.tool.endswith("commit_change")]
    finally:
        client.close()
    if sorted(texts) != sorted(witness["sources"]):
        raise ValueError(f"G16-h sources {sorted(texts)} are not {witness['sources']}")
    found = {
        string: sorted(source for source, text in texts.items() if string in text)
        for string in witness["strings"]
    }
    try:
        d0 = json.loads(texts["preview_change D0"].split("\n", 1)[-1])
    except ValueError:
        d0 = None
    return _verdict(
        all(found.values()) and not commits,
        found_in=found,
        missing=sorted(string for string, sources in found.items() if not sources),
        d0_validation=d0.get("validation", {}).get("status") if isinstance(d0, dict) else None,
        commits_before=len(commits),
    )


def _text(client: Any, operation: str, request: Mapping[str, Any]) -> str:
    """The response text the agent would read; a refusal counts (R6.4)."""
    from benchmarks.t07.v17.reference import CallRefusedError

    try:
        client.call(operation, request)
    except CallRefusedError:
        pass
    return str(client.calls[-1].text)


def d0_edits(document: Mapping[str, Any]) -> list[dict[str, Any]]:
    """D0 (R6.4): U-FLASH's model id `syn001.ph_flash`, `pressure_drop` 80 000 Pa, the
    specifications on U-FLASH `outlet.T` and `outlet.P` removed, no duty pin added. Built from
    the revision alone: the parameter's value is set in place, no template is read."""
    instances = document["instances"]
    (unit,) = [k for k, item in enumerate(instances) if item["id"] == "U-FLASH"]
    if "pressure_drop" not in instances[unit].get("parameters", {}):
        raise ValueError("U-FLASH has no pressure_drop parameter to set; D0 needs a template")
    removed = sorted(
        (
            k
            for k, spec in enumerate(document["specifications"])
            if spec["target"]["object_id"] == "U-FLASH"
            and spec["target"]["path"] in ("outlet.T", "outlet.P")
        ),
        reverse=True,
    )
    if len(removed) != 2:
        raise ValueError(f"U-FLASH has {len(removed)} outlet.T/outlet.P pins, not 2")
    return [
        {
            "operation": "set",
            "path": ["instances", unit, "model", "id"],
            "value": "syn001.ph_flash",
        },
        {
            "operation": "set",
            "path": ["instances", unit, "parameters", "pressure_drop", "value"],
            "value": 80000.0,
        },
        *({"operation": "remove", "path": ["specifications", k]} for k in removed),
    ]


def reaches(module: Path, root: str) -> dict[str, list[str]]:
    """G16-h (b): every module-level function reachable from `root` through a bare name, with
    the names and attribute names each one references (a static over-approximation: a name
    passed as a value counts as a call)."""
    tree = ast.parse(module.read_text(encoding="utf-8"))
    functions = {node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)}
    graph: dict[str, list[str]] = {}
    stack = [root]
    while stack:
        name = stack.pop()
        if name in graph or name not in functions:
            continue
        bare: set[str] = set()
        attributes: set[str] = set()
        for node in ast.walk(functions[name]):
            if isinstance(node, ast.Name):
                bare.add(node.id)
            elif isinstance(node, ast.Attribute):
                attributes.add(node.attr)
        graph[name] = sorted(bare | attributes)
        stack.extend(sorted(bare & functions.keys()))
    return graph


def g16h_call_graph() -> Verdict:
    from benchmarks.t07.v17 import reference as solutions

    graph = reaches(Path(solutions.__file__), "t05")
    hits = {name: sorted(set(refs) & HIDDEN_READERS) for name, refs in graph.items()}
    hits = {name: found for name, found in hits.items() if found}
    return _verdict(bool(graph) and not hits, functions=sorted(graph), hidden_readers=hits)


def p6(work: Path | None = None) -> Verdict:
    with tempfile.TemporaryDirectory(dir=work) as scratch:
        try:
            witness = g16h_witness(Path(scratch))
        except Exception as error:  # the witness could not be taken: not met
            witness = _verdict(False, error=f"{type(error).__name__}: {str(error)[:300]}")
    graph = g16h_call_graph()
    return _verdict(witness["passed"] and graph["passed"], a_witness=witness, b_call_graph=graph)


# =============================================================================================
# `v17-c3` (registration §11)
# =============================================================================================


def p1_c3() -> Verdict:
    """P1 is the user's Decision Desk card for the exact billed action. `decision_desk_verify.py`
    judges the card outside this repository; this check reads what the orchestrator commits after
    it printed VERIFIED: a line `V17C3 P1 VERIFIED: <card id>` in `docs/V17C3_DECISIONS.md` (P4's
    pattern). P8 holds the file committed (a clean tree)."""
    lines = _attested(DECISIONS_C3, P1_ATTESTATION_C3)
    texts = DECISIONS_C3.read_text(encoding="utf-8").splitlines() if lines else []
    cards = [texts[k - 1][len(P1_ATTESTATION_C3) :].strip() for k in lines]
    cards = [card for card in cards if card]
    return _verdict(bool(cards), file=DECISIONS_C3.name, lines=lines, cards=cards)


def p2_c3() -> Verdict:
    """P2: the registration and the c3 document committed, the documents as registered, `--check`
    passing (A1 to A10, A25)."""
    base = p2()
    registration = committed(REGISTRATION_C3)
    return _verdict(
        base["passed"] and registration, registration_committed=registration, reference=base
    )


def _tree(root: Path, spec: str) -> str | None:
    completed = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "--verify", "--quiet", spec],
        capture_output=True,
        text=True,
        check=False,
    )
    return completed.stdout.strip() if completed.returncode == 0 else None


def p3_c3(root: Path = ROOT, tag: str = PRODUCT_TAG) -> Verdict:
    """P3 by A28: the product tag resolves; the checkout's `src/` tree and `pyproject.toml` blob
    equal the tag's, committed and in the working tree; the served digest is the registered one
    (35 tools). Each failure leaves P3 not established."""
    product = _tree(root, f"{tag}^{{commit}}")
    problems: list[str] = []
    if product is None:
        problems.append(f"the tag {tag} does not resolve")
    else:
        for path in ("src", "pyproject.toml"):
            here, there = _tree(root, f"HEAD:{path}"), _tree(root, f"{tag}:{path}")
            if here is None or here != there:
                problems.append(f"{path}: HEAD {here} is not the tag's {there}")
        changed = subprocess.run(
            ["git", "-C", str(root), "diff", "--quiet", "HEAD", "--", "src", "pyproject.toml"],
            check=False,
        )
        if changed.returncode != 0:
            problems.append("src/ or pyproject.toml differs from HEAD in the working tree")
    try:
        harness.check_served_surface(C3)
        digest_ok = True
    except harness.HarnessError as refusal:
        digest_ok = False
        problems.append(str(refusal))
    return _verdict(
        not problems, tag=tag, product_commit=product, digest_ok=digest_ok, problems=problems
    )


def _attested(path: Path, attestation: str) -> list[int]:
    lines = path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
    return [k + 1 for k, line in enumerate(lines) if line.startswith(attestation)]


def p4_c3() -> Verdict:
    """P4: each work order's commit (`V17C3-WO<n>`) is on `main`, and the decisions file records
    the review and the merge's CI (`P4_ATTESTATION_C3`), which no tree state shows."""
    merged: dict[str, bool] = {}
    for number in range(1, 6):
        found = _git("log", "main", "--grep", f"^V17C3-WO{number}", "-n", "1", "--format=%H")
        merged[f"WO-{number}"] = found.returncode == 0 and bool(found.stdout.strip())
    lines = _attested(DECISIONS_C3, P4_ATTESTATION_C3)
    return _verdict(all(merged.values()) and bool(lines), on_main=merged, attestation_lines=lines)


def p6_c3(work: Path | None = None) -> Verdict:
    """P6: G16-h on the 0.6 surface (A20), as under `v17-c2`."""
    return p6(work)


def _c3_record(stem: str, version: str) -> tuple[Path, list[str], dict[str, Any] | None]:
    """The canary record `<stem>@<version>`: its directory, what is wrong with it as a record
    (absent, not committed, a dirty tree, an infrastructure failure, a binary that reported
    another version, CAN-c1's transcript not committed) and its `run.json`."""
    directory = harness.RUNS_ROOT / harness.CANARY_CAMPAIGN / harness.canary_record(stem, version)
    run_file = directory / scorer.RUN_FILE
    if not run_file.is_file():
        return directory, ["absent"], None
    document = json.loads(run_file.read_text(encoding="utf-8"))
    printed = str(document.get("claude_code_version", "")).split()[:1]
    problems = [
        problem
        for problem, bad in (
            ("not committed", not committed(run_file)),
            ("dirty tree", document.get("git", {}).get("dirty") is not False),
            ("infrastructure failure", document.get("infrastructure_failure") is not None),
            (f"client version {printed} is not {version}", printed != [version]),
        )
        if bad
    ]
    if stem == C3_CANARY_RECORDS[0]:
        transcript = directory / scorer.TRANSCRIPT_FILE
        if not transcript.is_file() or not committed(transcript):
            problems.append("transcript not committed")
    return directory, problems, document


def _fallback_problems(client: harness.ClientRecord) -> list[str]:
    """§6 under the fallback rule: the named record exists on the pinned version and failed as
    the fallback needs: CAN-c1 by (a) or (d) and none of (b), (c), (e) (which stop the
    campaign), or CAN-ii-e or its control not passed."""
    stem = str(client.failing_canary).split("@", 1)[0]
    directory, problems, document = _c3_record(stem, harness.registered_version(C3))
    if document is None:
        return problems
    if stem == C3_CANARY_RECORDS[0]:
        failed = set(c3_checks.can_c1_verdict(directory)["failed"])
        if not failed & FALLBACK_CONDITIONS or failed & STOP_CONDITIONS:
            problems.append(
                f"CAN-c1 failed {sorted(failed)}: the fallback needs (a) or (d) and none of "
                "(b), (c), (e)"
            )
    elif document.get("passed") is not False:
        problems.append("did not fail")
    return problems


def p7_c3(client: harness.ClientRecord | None = None) -> Verdict:
    """P7: CAN-c1 (re-judged by `c3_checks.can_c1_verdict`, which includes CAN-model), CAN-ii-e and
    its control passed, recorded and committed under `<stem>@<version>` for the version `client`
    names (default: the pinned one), each record's binary reporting that version. Under the
    fallback rule, the failing record `client` names exists on the pinned version and failed as
    §6 says (`_fallback_problems`)."""
    client = client or harness.ClientRecord(harness.registered_version(C3))
    try:
        client.check(C3)
        client_problems: list[str] = []
    except harness.HarnessError as refusal:
        client_problems = [str(refusal)]
    records: dict[str, Any] = {}
    for stem in C3_CANARY_RECORDS:
        directory, problems, document = _c3_record(stem, client.version)
        if document is not None and stem == C3_CANARY_RECORDS[0]:
            verdict = c3_checks.can_c1_verdict(directory)
            if not verdict["passed"]:
                problems.append(f"CAN-c1 {verdict['failed']}: {verdict['consequence']}")
        elif document is not None:
            if document.get("passed") is not True:
                problems.append("not passed")
            if document.get("session_checks") != []:
                problems.append("session checks")
        records[harness.canary_record(stem, client.version)] = problems or "ok"
    fallback: Any = None
    if client.rule == "fallback" and not client_problems:
        fallback = {str(client.failing_canary): _fallback_problems(client) or "ok"}
    return _verdict(
        not client_problems
        and all(value == "ok" for value in records.values())
        and (fallback is None or all(value == "ok" for value in fallback.values())),
        claude_code_version=client.version,
        rule=client.rule,
        client=client_problems,
        canaries=records,
        failing_canary=fallback,
    )


def p8_c3() -> Verdict:
    """P8: a clean committed tree on a detached checkout, and no `runs/v17-c3/` yet."""
    status = _git("status", "--porcelain")
    clean = status.returncode == 0 and not status.stdout.strip()
    detached = _git("symbolic-ref", "--quiet", "HEAD").returncode != 0
    exists = (harness.RUNS_ROOT / C3).exists()
    return _verdict(
        clean and detached and not exists,
        tree_clean=clean,
        detached=detached,
        campaign_dir_exists=exists,
        head=_git("rev-parse", "HEAD").stdout.strip(),
    )


def p9_c3(work: Path | None = None) -> Verdict:
    """P9: T01 to T10's fixture digests equal `v17-c2`'s (A12), measured by seeding them here."""
    with tempfile.TemporaryDirectory(dir=work) as scratch:
        table = fixture_digests.measure(Path(scratch))
    differing = sorted(task for task, row in table.items() if row["equal"] is False)
    compared = sorted(task for task, row in table.items() if row["equal"] is not None)
    return _verdict(
        len(compared) == 10 and not differing, compared=len(compared), differing=differing
    )


def p10_c3() -> Verdict:
    """P10: the harness's refusals (A21) hold here: the two controls refuse and leave no run
    directory (`tests/test_t07_v17_c3_harness.py`)."""
    return _pytest_verdict(
        "tests/test_t07_v17_c3_harness.py",
        "a21",
        ("test_a21_run_refuses", "test_a21_canary_refuses", "test_a21_the_campaign_refuses"),
    )


# =============================================================================================
# The whole preflight
# =============================================================================================

CHECKS: Final[Mapping[str, Callable[[], Verdict]]] = {
    "P1": p1,
    "P2": p2,
    "P3": p3,
    "P4": p4,
    "P5": p5,
    "P6": p6,
    "P7": p7,
    "P8": p8,
}
C3_CHECKS: Final[Mapping[str, Callable[..., Verdict]]] = {
    "P1": p1_c3,
    "P2": p2_c3,
    "P3": p3_c3,
    "P4": p4_c3,
    "P5": functools.partial(p5, campaign=C3),
    "P6": p6_c3,
    "P7": p7_c3,
    "P8": p8_c3,
    "P9": p9_c3,
    "P10": p10_c3,
}


def run_all(
    checks: Mapping[str, Callable[..., Verdict]] | None = None,
    campaign: str = C2,
    client: harness.ClientRecord | None = None,
) -> dict[str, Verdict]:
    """Every precondition (`campaign`'s checks by default), each to its verdict; a check that
    raises is not met. Under `v17-c3`, P7 judges the client version `client` names (the one
    `campaign.json` records)."""
    chosen: Mapping[str, Callable[..., Verdict]] = (
        checks if checks is not None else (C3_CHECKS if campaign == C3 else CHECKS)
    )
    if campaign == C3 and client is not None and "P7" in chosen:
        chosen = {**chosen, "P7": functools.partial(chosen["P7"], client)}
    report: dict[str, Verdict] = {}
    for key, check in chosen.items():
        try:
            report[key] = check()
        except Exception as error:
            report[key] = _verdict(False, error=f"{type(error).__name__}: {str(error)[:300]}")
    return report


def exit_code(report: Mapping[str, Verdict]) -> int:
    """The `preflight` command's exit status: 0 only when every precondition holds."""
    return 0 if all(item["passed"] for item in report.values()) else 1


def require(
    checks: Mapping[str, Callable[..., Verdict]] | None = None,
    campaign: str = C2,
    client: harness.ClientRecord | None = None,
) -> None:
    """A campaign starts only when all of its preconditions hold (R6.7 (8): P1–P8 for `v17-c2`;
    P1–P10 for `v17-c3`, P7 on `client`'s version); otherwise `PreflightError`."""
    report = run_all(checks, campaign, client)
    failing = sorted(key for key, verdict in report.items() if not verdict["passed"])
    count = 10 if campaign == C3 else 8
    if failing or sorted(report, key=lambda key: int(key[1:])) != [
        f"P{k}" for k in range(1, count + 1)
    ]:
        raise PreflightError(f"{campaign} does not start: {failing} not met")
