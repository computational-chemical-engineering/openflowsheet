"""W3-WO8 (W3.1b panel §9 row 9): the phase-boundary case PB, R5.A1 to A10
(`docs/derivations/W3-row5-panel.md` §3, §6).

The case is `benchmarks/w3/panel/pb/changeset.json` (its revisions `revision.json`): per state
PB-A..PB-E one v2 revision, feed F9 -> `std.valve` V (`p_spec` the state's) -> `std.flash` D
(`pressure_drop` 0, Q = 0) -> two `std.sink`, on the five W3 records with `cubic.pr-v1` (W3-WO5's
builder, `test_w3_pr_states.revision`); for PB-B and PB-D a second change set puts §3's hint on
`s10` (W4-D1). Each is committed to an empty project and solved under `default` through the CLI's
`api` operations; the route's run is spied (returned unchanged). The class of a run is X08-WO4's
map on the carrier (`tests/f5/test_boundary_diagnostics.classify`). NC-PB (A9) is PB-E prop with
the iteration cap 1 (X08-WO4-B's double: the policy with `max_iterations_per_attempt` 1).
F3-N1 and F3-N2 (W3 rulings §24.4) each solve PB-B hint once more with the blockers of the
vanishing-slot hook's first call extended by the two absent-Cl2 amounts a factorization can
leave there.
Run with `-s` for the measured differences.
"""

from __future__ import annotations

import contextlib
import dataclasses
import io
import json
import math
import sys
import time
from collections.abc import Mapping
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Final

import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / p) for p in ("tests/w3", "tests/f5")]

from test_w3_pr_states import (  # noqa: E402
    _connection,
    _feed,
    _instance,
    _pressure,
    revision,
)

from openflowsheet.application import v2_compiled_run  # noqa: E402
from openflowsheet.application.cli import main  # noqa: E402
from openflowsheet.material import model as material_model  # noqa: E402
from openflowsheet.phase import contract  # noqa: E402
from openflowsheet.units import dimension_of  # noqa: E402

PB: Final = ROOT / "benchmarks" / "w3" / "panel" / "pb"
REF: Final[dict[str, Any]] = json.loads(
    (ROOT / "benchmarks/w3/panel/reference.json").read_text(encoding="utf-8")
)["phase_boundary"]
STATES: Final = {s["id"]: s for s in REF["states"]}
HINTED: Final = tuple(k for k, s in STATES.items() if "hint" in s["starts"])
IDS: Final = ("C2H4", "Cl2", "EDC", "VC", "HCl")
SUBSTREAM: Final = "mixed"
PROVENANCE: Final = {"actor": "W3-WO8", "operation": "create", "timestamp": "2026-12-11T00:00:00Z"}


# -- the revisions ---------------------------------------------------------------------------


def _ident(state: str) -> str:
    return f"w3-pb-{state[-1].lower()}"


def state_revision(state: str) -> dict[str, Any]:
    """§3's flowsheet at `state`: F9 (W3.1a stream 9) -> V (`p_spec` the state's) -> `s10` ->
    D (`pressure_drop` 0, `D~Q[duty]` 0 W) -> `s10v`, `s10l` -> two sinks."""
    feed, amounts = _feed(9)
    feed["id"] = "F9"
    for amount in amounts:
        amount["target"]["variable"] = amount["target"]["variable"].replace("S9@", "s9@")
    p_spec = STATES[state]["p_spec_Pa"]
    valve = _instance(
        "V", "std.valve", "valve", {"p_spec": _pressure(float(p_spec), f"{state} p_spec")}
    )
    drum = _instance(
        "D", "std.flash", "flash", {"pressure_drop": _pressure(0.0, "W3.1b §3: no drop")}
    )
    duty = {
        "id": "q_D",
        "target": {"variable": "D~Q[duty]"},
        "kind": "heat_rate",
        "unit": "W",
        "value": 0.0,
        "tolerance": {"absolute": 1e-09},
        "role": "fixed",
        "provenance": "W3.1b §3: adiabatic drum",
    }
    document = revision(
        _ident(state),
        [
            feed,
            valve,
            drum,
            _instance("Kv", "std.sink", "product_sink", {}),
            _instance("Kl", "std.sink", "product_sink", {}),
        ],
        [
            _connection("s9", ("F9", "outlet"), ("V", "inlet")),
            _connection("s10", ("V", "outlet"), ("D", "inlet")),
            _connection("s10v", ("D", "vapor"), ("Kv", "inlet")),
            _connection("s10l", ("D", "liquid"), ("Kl", "inlet")),
        ],
        [*amounts, duty],
    )
    document["provenance"] = dict(PROVENANCE)
    return document


