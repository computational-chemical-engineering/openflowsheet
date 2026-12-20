"""LINE07-RR1b: `multiphase._rachford_rice`'s stop rule and its π > S pass order (codex RR-1 Q1,
Q2; codex RR1-Q a, b, c, verbatim in `docs/derivations/RR1-Q-codex.md` on main).

The rule: β is returned only where the scaled projected KKT test holds (v_p = |g_p| at β_p > 0,
max(0, −g_p) at β_p = 0, every v_p ≤ 2(π+S)ε r_p); every other exit raises
`_RRNotConvergedError`, which `solve_set` routes as a failed substitution (a FlashError) at both of
its callers. For π > S the flat pass goes first where the final lstsq truncated (RR1-Q a), only
where it needs no clipping at a zero β (codex RR-REV-1, verbatim in
`docs/derivations/RR-REV-1-codex.md` on main); otherwise the original order.

The regression (RR1-Q c) is F5's 52 distinct capped operands (`data/rr1_f5_capped_operands.json`,
recorded at wp/PERF 65c67bcd by `scripts/rr1/record.py`): before the rule each ran 500 passes and
stopped 5.5e14 units of (π+S)εr off KKT. The minimiser is the vertex (0, Σz, 0), its uniqueness
from g_0, g_2 > 0 there (RR1-Q1, 40 digits). For π > S β is compared where the minimiser is
unique; where it is not, on E, g and KKT (codex RR-1 Q2). KKT is evaluated at 40 digits on the
binary64 operands (`_kkt_units` of `test_rachford_rice`).
"""

from __future__ import annotations

import itertools
import json
import math
import sys
from pathlib import Path
from typing import Final

import numpy as np
import pytest
from numpy.typing import NDArray

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from m04_schema_fixtures import machine_class  # noqa: E402
from test_flash_cgt1 import PR_KEYS, PR_W_H  # noqa: E402
from test_rachford_rice import _kkt_units, _lstsq_calls, _reference  # noqa: E402
from test_stability_cgt1 import VALUES, _pr  # noqa: E402

from openflowsheet.phase import multiphase as mp  # noqa: E402
from openflowsheet.phase import rachford_rice as rr  # noqa: E402
from openflowsheet.phase.types import FlashError  # noqa: E402

type Array = NDArray[np.float64]

EPS: Final = float(np.finfo(float).eps)
DATA: Final = Path(__file__).resolve().parent / "data" / "rr1_f5_capped_operands.json"
#: F5's π ≤ S calls before the rule (a sample, with their β) and the operands only the rule's
#: runs reach, Python and native (`scripts/rr1/reached_b.py`)
REACHED: Final = Path(__file__).resolve().parent / "data" / "rr1b_f5_reached_operands.json"
#: the rule's bound in the units `_kkt_units` reports, (π+S)εr: 2(π+S)εr
RULE: Final = 2.0
#: codex's 3(π+S)εr gate at 40 digits, for operands captured at RR-fix (review finding 9: the
#: binary64 test does not imply 2 units at 40 digits; a random (3, 2) operand passed at 2.05)
GATE: Final = 3.0
#: near-duplicate π > S operands the rule at 52422b51 refused, and the review's hex trace
#: (`scripts/rr1/capture_fix.py`, review finding 1)
NEAR: Final = Path(__file__).resolve().parent / "data" / "rr_fix_near_duplicate_operands.json"
#: a two-slot, two-component pair with an exact inverse construction: rows of ln φ
A: Final = (0.0, 2.0)
B: Final = (2.0, 0.0)


def _hex(values: list[str]) -> Array:
    return np.array([float.fromhex(v) for v in values])


def _capped() -> list[tuple[Array, Array, Array]]:
    operands = json.loads(DATA.read_text())["operands"]
    assert len(operands) == 52
    return [
        (np.array([_hex(row) for row in o["ln_phi"]]), _hex(o["z"]), _hex(o["beta_minimiser"]))
        for o in operands
    ]


CAPPED: Final = _capped()


