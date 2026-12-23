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

**E-F5-2** (F5-W3): the same corpus and comparison with the generalised controller forced on
every two-candidate point (`_forced`, a test-only seam): its restart selection
(`phase.contract.select_restart` on the count lattice) is the one taken, and every opening is
taken again from the provider's flash and compared. The points where T05b's opening is not the
flash's (ADR 0064 Risk 1) are registered in `benchmarks/f5/e-f5-2-differing.json`, each a strict
xfail.

**The refusal.** A v2-compiled run whose policy names any other value is refused
`construct_unavailable(phase_contract:<value>, F5)` (`contract_dispatch.v2_compiled_refusal`).
"""

from __future__ import annotations

import contextlib
import dataclasses
import json
import sys
import tempfile
from collections.abc import Callable, Iterator, Mapping
from collections.abc import Set as AbstractSet
from pathlib import Path
from typing import Any, Final, Literal, get_args

import numpy as np
import numpy.typing as npt
import pytest

from openflowsheet.material.phase_id import PhaseId, PhaseSet, phase_set
from openflowsheet.messages.catalogue import CATALOGUE
from openflowsheet.numerics.solve_record import AttemptSignature, PhaseContract, SolvePolicy
from openflowsheet.orchestrator.budget import BudgetedProvider, PropertyMeter
from openflowsheet.orchestrator.contract_dispatch import (
    CONTRACT_V3,
    T05B_RULES,
    t05b_rules,
    v2_compiled_refusal,
)
from openflowsheet.orchestrator.phase_contract import CONTRACT_V2, WallObserver, format_signature
from openflowsheet.phase.contract import PHASE_SET, ZERO_FLOW_FORM, Signature, Slot, select_restart
from openflowsheet.registry.tokens import Coded
from openflowsheet.run.manifest import policy_sha256
from openflowsheet.thermo.cache import ExactPropertyCache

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


# -- E-F5-2: the generalised controller forced on the v1 path ------------------------------------

#: The legacy regimes as phase sets of the provider's two candidates (ADR 0062 D6), the
#: count-lattice values the generalised controller compares (`phase/contract.py` `_step`).
#: `ZERO_FLOW` (T05b spec §7.1, a dormant feed) is the empty set a dormant point opens with
#: (`material/model.py` `MaterialModel.open`, DECISION F6-W4b3a-2).
_VAPOR, _LIQUID = PhaseId("VAPOR", None, 1), PhaseId("LIQUID", None, 1)
LEGACY_SETS: Final[Mapping[str, PhaseSet]] = {
    "LIQUID": (_LIQUID,),
    "VAPOR": (_VAPOR,),
    "TWO_PHASE": phase_set((_VAPOR, _LIQUID)),
    "ZERO_FLOW": (),
}
#: ADR 0064 Risk 1: the points where the forced controller's decision is not T05b's.
DIFFERING: Final[dict[str, Any]] = json.loads(
    (ROOT / "benchmarks" / "f5" / "e-f5-2-differing.json").read_text(encoding="utf-8")
)
#: The seam's two mutations (`test_the_forced_path_bites`): restart selection without the
#: lattice (always the largest-α candidate), and every `TWO_PHASE` opening read as `LIQUID`.
Mutation = Literal["first_candidate", "liquid_opening"]


def v3_signature(signature: AttemptSignature, items: AbstractSet[str]) -> Signature:
    """A v1-path signature as the generalised controller's: each unit a `phase_set` slot over the
    two candidates, each dormancy-form item a `zero_flow_form` slot (`present` while its form
    runs, T05b spec §7.8 (i)). A regime outside `LEGACY_SETS` is not a two-candidate point and
    raises `KeyError`."""
    units = tuple(
        Slot(PHASE_SET, unit, LEGACY_SETS[regime])
        for unit, regime in signature
        if unit not in items
    )
    held = {unit for unit, _ in signature if unit in items}
    forms = tuple(
        Slot(ZERO_FLOW_FORM, item, "present" if item in held else "absent")
        for item in sorted(items)
    )
    return units + forms


@dataclasses.dataclass
class _Ledger:
    """What the forced controller decided in the current case: its openings and restart
    selections, and each decision that is not T05b's (case, attempt, event, both values)."""

    case: str = ""
    attempt: int = 0
    selections: int = 0
    openings: int = 0
    points: set[tuple[str, str]] = dataclasses.field(default_factory=set)
    previous: dict[str, str] = dataclasses.field(default_factory=dict)
    differing: list[dict[str, Any]] = dataclasses.field(default_factory=list)

    def differ(self, event: str, point: str, t05b: Any, forced: Any) -> None:
        self.differing.append(
            {
                "case": self.case,
                "point": point,
                "attempt": self.attempt,
                "event": event,
                "t05b": t05b,
                "forced": forced if forced is None or isinstance(forced, str) else repr(forced),
            }
        )

    def opened(
        self,
        attempt: int,
        signature: AttemptSignature,
        forced_of: Callable[[str], Any],
        mutation: Mutation | None,
    ) -> None:
        """Attempt `attempt` opened with `signature`: each two-candidate point it opens (every one
        at attempt 0, at a restart those whose value changed, ADR 0064 D4) is opened again by
        `forced_of`, the provider's flash, and compared."""
        self.attempt = attempt
        regimes = dict(signature)
        previous, self.previous = (
            ({} if attempt == 0 else self.previous),
            regimes,
        )
        for unit, t05b in regimes.items():
            self.points.add((self.case, unit))
            if previous.get(unit) == t05b:
                continue
            forced = forced_of(unit)
            if mutation == "liquid_opening" and forced == "TWO_PHASE":
                forced = "LIQUID"
            self.openings += 1
            if forced != t05b:
                self.differ("attempt_opened", unit, t05b, forced)