def _hint_quantity(kind: str, unit: str, value: float) -> dict[str, Any]:
    return {
        "kind": kind,
        "unit": unit,
        "value": value,
        "dimension": list(dimension_of(kind)),
        "meaning": "W3.1b §3 hint start (a two-phase TP state)",
        "role": "free",
    }


def hint() -> dict[str, Any]:
    """§3 "Starts", *hint*: amounts = F9's, T 277.27 K, P 1013250 Pa on `s10`."""
    found = {
        f"s10@{SUBSTREAM}~n[{c}]": _hint_quantity("molar_flow", "mol/s", float(REF["n_mol_s"][c]))
        for c in IDS
    }
    found["s10~T"] = _hint_quantity("temperature", "K", float(REF["hint"]["T_K"]))
    found["s10~P"] = _hint_quantity("pressure", "Pa", float(REF["hint"]["P_Pa"]))
    return found


def hinted_revision(state: str) -> dict[str, Any]:
    """`state_revision(state)` with §3's hint on `s10` (the second change set's result)."""
    document = state_revision(state)
    document["revision_id"] = f"{_ident(state)}-hint"
    document["parent_revision"] = _ident(state)
    (s10,) = (c for c in document["connections"] if c["id"] == "s10")
    s10["initialization_hint"] = hint()
    return document


def state_change_set(state: str) -> dict[str, Any]:
    """One `set` per top-level member of `state_revision(state)` (as X08's `changeset.json`)."""
    document = state_revision(state)
    return {
        "edits": [
            {"operation": "set", "path": [key], "value": value}
            for key, value in document.items()
            if key not in ("revision_id", "parent_revision")
        ],
        "expected_revision": None,
        "idempotency_key": f"{document['revision_id']}-changeset-1",
        "new_revision_id": document["revision_id"],
    }


def hint_change_set(state: str) -> dict[str, Any]:
    """The second change set: §3's hint on `s10` of `state`'s committed revision."""
    document = state_revision(state)
    index = next(k for k, c in enumerate(document["connections"]) if c["id"] == "s10")
    return {
        "edits": [
            {
                "operation": "set",
                "path": ["connections", index, "initialization_hint"],
                "value": hint(),
            }
        ],
        "expected_revision": _ident(state),
        "idempotency_key": f"{_ident(state)}-hint-changeset-1",
        "new_revision_id": f"{_ident(state)}-hint",
    }


def case_revisions() -> dict[str, Any]:
    """`revision.json`'s generator."""
    return {
        "states": {k: state_revision(k) for k in STATES},
        "hint": {k: hinted_revision(k) for k in HINTED},
    }


def case_change_sets() -> dict[str, Any]:
    """`changeset.json`'s generator."""
    return {
        "states": {k: state_change_set(k) for k in STATES},
        "hint": {k: hint_change_set(k) for k in HINTED},
    }


# -- the public route --------------------------------------------------------------------------

#: The runs of §3's outcome table: (state, start); NC-PB is PB-E prop under the iteration cap 1.
RUNS: Final = (
    ("PB-A", "prop"),
    ("PB-B", "prop"),
    ("PB-B", "hint"),
    ("PB-C", "prop"),
    ("PB-D", "prop"),
    ("PB-D", "hint"),
    ("PB-E", "prop"),
    ("PB-E", "nc"),
)
DRUM: Final = "D#drum"
TAU_TM: Final = float(REF["tau_tm"])
#: §6: T 1e-8 relative; β, x, y 1e-8 absolute; vapour 1e-9·n_tot; tm_min 1e-9; P 1e-9 relative;
#: valve ĥ 1e-12 relative.
T_REL: Final = Decimal("1e-8")
ABS: Final = 1e-8
VAPOUR: Final = 1e-9 * float(REF["n_tot_mol_s"])
TM_ABS: Final = 1e-9
P_REL: Final = 1e-9
H_REL: Final = 1e-12
#: Findings (`docs/W3_DECISIONS.md`); each strict xfail below names one.
F3: Final = (
    "W3-R1-3b-F2 (W3-WO8-F3; rulings §12.2 Q-2): PB-B hint ends BOUND_BLOCKED (FAILED, class zero "
    "flow) after the drum reads its branch (0 root_absent), with observation amount:D#drum:FLUID"
)