def _a(ln_phi: Array) -> Array:
    a: Array = np.exp(-ln_phi - np.max(-ln_phi, axis=0))
    return a


def _feed(beta: tuple[float, float], gap: float = 0.0) -> Array:
    """z with the given β as the two-slot minimiser on rows A, B: w = a⁻¹(1, 1 − gap),
    z = w ∘ (β a), so r = (1, 1 − gap) at β (g_B = gap, ≥ 0 for β_B = 0)."""
    a = _a(np.array([A, B]))
    w = np.linalg.solve(a, np.array([1.0, 1.0 - gap]))
    feed: Array = w * (np.array(beta) @ a)
    return feed


# -- the 52 capped operands (RR1-Q c: permanent regression) ------------------------------------


@pytest.mark.parametrize("case", range(52))
def test_capped_operand_reaches_the_vertex(case: int, monkeypatch: pytest.MonkeyPatch) -> None:
    """Each of F5's 52 capped operands: the outer slots exactly 0, the middle within 1e-13 Σz of
    Σz, KKT within the rule at 40 digits (probe: 0.128 units), at most 8 lstsq calls (measured at
    RR-fix: max 8, as codex RR-REV-1; before the rule 500 passes and 5.5e14 units)."""
    ln_phi, z, minimiser = CAPPED[case]
    calls = _lstsq_calls(monkeypatch)
    beta = mp._rachford_rice(ln_phi, z)
    assert beta[0] == 0.0 and beta[2] == 0.0, beta
    assert abs(beta[1] - minimiser[1]) <= 1e-13 * float(z.sum()), beta
    assert _kkt_units(ln_phi, z, beta) <= RULE
    assert calls["n"] <= 8, calls


