"""T05b W5, B06: the phase-contract literal widens to two values (spec §6.6; ADR 0012 D4 (d), C1).

The frozen-schema change Frank approved on 2026-09-25 (`docs/T05_DECISIONS.md`):
`solve-policy.phase_contract` from `const "T03-phase-contract-v1"` to `enum` of it and
`"T05b-phase-contract-v2"`; `SolvePolicy.phase_contract` a two-value `Literal`, default v1.
B06: the schema accepts the two and refuses T03 A01's list (`T02-interim`,
`T03-phase-contract-v2`) and absence; `_policy()` defaults to v1; every committed policy
fixture and every registered policy in the code is v1; the round-trip fixtures regenerate
identically (R-015) — the policy fixtures byte for byte here, the rest by
`test_k03_schemas.py` and `test_t04_schemas.py`, whose generators run unchanged.

v2's rules are W6's (§6.2–§6.5) and W7's (§7); the T05b cases run them under the policy
`T05b-v2` (`t05b_support.POLICY_V2`, spec §6.6), a registered construction of v2 outside this
file — in `openflowsheet.orchestrator.policies.T05B_V2` since T07 W3a moved it into `src` (W0
flag E6; ADR 0076 I-3 moved the module). The other is S01's registered `s01-default-v1` (S01
spec §4, §7; R-505), in `openflowsheet.models.syn001.cascade_solve.S01_DEFAULT_V1` (S01 WO-5; a
design-lane question in `docs/S01_DECISIONS.md`).
"""

from __future__ import annotations

import ast
import importlib
import re
import sys
import typing
from pathlib import Path

import pytest
from conftest import load_json
from f0_support import (
    N_ARCHIVED_OUTPUTS,
    N_V17_ARCHIVED_RECORDS,
    is_archived_output,
    is_v17_archived_record,
)
from test_k03_schemas import FIXTURE_DIR, errors_for

from openflowsheet.numerics.solve_record import PhaseContract, SolvePolicy

REPO_ROOT = Path(__file__).resolve().parents[1]
V1, V2 = "T03-phase-contract-v1", "T05b-phase-contract-v2"
POLICY_FIXTURES = sorted((FIXTURE_DIR / "solve_policy" / "valid").glob("*.json"))


def _policy(**overrides: object) -> SolvePolicy:
    """A policy with every field at its default but the three a policy must name."""
    return SolvePolicy(policy_id="T05b-B06", residual_tolerances={}, scales={}, **overrides)  # type: ignore[arg-type]


def test_b06_the_type_has_exactly_its_literals_and_defaults_to_v1() -> None:
    # ADR 0064 D3 (F5-S2a) appends the third value, `F5-phase-contract-v3`; the default stays v1.
    assert typing.get_args(PhaseContract) == (V1, V2, "F5-phase-contract-v3")
    assert _policy().phase_contract == V1
    assert _policy().as_document()["phase_contract"] == V1


@pytest.mark.parametrize("value", [V1, V2])
def test_b06_the_schema_accepts_both_literals(value: str) -> None:
    document = _policy(phase_contract=value).as_document()  # type: ignore[arg-type]
    assert document["phase_contract"] == value
    assert errors_for("solve_policy", document) == []


@pytest.mark.parametrize("value", ["T03-phase-contract-v2", "T02-interim", "", None, 1])
def test_b06_the_schema_refuses_every_other_value(value: object) -> None:
    document = {**_policy().as_document(), "phase_contract": value}
    assert errors_for("solve_policy", document) != [], value


def test_b06_the_schema_refuses_a_policy_without_the_literal() -> None:
    document = _policy().as_document()
    del document["phase_contract"]
    assert errors_for("solve_policy", document) != []


def test_b06_every_committed_policy_fixture_is_v1() -> None:
    assert [path.name for path in POLICY_FIXTURES] == ["syn001_k03.json", "t04_ptc.json"]
    for path in POLICY_FIXTURES:
        assert load_json(path)["phase_contract"] == V1, path.name


def test_b06_the_policy_fixtures_regenerate_byte_for_byte() -> None:
    """R-015: the committed generators' policies, serialized as they write them, are the files."""
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    import k03_schema_fixtures as k03
    import t04_schema_fixtures as t04

    from openflowsheet.numerics.solve_record import GlobalizationPolicy, RecyclePolicy

    ptc = t04.policy(
        "ptc",
        recycle=RecyclePolicy(method="eo"),
        globalization=GlobalizationPolicy(eo_core="ptc", eo_recovery="none"),
    )
    for name, policy, serialize in (
        ("syn001_k03.json", k03.POLICY, k03.serialize),
        ("t04_ptc.json", ptc, t04.serialize),
    ):
        path = FIXTURE_DIR / "solve_policy" / "valid" / name
        assert serialize(policy.as_document()) == path.read_text(encoding="utf-8"), name