def _cli(*argv: str) -> tuple[int, Any]:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = main(list(argv))
    text = out.getvalue()
    return code, (json.loads(text) if text.strip().startswith("{") else text)


def _api(project: Path, operation: str, request: Mapping[str, Any]) -> dict[str, Any]:
    file = project.parent / f"{operation}.json"
    file.write_text(json.dumps(request), encoding="utf-8")
    code, document = _cli("api", operation, "--project", str(project), "--json-file", str(file))
    assert code == 0, (operation, document)
    assert isinstance(document, dict)
    return document


def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _solve(root: Path, state: str, start: str) -> SimpleNamespace:
    """`changeset.json`'s change set(s) of `state` committed to an empty project (the hint's
    second for `hint`), solved under `default`; `nc` caps the run at one iteration (X08-WO4-B's
    double). `run` is `None` when the route raised (the solve's `error` says why)."""
    project = root / "project"
    code, _ = _cli("project", "init", str(project), "--project-id", _ident(state))
    assert code == 0
    sets = _read(PB / "changeset.json")
    committed = _api(project, "commit_change", sets["states"][state])
    if start == "hint":
        committed = _api(project, "commit_change", sets["hint"][state])
    assert committed["status"] == "committed", committed
    runs: list[Any] = []
    original = v2_compiled_run.run_v2_compiled
    flash = material_model.MaterialModel._flash
    absent: list[str] = []  # the drum kernel's `root_absent` raises (W3-R1-3b, rulings §12)

    def counted(self: Any, point_id: str, inputs: Any) -> Any:
        try:
            return flash(self, point_id, inputs)
        except Exception as error:
            if point_id == DRUM and "root_absent" in str(error):
                absent.append(str(error))
            raise

    def spy(revision: Any, store: Any, policy: Any, *rest: Any, **keywords: Any) -> Any:
        if start == "nc":
            policy = dataclasses.replace(policy, max_iterations_per_attempt=1)
        run = original(revision, store, policy, *rest, **keywords)
        runs.append(run)
        return run

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(v2_compiled_run, "run_v2_compiled", spy)
        patch.setattr(material_model.MaterialModel, "_flash", counted)
        started = time.perf_counter()
        solved = _api(
            project, "solve", {"revision_id": committed["revision_id"], "policy_id": "default"}
        )
        wall = time.perf_counter() - started
    if not runs:
        return SimpleNamespace(
            solved=solved, wall=wall, run=None, state={}, certificate={}, absent=absent
        )
    artifacts = project / "jobs" / solved["job_id"] / "bundle" / "artifacts"
    (run,) = runs
    return SimpleNamespace(
        solved=solved,
        wall=wall,
        run=run,
        state=_read(artifacts / "solution-state.json")["variables"],
        certificate=_read(artifacts / "solution-certificate.json"),
        absent=absent,
    )


class _Runs:
    """Each run solved once, on first use."""

    def __init__(self, factory: pytest.TempPathFactory) -> None:
        self._factory, self._found = factory, {}

    def __getitem__(self, key: tuple[str, str]) -> SimpleNamespace:
        if key not in self._found:
            root = self._factory.mktemp(f"w3-wo8-{key[0]}-{key[1]}")
            self._found[key] = _solve(root, *key)
            case = self._found[key]
            result = case.run.result if case.run is not None else None
            print(
                f"\n{key[0]} {key[1]}: wall {case.wall:.2f} s; "
                + (
                    f"{result.outcome}, attempts {len(result.attempts)}, iterations "
                    f"{[r.iterations for r in result.attempts]}, "
                    f"{case.solved['verification_status']}"
                    if result is not None
                    else f"refused {case.solved['error']['message']}"
                )
                + f"; drum root_absent {len(case.absent)}"
            )
        return self._found[key]


@pytest.fixture(scope="module")
def runs(tmp_path_factory: pytest.TempPathFactory) -> _Runs:
    return _Runs(tmp_path_factory)


# -- reading a run ---------------------------------------------------------------------------


def _class(case: SimpleNamespace) -> str:
    """X08-WO4's class map on the run's carrier (`ContractResult`)."""
    from test_boundary_diagnostics import classify  # noqa: PLC0415

    return classify(case.run.result)