@contextlib.contextmanager
def _forced(
    monkeypatch: pytest.MonkeyPatch, ledger: _Ledger, mutation: Mutation | None = None
) -> Iterator[None]:
    """The test seam (ADR 0064 E-F5-2): the v1 path with the generalised controller's decisions
    at every two-candidate point.

    - *Restart selection* (T03 §4.5, the one T05b decision that reads its lattice,
      `phase_contract.WallObserver.choose`): `phase.contract.select_restart` over `v3_signature`s,
      as `phase/contract.py` `_Wall.choose` runs it; its candidate is the one taken.
    - *Openings* (ADR 0064 D3, D4, Q5.R5): each two-candidate point an attempt opens (every one
      at attempt 0, at a restart those whose value changed) is opened again from the provider's
      flash at the opening state, by the bare provider (no meter, budget or cache of the run is
      touched); a dormant feed opens with the empty set and no flash. Region path: a TP-type
      split by `region_screen._tp_flash_regime` at its `(n, T, P)` (with the legacy PR dew band,
      the admissibility decision D3 keeps); a PH-type split by the PH closure over the provider's
      TP flashes (`region_phase._ph_closure`, DECISION F5-W3-2), the TP flash where it gives none.
      Tear path: the traversal's `U-FLASH`, a `TPFlash` of the provider
      (`models/syn001/flowsheet.py` `flash`), as the core evaluated it at the opening state. A
      forced opening that is not T05b's is recorded in `ledger`; the attempt runs T05b's
      (DECISION F5-W3-3).

    The cores, the screen and the closure are T05b's: at two-candidate points the generalised
    controller keeps the legacy admissibility decision (D3). Cycling compares signatures by
    equality, which `v3_signature` preserves (it is injective). No production code changes.
    """
    from openflowsheet.numerics.anderson import solve_recycle  # noqa: PLC0415
    from openflowsheet.numerics.newton import solve_newton  # noqa: PLC0415
    from openflowsheet.orchestrator import attempts  # noqa: PLC0415
    from openflowsheet.orchestrator import region as region_module  # noqa: PLC0415
    from openflowsheet.orchestrator.region_phase import _dormant_feed, _ph_closure  # noqa: PLC0415
    from openflowsheet.orchestrator.region_screen import _tp_flash_regime  # noqa: PLC0415

    t05b_choose = WallObserver.choose
    region_open = region_module._RegionSolve._open

    def choose(self: WallObserver, frozen: AttemptSignature, *, items: AbstractSet[str]) -> Any:
        ledger.selections += 1
        signatures = {c.signature: v3_signature(c.signature, items) for c in self.candidates}
        chosen = select_restart(self.candidates, v3_signature(frozen, items), signatures)
        if mutation == "first_candidate" and self.candidates:
            chosen = self.candidates[0]
        t05b = t05b_choose(self, frozen, items=items)
        if chosen is not t05b:
            ledger.differ(
                "restart_selection",
                format_signature(frozen),
                None if t05b is None else format_signature(t05b.signature),
                None if chosen is None else format_signature(chosen.signature),
            )
        return chosen

    def opened(self: Any, attempt_index: int, layout: Any) -> Any:
        # The provider itself, under the run's meter, budget and exact cache: the seam's flash
        # must leave the run's call counts, cache entries and counters as they were.
        provider = self.provider
        while isinstance(provider, ExactPropertyCache | PropertyMeter | BudgetedProvider):
            provider = provider._provider
        context = region_module._new_context(self.identity)
        splits = {split.unit: split for split in self.active_splits}

        def forced_of(unit: str) -> Any:
            split, state = splits[unit], self.current
            if _dormant_feed(split, state):
                return "ZERO_FLOW"
            if unit in self.ph_units:
                # DECISION F5-W3-2: a PH-type point opens by the service's PH solve over the
                # provider's TP flashes (T05b spec §6.2's closure), the TP flash at its own `T`
                # only when that gives no answer, as `_contract_kernel` falls back.
                answer = _ph_closure(provider, context, split, state, self.temperatures.get(unit))
                if answer is not None:
                    return answer.regime
            return _tp_flash_regime(provider, context, split, state)

        units = [(unit, regime) for unit, regime in layout.opening if unit in splits]
        ledger.opened(attempt_index, tuple(units), forced_of, mutation)
        return region_open(self, attempt_index, layout)

    def tear_core(core: Callable[..., Any]) -> Callable[..., Any]:
        """The tear core with its residual's signatures recorded: the opening's is the traversal's
        `U-FLASH` at the opening state, evaluated by the core itself (a second traversal would
        move the run's caches and warm starts)."""

        def run(problem: Any, x: Any, *arguments: Any, **keywords: Any) -> Any:
            seen: dict[bytes, AttemptSignature | None] = {}

            def residual(t: npt.NDArray[np.float64]) -> Any:
                evaluation = problem.residual(t)
                seen.setdefault(np.asarray(t, dtype=np.float64).tobytes(), evaluation.signature)
                return evaluation

            result = core(
                dataclasses.replace(problem, residual=residual), x, *arguments, **keywords
            )
            forced = dict(seen.get(np.asarray(x, dtype=np.float64).tobytes()) or ())
            ledger.opened(keywords["attempt"], keywords["signature"], forced.get, mutation)
            return result

        return run

    with monkeypatch.context() as patch:
        patch.setattr(WallObserver, "choose", choose)
        patch.setattr(region_module._RegionSolve, "_open", opened)
        # `attempts` imports the two cores by name; these are the same objects.
        patch.setattr(attempts, "solve_newton", tear_core(solve_newton))
        patch.setattr(attempts, "solve_recycle", tear_core(solve_recycle))
        yield


