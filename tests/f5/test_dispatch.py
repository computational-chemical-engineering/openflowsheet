"""E-F5-1 (ADR 0064 D3, exit tests; LINE07-slice SL-04, F5-S2a): the dispatch of
`F5-phase-contract-v3`.

**Decision equivalence on the v1 path.** The corpus is F0's run set (`scripts/corpus_identity.py`
`run_corpus`: RC step 4's K05 cases and T07 W3a's revisions, then `BASIS_CASES`), each solved
exactly as F0 solves it (`corpus_identity.solve`), once under its registered policy and once with
that policy's `phase_contract` replaced by `F5-phase-contract-v3` and nothing else. The two
bundles must agree bit for bit in every artifact (the attempt and event sequences, signatures,
state hashes, every float) except the policy itself:

- `solve-policy.json` differs in `/phase_contract` only;
- the manifest differs in `policy_sha256` (it must be the v3 policy's), the index entry of
  `solve-policy.json`, the two self-hashes over them and the timing (`started_at`,
  `elapsed_seconds`), and nothing else: with the baseline's `policy_sha256` put back, the v3
  manifest's `structural_sha256` is the baseline's.

The replacement is applied where F0's route takes its policy (`policies.resolve_policy` for a
revision, `run_session`'s policy for a K05 case, which runs the tear path), so both runs take the
same code path. A registered v1 policy (the K05 cases, T04-W12's `legacy_eo` revisions) is
compared to v3 too: under v3 those runs apply T05b's rules, and the claim is that they decide as
they did (F5 decisions file, DECISION S2a-2).

**The refusal.** A v2-compiled run whose policy names any other value is refused
`construct_unavailable(phase_contract:<value>, F5)` (`contract_dispatch.v2_compiled_refusal`).
"""

from __future__ import annotations

import contextlib
import dataclasses
import json
import sys
import tempfile
from collections.abc import Iterator
from pathlib import Path
from typing import Any, get_args

import pytest

from openflowsheet.messages.catalogue import CATALOGUE
from openflowsheet.numerics.solve_record import PhaseContract, SolvePolicy
from openflowsheet.orchestrator.contract_dispatch import (
    CONTRACT_V3,
    T05B_RULES,
    t05b_rules,
    v2_compiled_refusal,
)
from openflowsheet.orchestrator.phase_contract import CONTRACT_V2
from openflowsheet.registry.tokens import Coded
from openflowsheet.run.manifest import policy_sha256

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import corpus_identity as gate  # noqa: E402

#: The manifest fields that may differ: the policy's hash, the index entry of the policy artifact,
#: the two self-hashes over them, and the timing (`NON_STRUCTURAL`'s clock fields).
MANIFEST_MAY_DIFFER = frozenset(
    {
        "/policy_sha256",
        "/artifacts/solve-policy.json",
        "/structural_sha256",
        "/manifest_sha256",
        "/started_at",
        "/elapsed_seconds",
    }
)
POLICY_ARTIFACT = "artifacts/solve-policy.json"
MANIFEST = "run-manifest.json"


def _pointers(a: Any, b: Any, path: str = "") -> Iterator[str]:
    """The JSON pointers at which `a` and `b` differ; floats compare by their bits."""
    if type(a) is not type(b):
        yield path
    elif isinstance(a, dict):
        for key in sorted(set(a) | set(b)):
            if key not in a or key not in b:
                yield f"{path}/{key}"
            else:
                yield from _pointers(a[key], b[key], f"{path}/{key}")
    elif isinstance(a, list):
        if len(a) != len(b):
            yield f"{path}/<length>"
        for index, (x, y) in enumerate(zip(a, b, strict=False)):
            yield from _pointers(x, y, f"{path}/{index}")
    elif isinstance(a, float):
        if a.hex() != b.hex():
            yield path
    elif a != b:
        yield path


@contextlib.contextmanager
def _under(monkeypatch: pytest.MonkeyPatch, contract: PhaseContract) -> Iterator[list[SolvePolicy]]:
    """F0's route with every policy it takes rewritten to `contract`; yields those policies."""
    from openflowsheet.application import run_session as session_module  # noqa: PLC0415
    from openflowsheet.orchestrator import policies  # noqa: PLC0415

    resolve, run = policies.resolve_policy, session_module.run_session
    taken: list[SolvePolicy] = []

    def rewritten(policy: SolvePolicy) -> SolvePolicy:
        taken.append(dataclasses.replace(policy, phase_contract=contract))
        return taken[-1]

    def resolve_policy(*arguments: Any, **keywords: Any) -> SolvePolicy | None:
        policy = resolve(*arguments, **keywords)
        return None if policy is None else rewritten(policy)

    def run_session(flowsheet: Any, directory: Path, **keywords: Any) -> Any:
        # `run_session`'s own default, which the K05 CLI route takes (it passes no policy).
        policy = keywords.get("policy") or SolvePolicy(
            policy_id="SYN-001-K03", residual_tolerances={}, scales={}
        )
        return run(flowsheet, directory, **{**keywords, "policy": rewritten(policy)})

    with monkeypatch.context() as patch:
        patch.setattr(policies, "resolve_policy", resolve_policy)
        patch.setattr(session_module, "run_session", run_session)
        yield taken


def _bundle(directory: Path) -> dict[str, bytes]:
    return {
        path.relative_to(directory).as_posix(): path.read_bytes()
        for path in sorted(directory.rglob("*"))
        if path.is_file()
    }