def _drum_set(case: SimpleNamespace) -> tuple[str, ...]:
    """The drum's phase set on the final attempt (FLUID labels, W3-WO5-F2)."""
    record = case.run.result.attempts[-1]
    (found,) = (v for kind, s, v in record.signature if kind == "phase_set" and s == DRUM)
    return tuple(found.split("+"))


def _amounts(case: SimpleNamespace, connection: str) -> dict[str, float]:
    return {c: case.state[f"{connection}@{SUBSTREAM}~n[{c}]"] for c in IDS}


def _drum_t(case: SimpleNamespace) -> float:
    (point,) = (p for p in case.run.certified.stream_points if p.connection == "s10l")
    return point.temperature


def _rel(value: float, reference: str) -> Decimal:
    expected = Decimal(reference)
    return abs(Decimal(value) - expected) / abs(expected)


def _report(case: SimpleNamespace) -> dict[str, Any]:
    (point,) = (p for p in case.certificate["phase_report"]["points"] if p["point_id"] == DRUM)
    return point


def _verified(case: SimpleNamespace) -> bool:
    return case.solved["verification_status"] == "VERIFIED"


def _final_state(case: SimpleNamespace, state: str) -> list[str]:
    """§6's final-state items (T, β, vapour, x, y, phase count): each miss as text."""
    ref = STATES[state]
    misses = []
    t = _drum_t(case)
    rel = _rel(t, ref["T_K"])
    vapour, liquid = _amounts(case, "s10v"), _amounts(case, "s10l")
    v_tot, n_tot = sum(vapour.values()), float(REF["n_tot_mol_s"])
    beta = v_tot / n_tot
    print(
        f"\n{state}: T {t!r} K (ref {ref['T_K']}, rel {rel:.2e}); vapour {v_tot!r} mol/s (ref "
        f"{ref['vapor_mol_s']}, diff {abs(v_tot - float(ref['vapor_mol_s'])):.2e}); beta {beta!r} "
        f"(diff {abs(beta - float(ref['beta'])):.2e}); drum set {_drum_set(case)}"
    )
    if rel > T_REL:
        misses.append(f"T rel {rel:.2e}")
    if abs(v_tot - float(ref["vapor_mol_s"])) > VAPOUR:
        misses.append(f"vapour diff {abs(v_tot - float(ref['vapor_mol_s'])):.2e}")
    if abs(beta - float(ref["beta"])) > ABS:
        misses.append(f"beta diff {abs(beta - float(ref['beta'])):.2e}")
    phases = 2 if ref["signature"] == "VAPOR+LIQUID" else 1
    if len(_drum_set(case)) != phases:
        misses.append(f"drum set {_drum_set(case)}, {phases} phase(s) expected")
    if phases == 2:
        for name, amounts in (("x", liquid), ("y", vapour)):
            total = sum(amounts.values())
            for c in IDS:
                expected = float(ref[name].get(c, "0"))
                found = amounts[c] / total if total else float("nan")
                if c in ref[name]:
                    if not abs(found - expected) <= ABS:
                        misses.append(f"{name}[{c}] diff {abs(found - expected):.2e}")
                elif amounts[c] != 0.0:
                    misses.append(f"{name}[{c}] {amounts[c]!r} not an exact zero")
    return misses


def _restarted(case: SimpleNamespace) -> list[Any]:
    return [r for r in case.run.result.attempts if r.decision == "restart"]


# -- the committed files -----------------------------------------------------------------------


def test_the_committed_files_are_the_case() -> None:
    """`revision.json` and `changeset.json` are their generators' output; F9 is W3.1a's stream 9
    (the panel's `n_mol_s`, T9, P9); each state's p_spec is the registered one."""
    assert _read(PB / "revision.json") == case_revisions()
    assert _read(PB / "changeset.json") == case_change_sets()
    for state in STATES:
        document = state_revision(state)
        (feed,) = (i for i in document["instances"] if i["id"] == "F9")
        assert feed["parameters"]["t_spec"]["value"] == float(REF["T9_K"])
        assert feed["parameters"]["p_spec"]["value"] == float(REF["P9_Pa"])
        amounts = {s["target"]["variable"]: s["value"] for s in document["specifications"]}
        for c in IDS:
            assert amounts[f"s9@{SUBSTREAM}~n[{c}]"] == float(REF["n_mol_s"][c])
        (valve,) = (i for i in document["instances"] if i["id"] == "V")
        assert valve["parameters"]["p_spec"]["value"] == float(STATES[state]["p_spec_Pa"])