def _sources() -> list[Path]:
    roots = ("src", "scripts", "benchmarks", "tests")
    return sorted(path for root in roots for path in (REPO_ROOT / root).rglob("*.py"))


#: Spec §6.6: the T05b cases' policy `T05b-v2` is constructed in exactly one place — the
#: application's policy registry since T07 W3a (design note §12.2, W0 flag E6).
T05B_V2_SOURCE = REPO_ROOT / "src" / "openflowsheet" / "orchestrator" / "policies.py"
#: S01 spec §4 item 4 and §7 item 6 (register R-505): S01's cascade solves under its own
#: registered policy `s01-default-v1` — the registered EO default with phase contract v2 and
#: `eo_core = "newton_refined"` — constructed once, as `cascade_solve.S01_DEFAULT_V1`. A second
#: named exemption (S01 WO-5, `docs/S01_DECISIONS.md`); every other file stays held to v1.
S01_V2_SOURCE = REPO_ROOT / "src" / "openflowsheet" / "models" / "syn001" / "cascade_solve.py"
#: LINE07 slice SL-18a (F6 decisions S18a-5, S18a-7): the v2-compiled route's registered policy
#: `F6-compiled-v1`, a root under ADR 0064 D3's contract `F5-phase-contract-v3`; moved out of
#: `application/v2_compiled_run.py` by SL-18d (F8 decision SL18d-1).
F6_V2_SOURCE = REPO_ROOT / "src" / "openflowsheet" / "orchestrator" / "compiled_policy.py"
#: The registered constructions of a non-default contract outside this file: (source, module,
#: policy name, policy id, contract). Equal to the table in spec §6.6 as amended (D1, R-560); a
#: new root takes a row in both. Each row pins its own contract (S18a-7).
V2_SOURCES = (
    (T05B_V2_SOURCE, "t05b_support", "POLICY_V2", "T05b-v2", V2),
    (
        S01_V2_SOURCE,
        "openflowsheet.models.syn001.cascade_solve",
        "S01_DEFAULT_V1",
        "s01-default-v1",
        V2,
    ),
    (
        F6_V2_SOURCE,
        "openflowsheet.orchestrator.compiled_policy",
        "F6_COMPILED_V1",
        "F6-compiled-v1",
        "F5-phase-contract-v3",
    ),
)


#: ADR 0064 D3 (F5-S2a, E-F5-1; `docs/F5_DECISIONS.md` S2a-5, F5 slice review Ruling 1, F-1):
#: F5's tests that construct a policy with a `phase_contract` and register none, exempt by path
#: with their keywords counted, (path, keywords, reason).
F5_EXEMPT_TESTS = (
    (
        REPO_ROOT / "tests" / "f5" / "test_dispatch.py",
        3,
        "rewrites each F0 corpus run's registered policy to `F5-phase-contract-v3` for one run "
        "(`_under`) and constructs one policy per contract to show the v2-compiled refusal",
    ),
    (
        REPO_ROOT / "tests" / "f5" / "test_contract_v2.py",
        2,
        "the toy's unregistered v3 policy `F5-S2b-toy`, and one v2 policy to show the v3 solve "
        "refuses it",
    ),
    (
        REPO_ROOT / "tests" / "f6" / "test_std_turbine.py",
        1,
        "F6-S2 (SL-15): FB-04's unregistered v3 test policy `F6-S2-fb04`, solved through "
        "`phase/contract.py` before the run route exists (`docs/F6_DECISIONS.md` S2-6)",
    ),
    (
        REPO_ROOT / "tests" / "f5" / "test_fluid_roots.py",
        1,
        "F5-W2a4 (Q5.A10 (a)): the unregistered v3 policy `F5-W2a4-roots` of the roots probes, "
        "solved through `phase/contract.py`",
    ),
    (
        REPO_ROOT / "tests" / "f6" / "probe_routing.py",
        1,
        "F6-W4b2: the routed-drum probes' unregistered v3 policy `F6-W4b2-routing`, solved "
        "through `phase/contract.py`",
    ),
    (
        REPO_ROOT / "tests" / "f7" / "test_contract_opening.py",
        1,
        "F7-WO4: the held vessel's unregistered v3 policy `F7-WO4`, solved through "
        "`phase/contract.py` at a prescribed opening",
    ),
    (
        REPO_ROOT / "tests" / "tx" / "test_held_screen.py",
        1,
        "TX-WO10: the screen of a held solve, asked of a stand-in kernel under the unregistered v3 "
        "policy `TX-WO10`, solved through `phase/contract.py`",
    ),
)


