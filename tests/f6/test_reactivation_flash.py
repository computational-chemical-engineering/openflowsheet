"""ADR 0065 D8 (Q1.R6 (1)) and E-F6-7 = Q1.A9 (c) on `std.flash` (F6-W5b5): a fixed-(T, P)
flash opened single-phase with a two-phase root; the restart's vapour `ĥ` is its opening flash's.

The case (DECISION F6-W5b5-1): the sheet method at C = 3, FEED-1 at 300 K and P_r, the drum in
T specification (`test_std_flash.run_t`, hand-assembled: the route refuses `{derived}` targets,
F6-W5b2b-F2). The root is the subcooled drum at T_spec = 300 K (`vapor` dormant, `V~h` labelled
by `flash_outlet_vapor`); the warm start is that root with T_spec moved to FLS-1's two-phase
350 K (`fls_t~x[T]` = 350), re-seeded at the start as the route re-seeds its start (`V` does not
flow there: nothing is seeded, `V~h` stays labelled). The cold start is FLS-1 T itself
(`run_t(FEED_1, 350.0)`). The restart that releases `V~h` is the one whose opening finds
`flash_outlet_vapor` absent; its seed is `phase_outlet`, compared bitwise with an independent
evaluation of the drum point at that opening on a fresh problem (strict xfail, ESCALATION
F6-W5b5-Q2: 1 ulp off, the seed's mass is the port's, not the phase's).
"""

from __future__ import annotations

import math
import struct
from typing import Any, Final

import numpy as np
import pytest
from sheet_method import M, ids, solve_from
from test_std_flash import FEED_1, SPEC, run_t, t_sheet

from openflowsheet.canonical import state_sha256
from openflowsheet.material.model import LABEL_INPUTS, MaterialModel
from openflowsheet.orchestrator.roots import root_fingerprint, same_root
from openflowsheet.units_v2 import reactivation

H_V: Final = "V~h"
T_SPEC: Final = f"{SPEC}~x[T]"


def _bits(value: float) -> str:
    return struct.pack("<d", value).hex()


@pytest.fixture(scope="module")
def root() -> tuple[Any, np.ndarray]:
    """The subcooled drum in T specification (300 K): `vapor` dormant, its `ĥ` labelled."""
    _, problem, result = run_t(FEED_1, 300.0)
    assert result.outcome == "CONVERGED", result.message
    x = np.array(result.x, dtype=np.float64)
    vapour = ids(problem.topology.layouts["V"])
    assert [problem.at(v, x) for v in vapour["n"]] == [0.0, 0.0, 0.0]
    assert reactivation.labelled_at(problem, x) == {H_V}
    return problem, x


@pytest.fixture(scope="module")
def cold() -> tuple[Any, Any]:
    """FLS-1 in T specification (350 K) from upstream propagation's start."""
    _, problem, result = run_t(FEED_1, 350.0)
    assert result.outcome == "CONVERGED", result.message
    return problem, result