def test_the_change_sets_commit_to_revision_json() -> None:
    """Each state's change set, and on PB-B and PB-D the hint's second one, commits READY to an
    empty application with `revision.json`'s content hash."""
    from openflowsheet.application.local import LocalApplication  # noqa: PLC0415
    from openflowsheet.application.transaction_types import Change  # noqa: PLC0415
    from openflowsheet.revision_v2 import content_hash  # noqa: PLC0415

    sets, revisions = _read(PB / "changeset.json"), _read(PB / "revision.json")
    for state in STATES:
        with LocalApplication.in_memory() as app:
            pairs = [(sets["states"][state], revisions["states"][state])]
            if state in HINTED:
                pairs.append((sets["hint"][state], revisions["hint"][state]))
            for change_set, revision_document in pairs:
                committed = app.commit_change(*Change.from_change_set(change_set))
                assert committed.status == "committed", committed
                assert committed.validation is not None
                assert committed.validation.status == "READY_FOR_SIMULATION"
                stored = app.get_revision(committed.revision_id).as_document()["value"]
                assert stored["content_hash"] == content_hash(revision_document)


# -- R5.A1 to A10 ------------------------------------------------------------------------------


def test_r5_a1_pb_a(runs: _Runs) -> None:
    """R5.A1: PB-A prop: T_drum, β = 0, no vapour, one phase at the drum; T equals VCM's T10."""
    case = runs["PB-A", "prop"]
    misses = _final_state(case, "PB-A")
    t10 = json.loads((ROOT / "benchmarks/w3/reference.json").read_text(encoding="utf-8"))
    (row,) = (s for s in t10["streams"] if int(s["stream"]) == 10)
    rel = _rel(_drum_t(case), row["T_K"])
    print(f"PB-A vs VCM T10 {row['T_K']}: rel {rel:.2e}")
    assert _verified(case), case.solved["verification_status"]
    assert not misses, misses
    assert rel <= T_REL


def test_r5_a2_pb_b_prop(runs: _Runs) -> None:
    """R5.A2: PB-B prop: as A1; the drum's reported tm_min = +1.198e-5 within 1e-9;
    `near_threshold` false; no restart cause."""
    case = runs["PB-B", "prop"]
    misses = _final_state(case, "PB-B")
    stability = _report(case)["phase_stability"]
    diff = abs(stability["tm_min"] - float(STATES["PB-B"]["tm_liquid"]))
    print(
        f"PB-B tm_min {stability['tm_min']!r} (ref {STATES['PB-B']['tm_liquid']}, diff {diff:.2e})"
    )
    assert _verified(case), case.solved["verification_status"]
    assert not misses, misses
    assert diff <= TM_ABS, diff
    assert stability["near_threshold"] is False
    assert not case.run.result.near_threshold.get("D")
    assert [r.cause for r in case.run.result.attempts] == [""]


def test_r5_a3_pb_b_hint(runs: _Runs) -> None:
    """R5.A3: PB-B hint: the final state as A2's; class zero flow on the attempt record."""
    case = runs["PB-B", "hint"]
    found = _class(case)
    print(f"PB-B hint: class {found}; {case.run.result.outcome}")
    assert found == "zero_flow", found
    assert _verified(case), case.solved["verification_status"]
    misses = _final_state(case, "PB-B")
    assert not misses, misses
    diff = abs(_report(case)["phase_stability"]["tm_min"] - float(STATES["PB-B"]["tm_liquid"]))
    assert diff <= TM_ABS, diff


#: W3 rulings §24.4: Cl2 is absent from F9, so its amounts on `s9` and `s10` sit on their bound at
#: the opening and at x, on R-064's released set Z*; the factorization's rounding there is +-1.6e-17
#: and, where negative (Prescott, the macOS leg), puts them among Newton's raw blockers.
RELEASED: Final = (f"s9@{SUBSTREAM}~n[Cl2]", f"s10@{SUBSTREAM}~n[Cl2]")