def _forced_differences(
    monkeypatch: pytest.MonkeyPatch,
    case: tuple[str, str],
    directory: Path,
    ledger: _Ledger,
    mutation: Mutation | None = None,
) -> list[str]:
    """One corpus case solved as F0 solves it and again under v3 with the generalised controller
    forced: E-F5-1's comparison of the two bundles. The forced decisions not T05b's are in
    `ledger.differing`."""
    run_set, name = case
    ledger.case, ledger.attempt = f"{run_set}/{name}", 0
    gate.solve(run_set, name, directory / "base")
    with _under(monkeypatch, CONTRACT_V3) as taken, _forced(monkeypatch, ledger, mutation):
        gate.solve(run_set, name, directory / "forced")
    assert len(taken) == 1, (case, len(taken))
    base, forced = _bundle(directory / "base"), _bundle(directory / "forced")
    found = _differences(base, forced, taken[0])
    if not found and not _structural_restored(directory / "base", directory / "forced"):
        found = [f"{MANIFEST}:/structural_sha256 moves beyond policy_sha256"]
    return found


def test_e_f5_2_the_corpus_decides_identically_with_the_generalised_controller_forced(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """ADR 0064 E-F5-2 over E-F5-1's corpus (`_forced`). Identical means E-F5-1's bundle
    comparison (attempt and event sequences, signatures, state hashes, every float by its bits;
    only the policy differs) and every forced opening and restart selection T05b's. The points
    where they are not (Risk 1) are exactly `DIFFERING`'s; each is an xfail below."""
    cases = gate.run_corpus()
    ledger = _Ledger()
    failures: list[str] = []
    with gate.pinned_threads(), tempfile.TemporaryDirectory() as scratch:
        for index, case in enumerate(cases):
            found = _forced_differences(monkeypatch, case, Path(scratch) / f"{index:03d}", ledger)
            if found:
                failures.append(f"{case[0]}/{case[1]}: first difference {found[0]} ({len(found)})")
    differing = {(d["case"], d["point"]) for d in ledger.differing}
    print(
        f"E-F5-2: {len(cases)} cases, {len(ledger.points)} two-candidate points in "
        f"{len({c for c, _ in ledger.points})} cases; {ledger.openings} openings and "
        f"{ledger.selections} restart selections by the generalised controller; bundles differ "
        f"in {len(failures)} cases; {len(ledger.points - differing)} points identical, "
        f"{len(differing)} differ"
    )
    assert failures == []
    assert ledger.differing == DIFFERING["points"]
    assert len(cases) == 61, len(cases)
    assert (len(ledger.points), ledger.openings, ledger.selections) == (82, 112, 8)


@pytest.mark.parametrize(
    "point",
    [
        pytest.param(
            point,
            id=f"{point['case']}:{point['point']}",
            marks=pytest.mark.xfail(
                strict=True, raises=AssertionError, reason=DIFFERING["finding"]
            ),
        )
        for point in DIFFERING["points"]
    ],
)
def test_e_f5_2_at_a_point_where_t05b_s_opening_is_not_the_flash_s(
    monkeypatch: pytest.MonkeyPatch, point: dict[str, Any]
) -> None:
    """Risk 1 (ADR 0064): the recorded points, each a strict xfail of E-F5-2's clause."""
    ledger = _Ledger()
    run_set, _, name = point["case"].partition("/")
    with gate.pinned_threads(), tempfile.TemporaryDirectory() as scratch:
        assert _forced_differences(monkeypatch, (run_set, name), Path(scratch), ledger) == []
    at_point = [d for d in ledger.differing if d["point"] == point["point"]]
    if at_point != [point]:
        pytest.fail(f"the point no longer differs as recorded: {at_point}")
    assert at_point == []


@pytest.mark.parametrize(
    ("case", "mutation"),
    [
        (("g8", "SYN-001-A02-355-liquid-guess"), "first_candidate"),
        (("g8", "SYN-001-A02-355-liquid-guess"), "liquid_opening"),
        (("k05", "SYN-001-nominal"), "liquid_opening"),
    ],
)
def test_the_forced_path_bites(
    monkeypatch: pytest.MonkeyPatch, case: tuple[str, str], mutation: Mutation
) -> None:
    """E-F5-2's comparison fails when the forced controller takes another restart candidate (the
    bundle moves) or opens a point otherwise (the ledger records it)."""
    ledger = _Ledger()
    with gate.pinned_threads(), tempfile.TemporaryDirectory() as scratch:
        found = _forced_differences(monkeypatch, case, Path(scratch), ledger, mutation)
    found += [
        f"{d['event']}:{d['point']}: T05b {d['t05b']}, forced {d['forced']}"
        for d in ledger.differing
    ]
    print(f"{case[0]}/{case[1]} {mutation}: {len(found)} differences, first {found[:1]}")
    assert found