T05B_SPEC = REPO_ROOT / "docs" / "derivations" / "T05b-limitations-spec.md"
_REGISTER_OPEN, _REGISTER_CLOSE = "<!-- B06-V2-REGISTER -->", "<!-- /B06-V2-REGISTER -->"


def _spec_v2_register(text: str) -> set[tuple[str, str]]:
    """The (policy id, source) pairs of spec §6.6's v2-root table: between the two register
    markers, every row whose first cell is back-ticked, its first two back-ticked cells."""
    body = text.split(_REGISTER_OPEN, 1)[1].split(_REGISTER_CLOSE, 1)[0]
    pairs: set[tuple[str, str]] = set()
    for line in body.splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if not cells or not (cells[0].startswith("`") and cells[0].endswith("`")):
            continue
        ticked = re.findall(r"`([^`]+)`", line)
        pairs.add((ticked[0], ticked[1]))
    return pairs


def test_b06_the_v2_register_is_the_specs() -> None:
    """Spec §6.6 as amended (D1, R-560) registers the v2 roots in a table; `V2_SOURCES` is that
    table, as (policy id, repository-relative source) pairs, equal as sets. Negative control: the
    same parse of the text with the `s01-default-v1` row removed is a different set."""
    text = T05B_SPEC.read_text(encoding="utf-8")
    code = {(i, source.relative_to(REPO_ROOT).as_posix()) for source, _, _, i, _ in V2_SOURCES}
    assert _spec_v2_register(text) == code
    lines = text.splitlines(keepends=True)
    kept = [line for line in lines if not line.startswith("| `s01-default-v1` |")]
    assert len(kept) == len(lines) - 1
    without = _spec_v2_register("".join(kept))
    assert without != code
    assert without == {pair for pair in code if pair[0] != "s01-default-v1"}


def test_b06_no_registered_policy_names_v2() -> None:
    """No code constructs or replaces a policy with a `phase_contract` other than the default,
    and no committed document outside this package's evidence spells v2: every registered
    policy — SYN-001's, T02–T04's fixtures and tests, T05's `T05-W13` — stays v1, except the
    v2 roots of spec §6.6 as amended (D1, R-560; `test_b06_the_v2_register_is_the_specs`).
    Four exemptions: this file, which constructs v2 to show the schema accepts it; F5's tests in
    `F5_EXEMPT_TESTS`, which register none, each with its keyword count pinned; the T05b
    cases' own policy `T05b-v2` (`t05b_support.POLICY_V2`), constructed once in
    `T05B_V2_SOURCE`; and S01's registered policy `s01-default-v1` (S01 spec §4, §7; R-505),
    constructed once in `S01_V2_SOURCE`; and the v2-compiled route's `F6-compiled-v1` (SL-18a),
    constructed once in `F6_V2_SOURCE` under contract v3. Each exempt source constructs exactly
    one policy with a `phase_contract`, and that policy has its row's contract under its
    registered id."""
    exempt = {source for source, *_ in V2_SOURCES} | {path for path, *_ in F5_EXEMPT_TESTS}
    offenders: list[str] = []
    for path in _sources():
        if path.name == Path(__file__).name or path in exempt:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.keyword) and node.arg == "phase_contract":
                offenders.append(f"{path.relative_to(REPO_ROOT)}:{node.value.lineno}")
    assert offenders == []
    for path, keywords, _ in F5_EXEMPT_TESTS:
        f5_keywords = [
            node
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
            if isinstance(node, ast.keyword) and node.arg == "phase_contract"
        ]
        assert len(f5_keywords) == keywords, path.name
    for source, module, name, policy_id, contract in V2_SOURCES:
        constructed = [
            node
            for node in ast.walk(ast.parse(source.read_text(encoding="utf-8")))
            if isinstance(node, ast.keyword) and node.arg == "phase_contract"
        ]
        assert len(constructed) == 1, source
        policy = getattr(importlib.import_module(module), name)
        assert (policy.policy_id, policy.phase_contract) == (policy_id, contract), source
    carrying = [
        path
        for root in ("tests/fixtures", "benchmarks")
        for pattern in ("*.json", "*.yaml")
        for path in (REPO_ROOT / root).rglob(pattern)
        if V2 in path.read_text(encoding="utf-8")
    ]
    # F0's registered archived outputs (R-939) and the v17 store exports of SM-R1, each by path
    # and SHA-256; nothing else is exempt.
    archived = [
        path for path in carrying if is_archived_output(path) or is_v17_archived_record(path)
    ]
    assert [path for path in carrying if path not in archived] == []
    assert sum(map(is_archived_output, carrying)) == N_ARCHIVED_OUTPUTS
    assert sum(map(is_v17_archived_record, carrying)) == N_V17_ARCHIVED_RECORDS