def _injected(root: Path, entry: float | None) -> tuple[SimpleNamespace, list[Any]]:
    """PB-B hint with the first call of `contract._Run.blocked` given `RELEASED` among its
    blockers, sorted by variable index (Newton's order); each is first asserted at `x == 0.0`, on
    its lower bound `0.0`, with `blocked_direction` entry `0.0` (on Z*: a released blocker, not a
    made-up one). `entry` sets their `blocked_direction` entries on a copy (F3-N2's genuine
    blockers); `None` keeps them. Returns the case and the hook's return value at that call."""
    original = contract._Run.blocked
    returned: list[Any] = []
    seen: list[tuple[tuple[str, ...], tuple[str, ...]]] = []

    def blocked(self: Any, result: Any) -> Any:
        if returned:
            return original(self, result)
        position = {vid: at for at, vid in enumerate(self.problem.variable_ids)}
        direction = result.blocked_direction
        assert result.outcome == "BOUND_BLOCKED" and direction is not None, result.outcome
        for vid in RELEASED:
            at = position[vid]
            found = (result.x[at], self.problem.lower_bounds[vid], direction[at])
            assert found == (0.0, 0.0, 0.0), (vid, found)
        if entry is not None:
            direction = direction.copy()
            direction[[position[vid] for vid in RELEASED]] = entry
        blocked_by = tuple(sorted({*result.blocked_by, *RELEASED}, key=position.__getitem__))
        seen.append((result.blocked_by, blocked_by))  # printed after the solve (its stdout is JSON)
        conversion = original(
            self, dataclasses.replace(result, blocked_by=blocked_by, blocked_direction=direction)
        )
        returned.append(conversion)
        return conversion

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(contract._Run, "blocked", blocked)
        case = _solve(root, "PB-B", "hint")
    print(f"\nPB-B hint: blocked_by {seen[0][0]} -> {seen[0][1]}" if seen else "\nhook not called")
    assert len(returned) == 1, returned
    return case, returned


def test_f3_n1_released_blockers_leave_the_vanishing_slot(tmp_path: Path) -> None:
    """F3-N1 (W3 rulings §24.4, the falsifier): with the two released Cl2 amounts among the
    hook's blockers, PB-B hint still restarts on `vanishing_slot(D#drum, FLUID)` and passes R5.A3
    (class zero flow, VERIFIED, A2's final state, tm_min within 1e-9). At 3e103665's
    `phase/contract.py` this run ends BOUND_BLOCKED, FAILED (the macOS leg's outcome)."""
    case, _ = _injected(tmp_path, None)
    result = case.run.result
    print(f"PB-B hint (F3-N1): {result.outcome}, causes {[r.cause for r in result.attempts]}")
    assert result.attempts[0].cause == "vanishing_slot(D#drum, FLUID)", result.attempts[0].cause
    assert _class(case) == "zero_flow", _class(case)
    assert _verified(case), case.solved["verification_status"]
    misses = _final_state(case, "PB-B")
    assert not misses, misses
    diff = abs(_report(case)["phase_stability"]["tm_min"] - float(STATES["PB-B"]["tm_liquid"]))
    assert diff <= TM_ABS, diff


@pytest.mark.parametrize("entry", [-1e-3, -math.ulp(0.0)], ids=["minus-1e-3", "minus-denormal"])
def test_f3_n2_genuine_slotless_blockers_stay_blocked(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, entry: float
) -> None:
    """F3-N2 (W3 rulings §24.4, the control): the same injection with the injected entries of
    `blocked_direction` set to `entry` < 0 (genuine blockers that map to no slot): the hook returns
    `None` and the run ends BOUND_BLOCKED, one attempt, FAILED, class zero flow. A filter by name
    or by `phase_amounts` instead of by the exact direction fails here; the smallest negative
    double (review W3-CI1-F3 should-fix) pins the exact comparison: any `< -tol` filter fails.
    The subject is one solve: the run's second start (D08-SCALE §5.1), which the injection does not
    reach and which converges to PB-B's state, is off (DECISION SCALE-A-5)."""
    monkeypatch.setattr(v2_compiled_run, "repropagated", lambda *_: None)
    case, returned = _injected(tmp_path, entry)
    result = case.run.result
    print(f"PB-B hint (F3-N2): {result.outcome}, {len(result.attempts)} attempt(s)")
    assert returned == [None], returned
    assert result.outcome == "BOUND_BLOCKED", result.outcome
    assert len(result.attempts) == 1, len(result.attempts)
    assert case.solved["verification_status"] == "FAILED", case.solved["verification_status"]
    assert _class(case) == "zero_flow", _class(case)