def test_capped_operands_slot_permutations(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every slot permutation of every capped operand gives the permuted vertex (to 1e-13 Σz)
    within the rule (the pass order must not depend on where the surviving slot sits), at most 8
    lstsq calls each (measured at RR-fix over the 312: max 8, as codex RR-REV-1)."""
    calls = _lstsq_calls(monkeypatch)
    for ln_phi, z, minimiser in CAPPED:
        for perm in itertools.permutations(range(3)):
            order = list(perm)
            calls["n"] = 0
            beta = mp._rachford_rice(ln_phi[order], z)
            assert np.max(np.abs(beta - minimiser[order])) <= 1e-13 * float(z.sum()), (perm, beta)
            assert _kkt_units(ln_phi[order], z, beta) <= RULE
            assert calls["n"] <= 8, (perm, calls)


def test_stalled_off_kkt_control_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    """The negative control: the pre-rule pass order (no flat-first) on a capped operand stalls
    at the cap 0.61 r off KKT; the rule refuses it (`_RRNotConvergedError`, never a β)."""
    ln_phi, z, _ = CAPPED[0]
    original = rr._rr_direction

    def old_order(*args: object, **kwargs: object) -> object:
        kwargs["flat_first"] = False
        return original(*args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(rr, "_rr_direction", old_order)
    with pytest.raises(mp._RRNotConvergedError) as refused:
        mp._rachford_rice(ln_phi, z)
    assert refused.value.reason == "500 passes"
    assert 0.6 <= refused.value.residual <= 0.62, refused.value.residual


def test_repeated_iterate_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    """A direction that does not move β repeats the iterate: refused as a cycle, not accepted."""
    ln_phi, z, _ = CAPPED[0]
    monkeypatch.setattr(rr, "_rr_direction", lambda beta, *a, **k: (np.zeros(beta.size), False))
    with pytest.raises(mp._RRNotConvergedError) as refused:
        mp._rachford_rice(ln_phi, z)
    assert refused.value.reason == "repeated iterate"


def test_no_direction_off_kkt_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    """`_rr_direction` returning None ("no direction") at an off-KKT β is refused."""
    ln_phi, z, _ = CAPPED[0]
    monkeypatch.setattr(rr, "_rr_direction", lambda *a, **k: None)
    with pytest.raises(mp._RRNotConvergedError) as refused:
        mp._rachford_rice(ln_phi, z)
    assert refused.value.reason == "no direction"
    assert refused.value.residual > 1e-3


def test_kkt_rejects_non_finite_and_infeasible() -> None:
    """Review finding 2 (codex RR-REV-1, must-fix): `_rr_kkt` accepts no β where z/E overflows
    (it returned (True, nan) at 52422b51), no non-finite or negative β; v = r = 0 is no
    violation (worst 0, not nan)."""
    tau = 2.0 * (2 + 2) * EPS
    z = np.array([0.5, 0.5])
    overflow = np.array([[1.0, 1e-310], [1e-310, 1.0]])
    assert rr._rr_kkt(np.array([1.0, 0.0]), overflow, z, tau) == (False, math.inf)
    a = np.array([[1.0, 1.0], [0.5, 2.0]])
    assert rr._rr_kkt(np.array([1.2, -0.2]), a, z, tau) == (False, math.inf)
    assert rr._rr_kkt(np.array([math.nan, 1.0]), a, z, tau) == (False, math.inf)
    assert rr._rr_kkt(np.array([math.inf, 0.0]), a, z, tau) == (False, math.inf)
    underflow = np.array([[1.0, 1.0], [0.0, 0.0]])  # r_1 = 0 at β_1 = 0: g_1 = 1, v_1 = 0
    assert rr._rr_kkt(np.array([1.0, 0.0]), underflow, z, tau) == (True, 0.0)


def _operands(kind: str) -> list[dict[str, object]]:
    found: list[dict[str, object]] = json.loads(REACHED.read_text())[kind]
    return found


#: The machine class the pre-rule β were recorded on (TR09; `m04_schema_fixtures.machine_class()`).
#: The OpenBLAS kernel is chosen at load time from the CPU and moves `lstsq`'s last bits, so the
#: bitwise half is judged there only; KKT within the rule is judged everywhere (DECISION
#: PERF-pins-1; RR CI 49769413199: SkylakeX, aarch64 and macOS differ by a few ulps).
PINNED_ON: Final = "x86_64/Haswell"


def test_fast_calls_bitwise_unchanged() -> None:
    """81 of F5's π ≤ S calls (every 10th distinct (2, 2) operand and every (1, 2) one): β
    bitwise the pre-rule β on the machine class they were recorded on (the π ≤ S pass order is
    unchanged; on F5 all 1835 such calls are, RR1b), KKT within the rule everywhere."""
    exact = machine_class() == PINNED_ON
    for operand in _operands("fast"):
        ln_phi = np.array([_hex(row) for row in operand["ln_phi"]])  # type: ignore[attr-defined]
        z, before = _hex(operand["z"]), _hex(operand["beta"])  # type: ignore[arg-type]
        beta = mp._rachford_rice(ln_phi, z)
        if exact:
            assert beta.tobytes() == before.tobytes(), (beta, before)
        assert _kkt_units(ln_phi, z, beta) <= RULE


def test_newly_reached_operands_within_the_rule() -> None:
    """The operands F5 reaches only under the rule, on either backend: KKT within the rule."""
    reached = _operands("reached")
    assert {o["backend"] for o in reached} == {"python", "native"}
    for operand in reached:
        ln_phi = np.array([_hex(row) for row in operand["ln_phi"]])  # type: ignore[attr-defined]
        z = _hex(operand["z"])  # type: ignore[arg-type]
        assert _kkt_units(ln_phi, z, mp._rachford_rice(ln_phi, z)) <= RULE


def _near() -> list[tuple[str, Array, Array]]:
    operands = json.loads(NEAR.read_text())["operands"]
    return [
        (o["source"], np.array([_hex(row) for row in o["ln_phi"]]), _hex(o["z"])) for o in operands
    ]


NEAR_OPERANDS: Final = _near()


@pytest.mark.parametrize("case", range(len(NEAR_OPERANDS)))
def test_near_duplicate_pi_above_s_converges(case: int) -> None:
    """Review finding 1 (must-fix, codex RR-REV-1): π > S operands with two ln φ rows δ apart
    (δ = 1e-3, 1e-7, 1e-13 on (3, 2), 1e-7 on (4, 2)) that the clipped flat-first pass refused at
    52422b51 (500 passes, `source`): no refusal, β ≥ 0, KKT within codex's gate at 40 digits."""
    _, ln_phi, z = NEAR_OPERANDS[case]
    beta = mp._rachford_rice(ln_phi, z)
    assert np.all(beta >= 0.0), beta
    assert _kkt_units(ln_phi, z, beta) <= GATE


def test_near_duplicate_operands_cover_the_cases() -> None:
    """The fixture holds each δ on (3, 2), a (4, 2) operand (π − S = 2) and the review's trace."""
    sources = [source for source, _, _ in NEAR_OPERANDS]
    for delta in ("delta 0.001 ", "delta 1e-07 ", "delta 1e-13 "):
        assert any(source.startswith(f"shape (3, 2) {delta}") for source in sources), delta
    assert any(ln_phi.shape == (4, 2) for _, ln_phi, _ in NEAR_OPERANDS)
    assert any(source.startswith("RR review finding 1 trace") for source in sources)


def test_review_trace_reaches_the_vertex() -> None:
    """The review's hex trace (500 passes, residual 0.33331692 at 52422b51; codex reproduced it
    and obtained (0, 1, 0) with the ruled change): the vertex (0, Σz, 0) within the rule."""
    [(_, ln_phi, z)] = [o for o in NEAR_OPERANDS if o[0].startswith("RR review finding 1 trace")]
    beta = mp._rachford_rice(ln_phi, z)
    assert beta[0] == 0.0 and beta[2] == 0.0, beta
    assert abs(beta[1] - float(z.sum())) <= 1e-13 * float(z.sum()), beta
    assert _kkt_units(ln_phi, z, beta) <= RULE


# -- the pass order near lstsq's rank cutoff (RR1-Q a) -------------------------------------------


def _cutoff_state(
    ratio: float,
) -> tuple[Array, Array, Array, Array, NDArray[np.intp], float]:
    """A two-slot pass state whose Jacobi-scaled Hessian is exactly [[1, c], [c, 1]], singular
    value ratio (1 − c)/(1 + c) = `ratio` (lstsq's cutoff: 1e-14), g with a range component
    1e-3 along (1, 1) and a null component 1e-6 along (1, −1), both far above τ r."""
    c = (1.0 - ratio) / (1.0 + ratio)
    h = np.array([[1.0, c], [c, 1.0]])
    beta = np.array([0.5, 0.5])
    g = np.array([1e-3 + 1e-6, 1e-3 - 1e-6])
    return beta, g, 1.0 - g, h, np.array([0, 1]), 2.0 * (2 + 1) * EPS


@pytest.mark.parametrize("flat_first", [False, True])
def test_rank_full_above_the_cutoff(flat_first: bool) -> None:
    """Ratio 4e-14 (4× above rcond): lstsq keeps rank 2, the Newton step (N), with or without
    flat-first."""
    beta, g, r, h, free, tau = _cutoff_state(4e-14)
    assert rr._rr_newton(h, np.diag(h), g, free)[1] == 2
    direction = rr._rr_direction(beta, g, r, h, free, tau, flat_first=flat_first)
    assert direction is not None
    step, flat = direction
    assert flat is False
    assert float(g @ step) < 0.0


def test_rank_truncated_below_the_cutoff() -> None:
    """Ratio 2.5e-15 (4× below rcond): lstsq returns rank 1. With flat-first (π > S) the flat
    pass is taken, −ρ/d along the null direction; without it (π ≤ S) the order is unchanged and
    the pass is (N)."""
    beta, g, r, h, free, tau = _cutoff_state(2.5e-15)
    assert rr._rr_newton(h, np.diag(h), g, free)[1] == 1
    first = rr._rr_direction(beta, g, r, h, free, tau, flat_first=True)
    assert first is not None
    step, flat = first
    assert flat is True
    assert step == pytest.approx([-1e-6, 1e-6], rel=1e-6)
    unchanged = rr._rr_direction(beta, g, r, h, free, tau)
    assert unchanged is not None
    assert unchanged[1] is False
    assert unchanged[0] == pytest.approx([-5e-4, -5e-4], rel=1e-6)


def test_flat_first_falls_through_where_it_would_clip() -> None:
    """Review finding 3 (codex RR-REV-1): lstsq truncated (rank 1 of 2) and ρ exceeds τ r, but
    −ρ/d points out at the zero β_1, so flat-first is not taken (52422b51 took the clipped
    (1e-6, 0), a descent off h's null space); the original order gives (N), the Newton step."""
    beta, g, r, h, free, tau = _cutoff_state(2.5e-15)
    beta = np.array([0.5, 0.0])
    g = np.array([-1e-3 - 1e-6, -1e-3 + 1e-6])  # g_1 < 0: slot 1 free; its Newton component ≥ 0
    r = 1.0 - g
    newton, rank = rr._rr_newton(h, np.diag(h), g, free)
    assert rank == 1 and newton[1] > 0.0  # not held
    rho = g + h @ newton
    assert np.all(np.abs(rho) > tau * r)  # the flat-first gate fires
    clipped = np.where((beta == 0.0) & (-rho < 0.0), 0.0, -rho)
    assert -rho[1] < 0.0 and float(g @ clipped) < 0.0  # what 52422b51 took
    direction = rr._rr_direction(beta, g, r, h, free, tau, flat_first=True)
    assert direction is not None
    step, flat = direction
    assert flat is False
    assert step.tobytes() == newton.tobytes()
    assert direction[0].tobytes() == rr._rr_direction(beta, g, r, h, free, tau)[0].tobytes()  # type: ignore[index]


def test_flat_first_gate_uses_the_post_hold_rank() -> None:
    """Review finding 3: F = {0, 1, 2} with h_FF of rank 2 (slot 2's column the sum of the
    others) and the Newton component of the zero slot 2 pointing out: held, and the post-hold
    block (cutoff ratio 4e-14, above rcond) has full rank 2 = |on|. ρ exceeds τ r by rounding
    (cond 2.5e13) and −ρ/d needs no clipping, so only the rank decides: flat-first is not taken
    (a pre-hold rank, 2 < 3, would take it where −ρ/d is a descent, as on OpenBLAS), (N)."""
    c = (1.0 - 4e-14) / (1.0 + 4e-14)
    block = np.array([[1.0, c], [c, 1.0]])
    h = np.zeros((3, 3))
    h[:2, :2] = block
    h[:2, 2] = h[2, :2] = block @ np.ones(2)
    h[2, 2] = float(np.ones(2) @ block @ np.ones(2))
    beta = np.array([0.5, 0.5, 0.0])
    g = np.array([1e-3 - 2e-6, 1e-3 + 2e-6, -1e-9])
    r = 1.0 - g
    free, on = np.array([0, 1, 2]), np.array([0, 1])
    tau = 2.0 * (3 + 1) * EPS
    d = np.diag(h)
    pre, pre_rank = rr._rr_newton(h, d, g, free)
    assert pre_rank == 2 and pre[2] < 0.0  # rank below |F|; slot 2 is held
    post, post_rank = rr._rr_newton(h, d, g, on)
    assert post_rank == 2
    rho = g[on] + h[np.ix_(on, on)] @ post[on]
    assert np.any(np.abs(rho) > tau * r[on])
    direction = rr._rr_direction(beta, g, r, h, free, tau, flat_first=True)
    assert direction is not None
    step, flat = direction
    assert flat is False
    assert step.tobytes() == post.tobytes()


# -- a nonunique minimiser, duplicates, ties (codex RR-1 Q2: compare E, g and KKT) --------------


@pytest.mark.parametrize("perm", list(itertools.permutations(range(3))))
def test_nonunique_minimiser(perm: tuple[int, ...]) -> None:
    """Rows (A, A, B) on two components: π > S with a segment of minimisers (any split of
    the duplicate's 0.4). Every slot order: E within 1e-14 relative of the two-slot solution's,
    the duplicates' total within 1e-14 of it, KKT within the rule."""
    z = _feed((0.4, 0.6))
    two = mp._rachford_rice(np.array([A, B]), z)
    e_two = two @ _a(np.array([A, B]))
    ln_phi = np.array([A, A, B])[list(perm)]
    beta = mp._rachford_rice(ln_phi, z)
    e = beta @ _a(ln_phi)
    assert np.max(np.abs(e - e_two) / e_two) <= 1e-14, (beta, two)
    duplicates = [k for k in range(3) if perm[k] < 2]
    assert abs(float(beta[duplicates].sum()) - two[0]) <= 1e-14, beta
    assert _kkt_units(ln_phi, z, beta) <= RULE


# -- either side of β = 0 and of the removal threshold ------------------------------------------


@pytest.mark.parametrize("small", [1e-14, 0.5e-12, 2e-12])
def test_small_slot_either_side_of_the_removal_threshold(small: float) -> None:
    """β = (1, small) by construction (two slots, 50-digit reference): β_B positive, within
    1e-2 relative of the reference (its conditioning is ε Σz / β_B), on the reference's side
    of τ_β Σz, KKT within the rule."""
    z = _feed((1.0, small))
    reference = _reference((A, B), (float(z[0]), float(z[1])))
    beta = mp._rachford_rice(np.array([A, B]), z)
    assert beta[1] > 0.0
    assert abs(beta[1] - reference[1]) <= 1e-2 * reference[1], (beta, reference)
    threshold = mp.TAU_BETA * float(z.sum())
    assert (beta[1] <= threshold) == (reference[1] <= threshold)
    assert _kkt_units(np.array([A, B]), z, beta) <= RULE


@pytest.mark.parametrize("gap", [1e-10, 1e-13])
def test_vertex_with_positive_gradient(gap: float) -> None:
    """β = (Σz, 0) with g_B = gap > 0 (the other side of β = 0): β_B exactly 0, β_A within
    1e-15 relative of Σz, KKT within the rule."""
    z = _feed((1.0, 0.0), gap)
    beta = mp._rachford_rice(np.array([A, B]), z)
    assert beta[1] == 0.0
    assert abs(beta[0] - float(z.sum())) <= 1e-15 * float(z.sum())
    assert _kkt_units(np.array([A, B]), z, beta) <= RULE


# -- the callers: a refusal is a failed substitution (RR1-Q b) -----------------------------------


def _decanter() -> tuple[object, list[mp.Slot], Array, float, float]:
    """The decanter drum's face (`cubic` PR on W, H) and a two-slot TP solution at 300 K."""
    pr = _pr(PR_W_H)
    feed = VALUES["PR_DECANTER"]["feed"]
    z = np.array([float(feed["n_W"]), float(feed["n_H"])])
    found = mp.flash_face(pr, tuple(z), "TP", 101325.0, 300.0, pr.molar_masses, keys=PR_KEYS)
    return pr, list(found.slots), z, 101325.0, 300.0


def _refuse(*args: object, **kwargs: object) -> None:
    raise mp._RRNotConvergedError("forced", 0.5)


def test_refusal_at_the_initial_substitution(monkeypatch: pytest.MonkeyPatch) -> None:
    """A refused RR in the initial successive substitution: a FlashError naming it, its reason
    and residual; no removal recorded."""
    face, slots, z, p, t = _decanter()
    monkeypatch.setattr(mp, "_rachford_rice", _refuse)
    removals: list[tuple[str, float]] = []
    with pytest.raises(FlashError, match=r"successive substitution: Rachford-Rice forced, KKT "):
        mp.solve_set(face, slots, z, p, t, "TP", successive=1, removals=removals)  # type: ignore[arg-type]
    assert removals == []


def test_refusal_at_the_fallback_substitution(monkeypatch: pytest.MonkeyPatch) -> None:
    """A refused RR in the fallback substitution after a Newton without descent: a FlashError
    naming it; no removal recorded."""
    face, slots, z, p, t = _decanter()

    def no_descent(face: object, slots: list[mp.Slot], *args: object, **kwargs: object) -> None:
        raise mp._NotDescentError(list(slots))

    monkeypatch.setattr(mp, "_newton", no_descent)
    monkeypatch.setattr(mp, "_rachford_rice", _refuse)
    removals: list[tuple[str, float]] = []
    with pytest.raises(FlashError, match=r"fallback substitution: Rachford-Rice forced, KKT "):
        mp.solve_set(face, slots, z, p, t, "TP", removals=removals)  # type: ignore[arg-type]
    assert removals == []


# -- the face around T3 ---------------------------------------------------------------------------


def test_tp_one_ulp_around_t3() -> None:
    """TP on the decanter feed at T3 and ±1 ulp: two FLUID slots on every side (a binary's
    three-phase T is a point; one ulp is below the flash's resolution), the same split to 1e-12,
    balances to 1e-15 relative, stability pass."""
    pr = _pr(PR_W_H)
    feed = VALUES["PR_DECANTER"]["feed"]
    z = (float(feed["n_W"]), float(feed["n_H"]))
    t3 = float(VALUES["PR_VLLE"]["T3"])
    splits = []
    for t in (math.nextafter(t3, 0.0), t3, math.nextafter(t3, math.inf)):
        found = mp.flash_face(pr, z, "TP", 101325.0, t, pr.molar_masses, keys=PR_KEYS)
        assert [s.phase.render() for s in found.slots] == ["FLUID", "FLUID.2"]
        total = np.sum([s.n for s in found.slots], axis=0)
        assert np.max(np.abs(total - z) / np.array(z)) <= 1e-15
        assert found.stability.result == "pass"
        splits.append(sum(found.slots[0].n))
    assert max(splits) - min(splits) <= 1e-12 * sum(z)


def test_ph_drum_reaches_pi_above_s_and_every_call_converges(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The F5 drum's PH flash (the case that reaches π > S): three FLUID slots at T3 (1e-8),
    and every π > S call of the flash returns within the rule; no call is refused (a refusal
    raises into `solve_set`'s FlashError handling and can be swallowed, review finding 4)."""
    original = mp._rachford_rice
    wide: list[tuple[Array, Array, Array]] = []
    refused: list[str] = []

    def recorded(ln_phi: Array, z: Array) -> Array:
        try:
            beta = original(ln_phi, z)
        except mp._RRNotConvergedError as failed:
            refused.append(str(failed))
            raise
        if ln_phi.shape[0] > ln_phi.shape[1]:
            wide.append((ln_phi.copy(), z.copy(), beta.copy()))
        return beta

    monkeypatch.setattr(mp, "_rachford_rice", recorded)
    pr = _pr(PR_W_H)
    feed = VALUES["PR_DECANTER"]["feed"]
    n = (float(feed["n_W"]), float(feed["n_H"]))
    mass = sum(a * m for a, m in zip(n, pr.molar_masses, strict=True))
    h = float(VALUES["PR_DECANTER"]["drum"]["h_mass"]) * mass
    found = mp.flash_face(
        pr, n, "PH", 101325.0, h, pr.molar_masses, t_box=(250.0, 450.0), keys=PR_KEYS
    )
    assert [s.phase.render() for s in found.slots] == ["FLUID", "FLUID.2", "FLUID.3"]
    t3 = float(VALUES["PR_VLLE"]["T3"])
    assert abs(found.temperature - t3) <= 1e-8 * t3
    assert wide, "the drum's PH flash no longer reaches π > S"
    assert refused == []
    for ln_phi, z, beta in wide:
        assert _kkt_units(ln_phi, z, beta) <= RULE