def _differences(base: dict[str, bytes], v3: dict[str, bytes], v3_policy: SolvePolicy) -> list[str]:
    """Every difference between the two bundles outside the policy's own (module docstring)."""
    found = [f"{name}:<file>" for name in sorted(set(base) ^ set(v3))]
    for name in sorted(set(base) & set(v3)):
        if name == MANIFEST or base[name] == v3[name]:
            continue
        if name != POLICY_ARTIFACT:
            found.append(f"{name}:{next(_pointers(json.loads(base[name]), json.loads(v3[name])))}")
            continue
        a, b = json.loads(base[name]), json.loads(v3[name])
        if b.get("phase_contract") != CONTRACT_V3:
            found.append(f"{name}:/phase_contract is {b.get('phase_contract')!r}")
        found += [f"{name}:{p}" for p in _pointers(a, {**b, "phase_contract": a["phase_contract"]})]
    a, b = json.loads(base[MANIFEST]), json.loads(v3[MANIFEST])
    found += [f"{MANIFEST}:{p}" for p in _pointers(a, b) if p not in MANIFEST_MAY_DIFFER]
    if b["policy_sha256"] != policy_sha256(v3_policy) or a["policy_sha256"] == b["policy_sha256"]:
        found.append(f"{MANIFEST}:/policy_sha256 is not the v3 policy's")
    return found


def _structural_restored(base: Path, v3: Path) -> bool:
    """With the baseline's `policy_sha256` put back, the v3 run's structural identity is the
    baseline's: `policy_sha256` is the only structural field that moved."""
    from openflowsheet.run.bundle import read_manifest  # noqa: PLC0415

    a, _ = read_manifest(base)
    b, _ = read_manifest(v3)
    restored = dataclasses.replace(b, policy_sha256=a.policy_sha256)
    return bool(restored.structural_sha256 == a.structural_sha256)


def test_e_f5_1_the_corpus_decides_identically_under_v3(monkeypatch: pytest.MonkeyPatch) -> None:
    cases = gate.run_corpus()
    failures: list[str] = []
    events = attempts = 0
    contracts: dict[str, int] = {}
    with gate.pinned_threads(), tempfile.TemporaryDirectory() as scratch:
        for index, (run_set, name) in enumerate(cases):
            base_dir = Path(scratch) / f"{index:03d}-base"
            v3_dir = Path(scratch) / f"{index:03d}-v3"
            gate.solve(run_set, name, base_dir)
            with _under(monkeypatch, CONTRACT_V3) as taken:
                gate.solve(run_set, name, v3_dir)
            assert len(taken) == 1, (run_set, name, len(taken))
            base, v3 = _bundle(base_dir), _bundle(v3_dir)
            registered = (
                json.loads(base[POLICY_ARTIFACT])["phase_contract"]
                if (POLICY_ARTIFACT in base)
                else "T03-phase-contract-v1"
            )
            contracts[registered] = contracts.get(registered, 0) + 1
            found = _differences(base, v3, taken[0])
            if not found and not _structural_restored(base_dir, v3_dir):
                found = [f"{MANIFEST}:/structural_sha256 moves beyond policy_sha256"]
            if found:
                failures.append(f"{run_set}/{name}: first difference {found[0]} ({len(found)})")
            trail = json.loads(base["artifacts/solve-events.json"])
            events += len(trail)
            attempts += sum(1 for event in trail if event["kind"] == "attempt_opened")
    print(
        f"E-F5-1: {len(cases)} cases (registered contracts {dict(sorted(contracts.items()))}), "
        f"{events} events compared, {attempts} attempts; {len(failures)} differ"
    )
    assert failures == []
    assert len(cases) == 61, len(cases)


def test_the_value_is_the_schema_s_and_the_literal_s() -> None:
    schema = json.loads((ROOT / "schemas" / "solve-policy.schema.json").read_text("utf-8"))
    assert schema["properties"]["phase_contract"]["enum"] == list(get_args(PhaseContract))
    assert CONTRACT_V3 == "F5-phase-contract-v3" == get_args(PhaseContract)[-1]


def test_v3_applies_t05b_s_rules_on_the_v1_path_and_v1_does_not() -> None:
    assert T05B_RULES == {CONTRACT_V2, CONTRACT_V3}
    assert t05b_rules(CONTRACT_V3) and t05b_rules(CONTRACT_V2)
    assert not t05b_rules("T03-phase-contract-v1")


@pytest.mark.parametrize("contract", ["T03-phase-contract-v1", "T05b-phase-contract-v2"])
def test_a_v2_compiled_run_under_another_value_is_refused(contract: PhaseContract) -> None:
    policy = SolvePolicy(
        policy_id="p",
        residual_tolerances={},
        scales={},
        phase_contract=contract,
    )
    refusal = v2_compiled_refusal(policy)
    assert refusal == Coded(
        "construct_unavailable", {"construct": f"phase_contract:{contract}", "foundation": "F5"}
    )
    assert refusal is not None and refusal.code in CATALOGUE


def test_a_v2_compiled_run_under_v3_is_admitted() -> None:
    policy = SolvePolicy(
        policy_id="p", residual_tolerances={}, scales={}, phase_contract=CONTRACT_V3
    )
    assert v2_compiled_refusal(policy) is None