def test_r5_a4_pb_c(runs: _Runs) -> None:
    """R5.A4: PB-C prop: |tm_min| <= tau_tm and `near_threshold` true at the drum point, the
    verdict carrying `near_threshold` (or not VERIFIED); T; β <= 1e-8. VERIFIED without the flag
    is a failure (silent ambiguity)."""
    case = runs["PB-C", "prop"]
    stability = _report(case)["phase_stability"]
    flagged = "near_threshold" in json.dumps(case.certificate["limitations"])
    print(
        f"PB-C: tm_min {stability['tm_min']!r} (tau_tm {TAU_TM}); drum near_threshold "
        f"{stability['near_threshold']}; carrier {case.run.result.near_threshold}; verdict "
        f"{case.solved['verification_status']}, near_threshold limitation {flagged}"
    )
    rel = _rel(_drum_t(case), STATES["PB-C"]["T_K"])
    beta = sum(_amounts(case, "s10v").values()) / float(REF["n_tot_mol_s"])
    assert rel <= T_REL, rel
    assert beta <= ABS, beta
    assert abs(stability["tm_min"]) <= TAU_TM
    assert stability["near_threshold"] is True
    assert flagged or not _verified(case)


def _near_entries(case: SimpleNamespace) -> list[dict[str, Any]]:
    return [
        entry
        for entry in case.certificate["limitations"]
        if isinstance(entry, dict) and entry.get("kind") == "near_threshold"
    ]


def test_r1_5c_the_near_entry_names_the_claimed_quantity(runs: _Runs) -> None:
    """W3 rulings §14.3 (W3-R1-5c): PB-C prop's `near_threshold` entry is the claim's tm_min
    against tau_tm, not the verifier's trivial tm* (-1.11e-16) against a null threshold; PB-A
    and PB-B prop carry none."""
    case = runs["PB-C", "prop"]
    assert _verified(case), case.solved["verification_status"]
    entries = _near_entries(case)
    print(f"PB-C near_threshold entries: {entries!r}")
    assert entries == [
        {
            "check": "phase_admissibility.D#drum.stability",
            "kind": "near_threshold",
            "value": 4.5166315132405543e-11,
            "threshold": 1e-08,
        }
    ], entries
    assert entries[0]["value"] == _report(case)["phase_stability"]["tm_min"]
    assert entries[0]["threshold"] == TAU_TM
    for name in ("PB-A", "PB-B"):
        assert not _near_entries(runs[name, "prop"]), name


@pytest.mark.parametrize("key", RUNS, ids=[f"{k[0]}-{k[1]}" for k in RUNS])
def test_r1_3b_the_drum_reads_its_branch(runs: _Runs, key: tuple[str, str]) -> None:
    """W3-R1-3b (rulings §12): the drum's kernel raises no `root_absent` at any PB run (PB-D prop
    had 80 refused trials, PB-D hint an `unsupported` refusal, PB-B hint 3 raises at 78bcfab9);
    PB-D prop restarts to two phases at the drum."""
    case = runs[key]
    assert case.run is not None, case.solved["error"]["message"]
    assert not case.absent, case.absent[:3]
    if key == ("PB-D", "prop"):
        assert _restarted(case)
        assert _drum_set(case) == ("FLUID", "FLUID.2"), _drum_set(case)


def test_r5_a5_pb_d_prop(runs: _Runs) -> None:
    """R5.A5: PB-D prop: two phases at the drum; T, β, vapour, x, y; class wrong regime with an
    observation `tm_min:<drum>` < -tau_tm on the restarted attempt; final tm_min >= -tau_tm."""
    case = runs["PB-D", "prop"]
    found = _class(case)
    print(f"PB-D prop: class {found}; {case.run.result.outcome}; {case.run.result.message}")
    assert found == "wrong_regime", found
    assert _verified(case), case.solved["verification_status"]
    misses = _final_state(case, "PB-D")
    assert not misses, misses
    restarted = _restarted(case)
    assert restarted and restarted[0].observations[f"tm_min:{DRUM}"] < -TAU_TM
    final = _report(case)["phase_stability"]["tm_min"]
    assert final is None or final >= -TAU_TM, final


def test_r5_a6_pb_d_hint(runs: _Runs) -> None:
    """R5.A6: PB-D hint: the final state as A5's; class none."""
    case = runs["PB-D", "hint"]
    assert case.run is not None, case.solved["error"]["message"]
    found = _class(case)
    print(f"PB-D hint: class {found}")
    assert _verified(case), case.solved["verification_status"]
    misses = _final_state(case, "PB-D")
    assert not misses, misses
    assert found == "none", found