@pytest.fixture
def counted(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Q1.A9's instrumented counter by call site: each point id counted with a label input."""
    named: list[str] = []
    count_label = MaterialModel._count_label_input

    def spy(self: MaterialModel, point_id: str) -> None:
        before = LABEL_INPUTS.count
        count_label(self, point_id)
        if LABEL_INPUTS.count != before:
            named.append(point_id)

    monkeypatch.setattr(MaterialModel, "_count_label_input", spy)
    LABEL_INPUTS.count = 0
    return named


def _warm(root: tuple[Any, np.ndarray]) -> tuple[Any, np.ndarray]:
    """The root with T_spec at 350 K, re-seeded as the route re-seeds its start."""
    problem = t_sheet(FEED_1, 350.0).problem()
    assert problem.variable_ids == root[0].variable_ids
    x0 = root[1].copy()
    x0[problem.variable_ids.index(T_SPEC)] = 350.0
    problem._x = x0  # as `sheet_method.start`
    seeded: list[reactivation.Seeded] = []
    x0 = problem.reactivate(x0, reactivation.labelled_at(problem, root[1]), seeded)
    assert seeded == [] and problem.labelled == {H_V}  # `V` does not flow at the warm start
    return problem, x0


def _restarts(problem: Any) -> list[tuple[np.ndarray, np.ndarray, frozenset[str]]]:
    """Spy on `reopen`: (state in, state out, present forms) of every restart opening."""
    found: list[tuple[np.ndarray, np.ndarray, frozenset[str]]] = []
    reopen = problem.reopen

    def spy(x: np.ndarray, present: frozenset[str]) -> np.ndarray:
        out = reopen(x, present)
        found.append((x.copy(), np.array(out, dtype=np.float64), present))
        return out

    problem.reopen = spy
    return found


def _opening_flash_vapour_h(x: np.ndarray) -> tuple[float, tuple[str, ...]]:
    """Independent of the seed: the drum point opened at `x` on a fresh problem, `fsum(n h)` of
    its VAPOR slot over the mass of that slot's own amounts (from +0.0); and the signature."""
    fresh = t_sheet(FEED_1, 350.0).problem()
    inputs = fresh.point_inputs("flash#drum", x)
    fresh.model.open("flash#drum", inputs)
    found = fresh.model.evaluate("flash#drum", inputs)
    out = dict(zip(fresh.compiled.points["flash#drum"].symbols, found.values, strict=True))
    signature = tuple(fresh.model.signature("flash#drum") or ())
    amounts = [0.0, 0.0, 0.0]
    for k, n in enumerate(found.phase_amounts[signature.index("VAPOR")]):
        amounts[k] += n
    mass = math.fsum(M * n for n in amounts)
    return math.fsum([out["VAPOR.n"] * out["VAPOR.h"]]) / mass, signature


def _same_root(problem: Any, result: Any, cold: tuple[Any, Any]) -> tuple[str, float]:
    """T03 §8.3's `same_root` of the warm and the cold root (the route issues no fingerprint:
    each is built here, `branch_found` the final attempt's rendered signature), and the largest
    scaled distance."""
    ids_ = problem.variable_ids
    meta = problem.backend.metadata
    prints, states = [], []
    for found in (result, cold[1]):
        state = dict(zip(ids_, (float(v) for v in found.x), strict=True))
        branch = [("flash", ";".join("/".join(e) for e in found.attempts[-1].signature))]
        prints.append(
            root_fingerprint(
                model_version=meta.model_version,
                constants_sha256=meta.constants_sha256,
                variable_ids=ids_,
                branch_found=branch,
                full_state_sha256=state_sha256(state, ids_),
            )
        )
        states.append(state)
    scales = problem.scaling.column
    verdict = same_root(prints[0], states[0], prints[1], states[1], scales, ids_)
    distance = max(abs(states[0][v] - states[1][v]) / scales[v] for v in ids_)
    return verdict, distance


def _warm_run(
    root: tuple[Any, np.ndarray],
) -> tuple[Any, Any, tuple[np.ndarray, np.ndarray, frozenset[str]]]:
    """The warm run and its one seeding restart opening (state in, state out, present forms)."""
    problem, x0 = _warm(root)
    restarts = _restarts(problem)
    result = solve_from(problem, x0)
    seeding = [(a, b, present) for a, b, present in restarts if not np.array_equal(a, b)]
    assert len(seeding) == 1
    return problem, result, seeding[0]


def _opening_seed(problem: Any, opening: tuple[np.ndarray, np.ndarray, frozenset[str]]) -> float:
    before, after, present = opening
    changed = [v for v, p, q in zip(problem.variable_ids, before, after, strict=True) if p != q]
    assert changed == [H_V] and "flash:flash_outlet_vapor" not in present
    return float(problem.at(H_V, after))


def test_q1_a9_c_restart_count_0_no_refusal_same_root(
    root: tuple[Any, np.ndarray], cold: tuple[Any, Any], counted: list[str]
) -> None:
    """Q1.A9 (c): one restart releases and seeds `V~h` (only it); count 0 (no call site), no
    domain refusal, the root `SAME` as the cold start's, with its signature."""
    problem, result, opening = _warm_run(root)
    attempts = [(a.decision, a.cause, a.core_outcome) for a in result.attempts]
    count = LABEL_INPUTS.count
    print(f"\n(c) warm: {result.outcome}; attempts {attempts}; count {count} {counted}")
    assert result.outcome == "CONVERGED", result.message
    assert count == 0 and counted == []
    assert not any("domain" in f"{a.cause} {a.message}" for a in result.attempts)
    seed = _opening_seed(problem, opening)
    vapour = ids(problem.topology.layouts["V"])
    port = [problem.at(v, opening[1]) for v in vapour["n"]]
    print(f"(c) restart opening: forms present {sorted(opening[2])}; port n {port}; ĥ_V {seed!r}")
    verdict, distance = _same_root(problem, result, cold)
    print(
        f"(c) same_root vs cold: {verdict} (scaled distance {distance:.3e}); cold attempts "
        f"{len(cold[1].attempts)}"
    )
    assert result.attempts[-1].signature == cold[1].attempts[-1].signature
    assert verdict == "SAME"


@pytest.mark.xfail(
    strict=True,
    reason="ESCALATION F6-W5b5-Q2: the phase_outlet seed divides fsum(n h) of the routed phase by "
    "the port's mass, whose amounts differ from the drum's VAPOR amounts in the last ulp at the "
    "restart opening: the seed is 1 ulp (7.3e-12 J/kg) off the opening flash's vapour h. Over "
    "the phase's own amounts it is bitwise, but FLS-1 T's root then moves V~h by 1 ulp "
    "(design lane)",
)
def test_q1_a9_c_restart_vapour_h_is_the_opening_flash_bitwise(
    root: tuple[Any, np.ndarray],
) -> None:
    """Q1.A9 (c): the restart's vapour `ĥ` bitwise an independent evaluation of the opening
    flash point (`_opening_flash_vapour_h`)."""
    problem, _, opening = _warm_run(root)
    seed = _opening_seed(problem, opening)
    flash, signature = _opening_flash_vapour_h(opening[1])
    print(f"\n(c) seed {seed!r}; opening flash {flash!r} ({signature}); |d| {abs(seed - flash)!r}")
    assert signature == ("VAPOR", "LIQUID")
    assert _bits(seed) == _bits(flash)


def _label_kept(root: tuple[Any, np.ndarray]) -> tuple[Any, Any, list[np.ndarray]]:
    """The mutation: `V~h` keeps its label at every restart (no re-seed in the contract)."""
    problem, x0 = _warm(root)
    openings: list[np.ndarray] = []

    def kept(x: np.ndarray, present: frozenset[str]) -> np.ndarray:
        if "flash:flash_outlet_vapor" not in present:
            openings.append(x.copy())
        return x

    problem.reopen = kept
    return problem, solve_from(problem, x0), openings


def test_q1_a9_c_mutation_keeping_the_label_fails_the_bitwise_seed(
    root: tuple[Any, np.ndarray], counted: list[str]
) -> None:
    """Mutation control (c): with the label kept, the released restart opens with `ĥ_V` the
    label (ĥ_1 bitwise), not the opening flash's: (c)'s bitwise assertion bites."""
    problem, result, openings = _label_kept(root)
    attempts = [(a.decision, a.cause, a.core_outcome) for a in result.attempts]
    h_1 = problem.at(ids(problem.topology.layouts["I"])["h"], openings[0]) if openings else None
    count = LABEL_INPUTS.count
    print(
        f"\n(c) mutation: {result.outcome} {result.message!r}; attempts {attempts}; count "
        f"{count} {counted}; released openings {len(openings)}; ĥ_1 {h_1!r}"
    )
    assert openings
    held = problem.at(H_V, openings[0])
    flash, _ = _opening_flash_vapour_h(openings[0])
    print(f"(c) mutation opening: ĥ_V {held!r}; opening flash {flash!r}")
    assert _bits(held) == _bits(h_1) and _bits(held) != _bits(flash)


@pytest.mark.xfail(
    strict=True,
    reason="F6-W5b5-F1: no state point reads V~h (the vapour goes to a sink), so the label kept "
    "at the restart is counted 0 and the run converges; Q1.A9's control (count >= 1, refused) "
    "needs a reader of the vapour h downstream (design lane)",
)
def test_q1_a9_c_mutation_keeping_the_label_counts_or_is_refused(
    root: tuple[Any, np.ndarray], counted: list[str]
) -> None:
    _, result, _ = _label_kept(root)
    assert LABEL_INPUTS.count >= 1 or result.outcome != "CONVERGED"