def test_r5_a7_pb_e_prop(runs: _Runs) -> None:
    """R5.A7: PB-E prop: T, β = 0.0151934644, vapour 8.1678691 mol/s, x, y; class wrong regime
    (the restarted attempt observes `tm_min:<drum>` < -tau_tm)."""
    case = runs["PB-E", "prop"]
    found = _class(case)
    restarted = _restarted(case)
    tm = restarted[0].observations.get(f"tm_min:{DRUM}") if restarted else None
    print(f"PB-E prop: class {found}; restarted tm_min {tm!r}")
    assert _verified(case), case.solved["verification_status"]
    misses = _final_state(case, "PB-E")
    assert not misses, misses
    assert found == "wrong_regime", found
    assert tm is not None and tm < -TAU_TM


@pytest.mark.parametrize("state", list(STATES))
def test_r5_a8_regime_contrast(runs: _Runs, state: str) -> None:
    """R5.A8: the vapour outlet <= 5.376e-7 mol/s at A, B, C and the reference's (>= 2800x the
    tolerance) at D, E; P of `s10` and of the drum (its outlets, ΔP 0) = p_spec within 1e-9."""
    case = runs[state, "prop"]
    vapour = sum(_amounts(case, "s10v").values())
    expected = float(STATES[state]["vapor_mol_s"])
    p_spec = float(STATES[state]["p_spec_Pa"])
    pressures = {k: case.state[k] for k in ("s10~P", "s10v~P", "s10l~P")}
    print(
        f"\n{state}: vapour {vapour!r} (ref {expected!r}, diff {abs(vapour - expected):.2e}); "
        f"P {pressures}"
    )
    if expected == 0.0:
        assert vapour <= VAPOUR, vapour
    else:
        assert expected >= 2800 * VAPOUR
        assert abs(vapour - expected) <= VAPOUR, abs(vapour - expected)
    for key, p in pressures.items():
        assert abs(p - p_spec) <= P_REL * p_spec, (key, p)


def test_r5_a9_nc_pb(runs: _Runs) -> None:
    """R5.A9: NC-PB (PB-E prop, iteration cap 1) graded failed, class numerical with a
    `residual_norm` observation, never verified."""
    case = runs["PB-E", "nc"]
    result = case.run.result
    found = _class(case)
    print(f"NC-PB: {result.outcome}, {case.solved['verification_status']}, class {found}")
    assert case.solved["verification_status"] == "FAILED"
    assert result.outcome != "CONVERGED"
    assert found == "numerical", found
    assert "residual_norm" in result.attempts[-1].observations


#: The runs A10 misses, each with its finding: none since W3-R1-4 (PB-B hint, unconverged at
#: W3-R1-3b-F2, restarts on its vanishing slot and converges).
A10_MISSES: Final[dict[tuple[str, str], str]] = {}


@pytest.mark.parametrize(
    "key",
    [
        pytest.param(
            k,
            id=f"{k[0]}-{k[1]}",
            marks=[pytest.mark.xfail(strict=True, reason=A10_MISSES[k])] if k in A10_MISSES else [],
        )
        for k in RUNS
    ],
)
def test_r5_a10_duty_and_valve_enthalpy(runs: _Runs, key: tuple[str, str]) -> None:
    """R5.A10: at every PB run the drum duty |Q| <= tau_E (`energy_balance.D`'s tolerance) and
    the valve's ĥ_10 = ĥ_9 within 1e-12 relative."""
    case = runs[key]
    assert case.run is not None, case.solved["error"]["message"]
    (check,) = (c for c in case.certificate["checks"] if c["id"] == "energy_balance.D")
    q, tau = case.state["D~Q[duty]"], float(check["tolerance"])
    h9, h10 = case.state["s9~h"], case.state["s10~h"]
    rel = abs(h10 - h9) / abs(h9)
    print(f"\n{key}: Q {q!r} W (tau_E {tau!r}); h10 {h10!r}, h9 {h9!r}, rel {rel:.2e}")
    assert abs(q) <= tau
    assert rel <= H_REL


if __name__ == "__main__":
    PB.mkdir(parents=True, exist_ok=True)
    for name, build in (("revision.json", case_revisions), ("changeset.json", case_change_sets)):
        text = json.dumps(build(), indent=1, ensure_ascii=False) + "\n"
        (PB / name).write_text(text, encoding="utf-8")
