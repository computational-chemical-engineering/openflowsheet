"""Falsifiers and values of `docs/derivations/F7-rulings.md` (SQ-F7-3, SQ-F7-4, SQ-F7-6).

Three independent parts, in double precision: (A) the controller law, (B) the rule for a watch
function that is zero at the start of a segment, (C) the drum's outlet laws on two fluids: TX-9's
synthetic mixture, judged by `tx_reference.json`, and water (CoolProp, IAPWS-95), which solves the
example of `docs/design/F7-refresh.md` section 3.7. Nothing here calls OpenFlowsheet code, and
the drum's rows are written from the two documents, not imported from `tx_cases.py`.

The script refuses to emit when a claim fails; the claims are listed in the JSON. Measured values
are rounded to the digits that are stable on one platform; counts are exact.

    python3 docs/derivations/scripts/f7_rulings.py          # write f7_rulings.json (about 1 min)
    python3 docs/derivations/scripts/f7_rulings.py --check  # recompute, compare bytes
"""

from __future__ import annotations

import json
import math
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import CoolProp
import numpy as np
from CoolProp.CoolProp import AbstractState
from scipy.integrate import solve_ivp
from scipy.optimize import brentq

HERE = Path(__file__).resolve().parent
OUT = HERE / "f7_rulings.json"
REF = json.loads((HERE / "tx_reference.json").read_text(encoding="utf-8"))["cases"]
CLAIMS: list[str] = []
Vec = np.ndarray


def claim(ok: bool, text: str) -> None:
    if not ok:
        raise SystemExit(f"f7_rulings: claim failed: {text}")
    CLAIMS.append(text)


def sig(x: float, digits: int = 6) -> float:
    return float(f"{x:.{digits}g}")


# A. the controller law ---------------------------------------------------------------------------


def registered_states() -> dict[str, dict[str, Any]]:
    """The law at hand-computed states: limits 0.1 and 0.9, gain 1.5, pv_span 2, bias 0.4,
    tau_i 40 s, r = 4 s; |K| = 1.5 x 0.8 / 2 = 0.6. Expected values are the fractions below."""
    third = 1 / 3
    table = {  # id: (sigma, sp, pv, tau_t), (u, regime, out, dr/dt)
        "S1": ((1, 1.0, 0.8, 10.0), (0.58, "tracking", 0.58, 0.2)),
        "S2": ((1, 1.0, 0.2, 10.0), (0.94, "saturated_high", 0.9, 1.6 * third)),
        "S3": ((1, 1.0, 1.6, 10.0), (0.1, "tracking", 0.1, -0.6)),
        "S4": ((1, 1.0, 2.0, 10.0), (-0.14, "saturated_low", 0.1, 0.6)),
        "S5": ((-1, 1.0, 0.2, 10.0), (-0.14, "saturated_low", 0.1, -0.8)),
        "S6": ((1, 1.0, 0.2, 40.0), (0.94, "saturated_high", 0.9, 2.2 * third)),
        "S7": ((1, 0.0, 0.2, 10.0), (0.34, "tracking", 0.34, -0.2)),
        "S8": ((1, -0.6, 0.2, 10.0), (-0.02, "saturated_low", 0.1, 0.0)),
    }
    out = {}
    for sid, ((sigma, sp, pv, tau_t), want) in table.items():
        k = sigma * 1.5 * (0.9 - 0.1) / 2.0
        e = sp - pv
        u = 0.4 + k * (e + 4.0 / 40.0)
        name = "tracking"
        if u > 0.9 + 1e-15:
            name = "saturated_high"
        elif u < 0.1 - 1e-15:
            name = "saturated_low"
        limit = {"tracking": u, "saturated_high": 0.9, "saturated_low": 0.1}[name]
        got = (u, name, limit, e + 40.0 / tau_t * (limit - u) / k)
        # S3 lies one rounding below the limit, hence the 1e-15: a strict test gives `saturated_low`
        if sid == "S3":
            claim(8e-17 < 0.1 - u < 9e-17, "A0 S3: u in double precision is 8.3e-17 below 0.1")
        same = name == want[1] and all(abs(got[i] - want[i]) < 1e-15 for i in (0, 2, 3))
        claim(same, f"A0 {sid}: u, regime, out and dr/dt equal the hand-computed values")
        keys = ("unclamped", "regime", "out", "dr_dt")
        out[sid] = {"sigma": sigma, "sp": sp, "pv": pv, "tau_t": tau_t}
        out[sid] |= dict(
            zip(keys, (w if isinstance(w, str) else sig(w, 15) for w in want), strict=True)
        )
    return out


def controller() -> dict[str, Any]:
    rng = np.random.default_rng(20261222)
    n = 200_000
    sigma = rng.choice([-1.0, 1.0], n)
    lo = rng.uniform(-1, 0.5, n)
    hi = lo + 10 ** rng.uniform(-2, 1, n)
    k = sigma * 10 ** rng.uniform(-1, 1.5, n) * (hi - lo)
    ti, tt = 10 ** rng.uniform(0, 3, n), 10 ** rng.uniform(0, 3, n)
    b, e = rng.uniform(lo, hi), rng.uniform(-1, 1, n)
    r = ti * rng.uniform(-3, 3, n) * (hi - lo) / abs(k)
    u = b + k * (e + r / ti)
    regimes = (u > hi).astype(int) + (u < lo) + ((u >= lo) & (u <= hi))
    claim(bool(np.all(regimes == 1)), "A1: 200000 random states have exactly one regime each")

    # at u = hi: rates of u in the two regimes, for a random de/dt
    de = rng.uniform(-1, 1, n) / ti
    r_hi = ti * ((hi - b) / k - e)
    u_hi = b + k * (e + r_hi / ti)
    back = e + ti / tt * (hi - u_hi) / k
    track, held, frozen = k * (de + e / ti), k * (de + back / ti), k * de
    gap = float(np.max(abs(track - held) / (abs(track) + abs(k) / ti)))
    claim(gap < 1e-11, "A2: at the limit both regimes give one du/dt (below 1e-11 relative)")
    none = int(np.sum((track > 0) & (frozen < 0)))
    both = int(np.sum((track < 0) & (frozen > 0)))
    claim(none > n // 10 and both > n // 10, "A2: the frozen integral has states with 0 and with 2")

    # rest points on a static plant pv = p0 + p1 out with negative feedback, against Q5.R9
    p1 = sigma * 10 ** rng.uniform(-1, 1, n)
    sp = rng.uniform(-1, 1, n)
    p0 = sp - p1 * rng.uniform(lo - (hi - lo), hi + (hi - lo))
    free = (sp - p0) / p1
    cone = np.clip(free, lo, hi)  # the one solution of sigma e in N(out)
    count, wrong = np.zeros(n, int), np.zeros(n, bool)
    for out, name in ((free, "tracking"), (hi, "high"), (lo, "low")):
        err = sp - p0 - p1 * out
        if name == "tracking":
            err = np.zeros(n)
            ok = (out >= lo) & (out <= hi)
        else:
            rest = ti * ((out - b) / k - err) + tt * err  # dr/dt = 0
            unclamped = b + k * (err + rest / ti)
            ok = unclamped > out if name == "high" else unclamped < out
        count += ok
        wrong |= ok & (abs(out - cone) > 1e-12 * (abs(cone) + 1))
    claim(
        bool(np.all(count == 1) and not np.any(wrong)),
        "A3: 200000 random static plants: one rest point each, and it is Q5.R9's",
    )

    # an algebraic loop pv = a out: number of regimes that close
    ka = rng.uniform(-4, 4, n)
    c = rng.uniform(-1, 2, n)  # u = c - ka out, limits 0 and 1
    inside = c / (1 + ka)
    roots = ((inside > 0) & (inside < 1)).astype(int) + (c - ka > 1) + (c < 0)
    claim(bool(np.all(roots >= 1)), "A4: a regime exists in every algebraic loop")
    claim(bool(np.all(roots[ka > -1] == 1)), "A4: it is the only one when K dpv/dout > -1")
    triple = int(np.sum(roots[ka < -1] == 3))
    claim(set(roots[ka < -1].tolist()) == {1, 3}, "A4: 1 or 3 when K dpv/dout < -1")

    # switches of a step loop on TX-7S
    d = {key: float(w) for key, w in REF["TX-7S"]["data"].items()}

    def switches(back_calc: bool, h: float) -> int:
        m, rr, sat, found = d["m_0"], d["r_0"], False, 0
        for i in range(round(400 / h)):
            t = i * h
            f = d["F_1"] if d["t_a"] <= t < d["t_b"] else d["F_0"]
            err = d["sp"] - m / d["M"]
            v = d["bias"] + d["K_c"] * (err + rr / d["tau_i"])
            if (v > 1) != sat:
                sat, found = v > 1, found + 1
            rate = err + (1 - v) / d["K_c"] if sat and back_calc else 0.0 if sat else err
            m, rr = m + h * (f - d["F_max"] * (1.0 if sat else v)), rr + h * rate
        return found

    table = {
        f"{h:g}": {"frozen": switches(False, h), "back_calculation": switches(True, h)}
        for h in (0.1, 0.01, 0.001)
    }
    claim(
        all(row["back_calculation"] == 2 for row in table.values())
        and table["0.001"]["frozen"] > 50 * table["0.1"]["frozen"] > 100,
        "A5: TX-7S: 2 switches at every step length; the frozen count grows as 1/h",
    )

    # the frozen law's own rest point that Q5.R9 excludes: TX-7's loop at rest with u = 1
    release = 200 * math.log(4 / 3)
    r_rel = -100 / 3 + (-60 + 100 / 3) * math.exp(-release / 200)
    claim(abs(0.5 - 3 * (0.1 + r_rel / 200) - 1) < 1e-14, "A6: closed form of the release time")

    # closed forms of the saturated integral, tau_t = tau_i, against the 40-digit collocation
    g9 = REF["TX-9B"]["grid"]
    miss = max(
        abs(float(g9[t]["r"]) + 62.5 * -math.expm1(-float(t) / 500)) / 100 for t in ("200", "400")
    )
    claim(miss < 1e-15, "A7: TX-9B starts saturated: r = -62.5 (1 - exp(-t/500)) at 200 and 400 s")
    return {
        "registered_states": registered_states(),
        "states": n,
        "relative_gap_of_du_dt_at_limit": sig(gap, 1),
        "frozen_at_limit": {"no_regime": none, "two_regimes": both},
        "algebraic_loop_three_regimes": triple,
        "tx7s_switches_by_step": table,
        "stuck_frozen_controller": {
            "state": "TX-7 loop, F_in = 20 kg/s, pv = 0.4, r = -60 s, out = 1",
            "unclamped": sig(0.5 - 3 * (0.1 - 60 / 200)),
            "release_s_back_calculation": sig(release, 9),
        },
    }


# B. a watch function at the start of a segment ----------------------------------------------------

G = Callable[[float], float | None]  # None: the corrector refuses this step length
SECANT = 12  # trials of the two-sided location before it goes on by bisection
BAND, TAU = 1e-8, 1e-12  # W9 to W21 and the families


def locate(
    g: G, level: float, a: float, b: float, tau: float, secant: int = SECANT
) -> tuple[float, int]:
    """The length at which G + level turns negative, at the negative end of a bracket <= tau, and
    the trials used. G + level counts as >= 0 at a and is < 0 at b."""
    start, last = g(a), g(b)
    assert start is not None and last is not None
    ga: float | None = max(start + level, 0.0)
    gb, side, n = last + level, 0, 0
    while b - a > tau:
        n, c = n + 1, (a + b) / 2
        if n <= secant and ga is not None:
            c = min(max(b - gb * (b - a) / (gb - ga), a + tau / 4), b - tau / 4)
        value = g(c)
        if value is None or value + level >= 0:  # a refused trial counts as not below
            a, ga = c, None if value is None else value + level
            gb, side = gb / 2 if side == 1 else gb, 1
        else:
            b, gb = c, value + level
            ga, side = ga / 2 if side == -1 and ga is not None else ga, -1
    return b, n


class Watch:
    """One function with its state (`armed`, `in_band`, `below`) and the three rules of R2."""

    def __init__(self, value: float, band: float = BAND, tau: float = TAU) -> None:
        self.band, self.tau, self.rearm = band, tau, band
        self.state = "armed" if value > band else "in_band" if value >= -band else "below"

    def group(self, value: float, fired_at: float | None = None) -> bool:
        """Rule 1, a crossing after a group: its new value, and its value at t* if it fired there.
        True: it fires as a further group."""
        if fired_at is not None:
            self.state, self.rearm = "below", self.band + max(0.0, fired_at)
        if value > self.rearm:
            self.state, self.rearm = "armed", self.band
        elif self.state != "below":
            self.state = "in_band"
            return value < -self.band
        return False

    def step(self, g: G, h: float) -> tuple[float | None, int]:
        """Rules 2 and 3, one step [0, h]: the event's instant or None, and the evaluations."""
        last = g(h)
        assert last is not None
        if last > self.rearm:
            self.state, self.rearm = "armed", self.band
        elif self.state != "below" and last >= -self.band:
            self.state = "in_band"
        elif self.state != "below":
            hit, trials = locate(g, 0.0 if self.state == "armed" else self.band, 0.0, h, self.tau)
            at = g(hit)
            assert at is not None
            self.group(at, at)
            return hit, trials + 1
        return None, 1


def first_watch(
    g: Callable[[float], float], h: float, band: float, tau: float, armed: bool
) -> tuple[float | None, str, int]:
    """Rules 2 and 3 as they stood on 2026-12-22, unchanged: the mutation control. (Event instant or
    None, state after, evaluations); 0.0 is the opening of the step."""
    last, calls = g(h), 1
    if last > band:
        return None, "armed", calls
    if last >= -band:
        return None, "in_band", calls
    a, b, ga = 0.0, h, g(0.0)
    if not armed:
        # one probe where a straight line through the opening would be 10 bands below zero
        c, calls = min(max(tau, 10 * band * h / -last), h / 2), calls + 1
        gc = g(c)
        if gc < -band:
            return 0.0, "fired", calls
        if gc > band:
            a, ga = c, gc
        else:
            c = h
            while a == 0.0:
                c, calls = c / 2, calls + 1
                gc = g(c)
                if gc > band:
                    a, ga = c, gc
                elif gc >= -band or c < tau:
                    return 0.0, "fired", calls
                else:
                    b, last = c, gc
    side = 0
    while b - a > tau:
        c = b - last * (b - a) / (last - ga)
        c, calls = min(max(c, a + tau / 4), b - tau / 4), calls + 1
        gc = g(c)
        if gc >= 0:
            a, ga, last, side = c, gc, last / 2 if side == 1 else last, 1
        else:
            b, last, ga, side = c, gc, ga / 2 if side == -1 else ga, -1
    return b, "fired", calls


class FirstText(Watch):
    """The rules of 2026-12-22 (mutation control): every state is read by value."""

    def group(self, value: float, fired_at: float | None = None) -> bool:
        before = self.state
        super().__init__(value, self.band, self.tau)
        return before == "armed" and self.state == "below"

    def step(self, g: Any, h: float) -> tuple[float | None, int]:
        before = self.state
        if before == "below":
            super().__init__(g(h), self.band, self.tau)
            return None, 1
        hit, state, calls = first_watch(g, h, self.band, self.tau, before == "armed")
        self.state = "below" if state == "fired" else state
        return hit, calls


def run_watch(w: Watch, g: G, h: float, end: float) -> tuple[float | None, bool, int]:
    """Steps of length h to `end`: (first event, touched, evaluations)."""
    t, touched, calls = 0.0, False, 0
    while t < end - 1e-12:
        before = w.state
        hit, used = w.step(lambda c, t=t: g(t + c), h)
        calls += used
        if hit is not None:
            return t + hit, touched, calls
        touched |= before == "armed" and w.state == "in_band"
        t += h
    return None, touched, calls


def leaves(g: G, lo: float, hi: float, band: float = BAND) -> float:
    """The exit from the band on (lo, hi), by a root finder that shares nothing with `locate`."""
    return float(brentq(lambda t: g(t) + band, lo, hi, xtol=1e-16, rtol=1e-15))


def one_step_cases() -> dict[str, Any]:
    """W1 to W8 (band 1e-14) and W9 to W15 (band 1e-8). `zero`: the last zero before the exit, or
    the opening; `exit`: where G passes -delta. The first text must miss W9 to W14."""
    cases: list[tuple[str, str, Callable[[float], float], float, float | None, bool]] = [
        ("W1", "t (0.3 - t)", lambda t: t * (0.3 - t), 1, 0.3, False),
        ("W2", "-t", lambda t: -t, 1, 0.0, False),
        ("W3", "t", lambda t: t, 1, None, False),
        ("W4", "t^2 (0.3 - t)", lambda t: t * t * (0.3 - t), 1, 0.3, False),
        ("W5", "t (0.3 - t) - 1e-17", lambda t: t * (0.3 - t) - 1e-17, 1, 0.3, False),
        ("W6", "(t - 0.5)^2", lambda t: (t - 0.5) ** 2, 0.5, None, True),
        ("W7", "(t - 0.5)^2 - 0.01, h = 1", lambda t: (t - 0.5) ** 2 - 0.01, 1, None, True),
        ("W8", "the same, h = 0.25", lambda t: (t - 0.5) ** 2 - 0.01, 0.25, 0.4, True),
    ]
    out: dict[str, Any] = {}
    for cid, text, g, h, want, armed in cases:
        for rules in (Watch, FirstText):
            got, touched, calls = run_watch(rules(1.0 if armed else 0.0, 1e-14), g, h, 1.0)
            ok = got is None if want is None else got is not None and abs(got - want) <= 2e-12
            by = " (first text)" if rules is FirstText else ""
            claim(ok and touched == (cid == "W6"), f"B {cid}: G = {text}: event at {want}{by}")
            if rules is Watch:
                out[cid] = {"G": text, "step": h, "event": want, "touched": touched}
                out[cid]["evaluations"] = calls

    d, slow = BAND, 1e-3
    new: list[tuple[str, str, str, G, float, float]] = [
        ("W9", "W-a", "t (1/16 - t)", lambda t: t * (1 / 16 - t), 1 / 16, 1.0),
        ("W10", "W-a", "t^2 (1/2 - t)", lambda t: t * t * (0.5 - t), 0.5, 1.0),
        ("W11", "W-b", "10 t (t - 0.3) (t - 1 - 1e-8)",
         lambda t: 10 * t * (t - 0.3) * (t - 1 - d), 0.3, 0.6),
        ("W12", "W-e", "0 to t = 0.7, then -(t - 0.7)^2",
         lambda t: -(max(t - 0.7, 0.0) ** 2), 0.7, 1.0),
        ("W13", "W-e", "1e-8 - t^2", lambda t: d - t * t, 1e-4, 1.0),
        ("W14", "W-g", "-t, refused below t = 1e-3",
         lambda t: None if 0 < t < slow else -t, 0.0, 1.0),
    ]  # fmt: skip
    for cid, finding, text, f, zero, hi in new:
        start = f(0.0)
        assert start is not None
        edge = slow if cid == "W14" else leaves(f, zero, hi)
        got, calls = Watch(start).step(f, 1.0)
        claim(got is not None and -1e-15 <= got - edge <= TAU, f"B {cid} ({finding}): G = {text}")
        try:
            first = FirstText(start).step(f, 1.0)[0]
        except TypeError:
            first = None  # the first text has no branch for a refused trial
        miss = first is None or not zero - TAU <= first <= edge + TAU
        claim(miss, f"B {cid}: the first text misses it")
        out[cid] = {"G": text, "finding": finding, "step": 1.0, "zero": zero, "exit": sig(edge, 10)}
        out[cid] |= {"evaluations": calls, "first_text": first}

    def edge_idle(t: float) -> float:
        return -d - max(t - 0.5, 0.0)

    ends = [locate(edge_idle, d, 0.0, 1.0, TAU, n)[1] for n in (SECANT, 200)]
    claim(
        ends[0] <= 52 and ends[1] > 200, "B: idle at the edge of its band: 200 secants do not end"
    )

    def twice(t: float) -> float:  # outside the class: it leaves its band at 0.2 and at 0.7
        return t * (t - 0.2) * (t - 0.4) * (0.7 - t)

    exits = [leaves(twice, 0.2, 0.3), leaves(twice, 0.7, 1.0)]
    got = Watch(0.0).step(twice, 1.0)[0]
    found = [i for i, e in enumerate(exits) if got is not None and 0 <= got - e <= TAU]
    claim(len(found) == 1, "B W15: outside the class the event is still at an exit from the band")
    out["W15"] = {
        "G": "t (t - 0.2) (t - 0.4) (0.7 - t)",
        "finding": "outside the class",
        "step": 1.0,
        "exits": [sig(e, 10) for e in exits],
        "found": found[0],
    }
    return out


def state_cases() -> dict[str, Any]:
    """W16 to W21: what a state remembers. Each entry is (this ruling, the first text)."""
    out: dict[str, Any] = {}

    def record(cid: str, finding: str, text: str, run: Callable[[Any], Any], want: Any,
               differs: bool = True) -> None:  # fmt: skip
        got, first = run(Watch), run(FirstText)
        claim(got == want, f"B {cid} ({finding}): {text}: {want}")
        claim((first != want) == differs, f"B {cid}: the first text gives {first}")
        out[cid] = {"finding": finding, "case": text, "expected": want, "first_text": first}

    def peak(rules: Any, h: float) -> float | None:
        def g(t: float) -> float:
            return -0.5 + 4 * t * (1 - t)

        got = run_watch(rules(g(0.0)), g, h, 1.0)[0]
        return None if got is None else sig(got, 9)

    record("W16a", "W-d", "-0.5 + 4 t (1 - t), born below, h = 1", lambda r: peak(r, 1.0),
           None, False)  # fmt: skip
    record("W16b", "W-d", "the same, h = 0.25", lambda r: peak(r, 0.25),
           sig(0.5 + math.sqrt(0.125), 9), False)  # fmt: skip
    record("W17a", "W-c", "G = 0 at the opening, a group moves it to -0.4: it fires",
           lambda r: r(0.0).group(-0.4), True)  # fmt: skip

    def fired_then_moved(rules: Any) -> bool:
        w = rules(1.0)
        w.step(lambda t: 0.5 - t, 1.0)
        return w.group(-0.4)

    record("W17b", "W-c", "G = 0.5 - t fired in the step, then a group moves it to -0.4",
           fired_then_moved, False, False)  # fmt: skip

    def hump(rules: Any) -> float | None:
        def g(t: float) -> float:
            return -((t - 0.5) ** 2) - BAND / 2

        return run_watch(rules(g(0.0)), g, 0.25, 1.5)[0]

    record("W18a", "W-f", "-(t - 0.5)^2 - 5e-9, born below, h = 0.25", hump, None)

    def twin(rules: Any) -> float | None:
        w = rules(-0.4)
        w.group(1e-14)  # the action turns g round at t*: the falling twin of a `both` crossing
        return w.step(lambda t: 1e-14 - t, 1.0)[0]

    record("W18b", "W-f", "below at -0.4, a group puts it at 1e-14, then G = 1e-14 - t", twin, None)

    def fired(rules: Any, value: float, after: float, slope: float, band: float) -> float | None:
        w = rules(1.0, band)
        w.group(value, value)  # it fires at t* with this value
        w.group(after)
        got = w.step(lambda t: after - slope * t, 1.0)[0]
        return None if got is None else sig(got, 6)

    record("W19", "T-1", "fired at G = -1e-14, then G = -1e-14 - t",
           lambda r: fired(r, -1e-14, -1e-14, 1, BAND), None)  # fmt: skip
    record("W20a", "W-h", "fired in a group at 5e-14, delta = 1e-14, then G = 5e-14 - t",
           lambda r: fired(r, 5e-14, 5e-14, 1, 1e-14), None)  # fmt: skip
    record("W20b", "W-h", "the same, but the action raises it to 1, then G = 1 - 2 t",
           lambda r: fired(r, 5e-14, 1.0, 2, 1e-14), 0.5, False)  # fmt: skip

    # a condition past its band whose new set could not be opened counts as in its band again
    fires, w = 0, Watch(-1.1 * BAND)
    for _ in range(5):
        w.state = "in_band"
        hit = w.step(lambda t: -1.1 * BAND - t, 1.0)[0]
        fires += hit is not None and hit <= w.tau
    claim(fires == 5, "B W21 (W-g): it fires at every opening, so the slide guard ends the run")
    out["W21"] = {"finding": "W-g",
                  "case": "a condition at -1.1 delta, its new set refused, then -1.1 delta - t",
                  "firings_in_5_steps": fires}  # fmt: skip
    return out


def families() -> dict[str, Any]:
    """Random functions that leave their band for good, 4000 draws each, band 1e-8, step 1. The
    first four families are those of `docs/reviews/F7-rulings-check.md` (its seed and its measure
    of a wrong instant); every root is known in closed form, every exit from `leaves`."""
    rng = np.random.default_rng(8)

    def parabola(dyadic: bool) -> tuple[G, float, float, float]:
        r = 10 ** rng.uniform(-4, -0.35)
        r = 2.0 ** -rng.integers(1, 14) if dyadic else r
        return lambda t: t * (r - t), r, 1.0, r * r / 4

    def flat() -> tuple[G, float, float, float]:
        rng.uniform(-4, -0.35)
        r = 2.0 ** -rng.integers(1, 8)
        return lambda t: t * t * (r - t), r, 1.0, 4 * r**3 / 27

    def returning(dyadic: bool) -> tuple[G, float, float, float]:
        rng.uniform(-4, -0.35)
        b = 1 + BAND * 10 ** rng.uniform(-0.5, 1.5)
        r = rng.uniform(0.05, 0.45)
        r = 2.0 ** -rng.integers(2, 11) if dyadic else r

        def g(t: float) -> float:
            return 10 * t * (t - r) * (t - b)

        turn = math.sqrt((1 + r) ** 2 - 3 * r)
        return g, r, (1 + r + turn) / 3, g((1 + r - turn) / 3)

    def idle() -> tuple[G, float, float, float]:
        s, p, r = 10 ** rng.uniform(-3, 3), rng.integers(1, 4), rng.uniform(0, 0.9)
        return lambda t: -s * max(t - r, 0.0) ** p, r, 1.0, 1.0

    def bent() -> tuple[G, float, float, float]:
        s, k = 10 ** rng.uniform(-3, 3), 10 ** rng.uniform(-2, 2)
        return lambda t: -s * (t + k * t * t), 0.0, 1.0, 1.0

    kinds: dict[str, Callable[[], tuple[G, float, float, float]]] = {
        "parabola": lambda: parabola(False),
        "parabola, root 2^-k": lambda: parabola(True),
        "flat start, root 2^-k": flat,
        "ends within 320 delta of zero": lambda: returning(False),
        "the same, root 2^-k": lambda: returning(True),
        "idle in the band, then falls": idle,
        "falls at once": bent,
    }
    out: dict[str, Any] = {}
    for name, draw in kinds.items():
        n, wrong, first, most, total = 0, 0, 0, 0, 0
        for _ in range(4000):
            g, zero, hi, rise = draw()
            end = g(1.0)
            assert end is not None
            if rise < 10 * BAND or end >= -BAND:
                continue
            n, edge = n + 1, leaves(g, zero, hi)
            got, calls = Watch(0.0).step(g, 1.0)
            wrong += got is None or not -1e-14 <= got - edge <= 1.01 * TAU
            old = FirstText(0.0).step(g, 1.0)[0]
            first += old is None or abs(old - zero) > 1e-3 * zero + 1e-9 + (edge - zero)
            most, total = max(most, calls), total + calls
        claim(wrong == 0, f"B: {n} functions, {name}: each event at the exit from the band")
        claim(most <= 1 + SECANT + 40, f"B: {name}: at most 12 + 40 trials (tau = h/1e12)")
        out[name] = {"functions": n, "wrong": int(wrong), "wrong_by_first_text": int(first),
                     "evaluations": {"mean": sig(total / n, 3), "most": most}}  # fmt: skip
    return out


def watching() -> dict[str, Any]:
    out = one_step_cases()
    # random cubics k t (t - a)(t - b): zero at 0, one sign change at most on (0, 1)
    rng = np.random.default_rng(3)
    tally = {"rises_then_crosses": 0, "falls_at_once": 0, "never": 0}
    most, literal_missed, literal_spurious = 0, 0, 0
    for _ in range(20_000):
        a, b = rng.uniform(1e-3, 0.95), rng.choice([-1, 1]) * rng.uniform(1.05, 4)
        amp = rng.choice([-1, 1]) * 10 ** rng.uniform(-3, 3)
        kind = rng.integers(3)
        if kind:  # move the inner root out of the step
            a = rng.choice([-1, 1]) * rng.uniform(1.05, 4)

        def g(t: float, a: float = a, b: float = b, amp: float = amp) -> float:
            return amp * t * (t - a) * (t - b)

        start = amp * a * b  # dG/dt at 0
        if not kind and start < 0:  # falls and returns inside the step: an unseen excursion
            continue
        want = a if not kind else 0.0 if start < 0 else None
        got, calls = Watch(0.0, 1e-14).step(g, 1.0)
        name = "never" if want is None else "falls_at_once" if want == 0 else "rises_then_crosses"
        tally[name] += 1
        most = max(most, calls)
        late = 0.0 if want is None else 1e-14 / abs(start if want == 0 else amp * a * (a - b))
        same = got is None if want is None else got is not None and 0 <= got - want <= late + 1e-11
        claim(same, "B: the random cubics") if not same else None
        # Q1.R10 read literally: a zero start is masked, then a crossing needs a sign change
        literal_missed += want is not None and not g(0.0) > 0 > g(1.0)
        # the same with the start value one rounding error below zero: inadmissible at once
        literal_spurious += want != 0.0 and g(0.0) - 1e-17 < 0
    judged = sum(tally.values())  # the others return inside the step and are not claimed
    claim(
        judged > 16_000,
        f"B: {judged} random cubics, zero at the start: late by at most delta/|dG/dt| + 1e-11",
    )
    claim(
        literal_spurious == tally["rises_then_crosses"] + tally["never"],
        "B: one rounding below zero, Q1.R10 read literally fires on every cubic that does not fall",
    )
    return {
        "settings": {
            "W1 to W8, random": {"delta": 1e-14, "tau_loc": 1e-12},
            "W9 to W21, families (W20: delta 1e-14)": {"delta": BAND, "tau_loc": TAU},
            "secant_trials": SECANT,
        },
        "registered": out,
        "states": state_cases(),
        "families": families(),
        "random": tally,
        "most_evaluations_in_a_step": most,
        "literal_rule": {
            "missed_when_exactly_zero": int(literal_missed),
            "spurious_when_one_rounding_below_zero": int(literal_spurious),
        },
    }


# C. the drum -------------------------------------------------------------------------------------

RG = 8.31446261815324


class Mixture:
    """TX-registration 3.4: two components, compressible liquid. (T, P, psi) from (N, U)."""

    lat, boil = np.array([25000.0, 30000.0]), np.array([320.0, 360.0])
    vol, z_feed, z_guess = 1.0, np.array([0.5, 0.5]), np.array([320.0, 1.5e5, 0.0])

    def __init__(self) -> None:
        self.h_feed = 100 * 20.0 + self.poynting(1.5e5)

    @staticmethod
    def poynting(p: float) -> float:
        return 1e-4 * ((p - 1e5) - 1e-9 * (p - 1e5) ** 2 / 2)

    def k(self, temp: float, p: float) -> Vec:
        return (
            1e5
            / p
            * np.exp(self.lat / RG * (1 / self.boil - 1 / temp) + self.poynting(p) / (RG * temp))
        )

    def parts(self, held: Vec, w: Vec, vapour: bool) -> dict[str, Any]:
        temp, p, psi = w
        n = held[0] + held[1]
        k = self.k(temp, p)
        x = held[:2] / n / (1 + psi * (k - 1))
        y = k * x
        v_l, v_v = 1e-4 * (1 - 1e-9 * (p - 1e5)), RG * temp / p
        h_l = 100 * (temp - 300) + self.poynting(p)
        h_v = 100 * (temp - 300) + float(y @ self.lat)
        vols = n * (1 - psi) * v_l, n * psi * v_v
        res = [
            sum(vols) / self.vol - 1,
            (n * ((1 - psi) * h_l + psi * h_v) - p * self.vol - held[2]) / 1e8,
            float(np.sum(y - x)) if vapour else psi,
        ]
        return {"T": temp, "P": p, "psi": psi, "x": x, "y": y, "h_l": h_l, "h_v": h_v,
                "V_L": vols[0], "V_V": vols[1], "res": np.array(res)}  # fmt: skip

    def state(self, held: Vec, vapour: bool) -> dict[str, Any]:
        w, scale = self.z_guess.copy(), np.array([100.0, 1e5, 3e-3])
        for _ in range(60):
            q = self.parts(held, w, vapour)
            jac = np.empty((3, 3))
            for j in range(3):
                e = np.zeros(3)
                e[j] = 1e-6 * scale[j]
                up = self.parts(held, w + e, vapour)["res"]
                jac[:, j] = (up - self.parts(held, w - e, vapour)["res"]) / 2e-6
            dw = np.linalg.solve(jac, -q["res"])
            w = w + dw * scale
            if np.max(abs(dw)) < 1e-12:
                self.z_guess = w
                return self.parts(held, w, vapour)
        raise SystemExit("f7_rulings: the mixture's state did not converge")

    def incipient(self, held: Vec, q: dict[str, Any]) -> float:
        return float(held[:2] @ self.k(q["T"], q["P"])) / (held[0] + held[1]) - 1


class Water:
    """Pure water in two phases, saturation from CoolProp (IAPWS-95). (P, x) from (N, U)."""

    vol, z_feed = 2.0, np.array([1.0])

    def __init__(self) -> None:
        self.eos, self.guess = AbstractState("HEOS", "Water"), 1e6
        self.eos.update(CoolProp.PT_INPUTS, 2e6, 420.0)
        self.h_feed = self.eos.hmolar()

    def sat(self, p: float) -> tuple[float, ...]:
        out: list[float] = []
        for quality in (0.0, 1.0):
            self.eos.update(CoolProp.PQ_INPUTS, p, quality)
            out += [1 / self.eos.rhomolar(), self.eos.hmolar()]
        return (*out, self.eos.T())

    def at(self, n: float, p: float) -> tuple[float, tuple[float, ...]]:
        """(U, saturation) of n mol filling the drum at P."""
        s = self.sat(p)
        x = (self.vol / n - s[0]) / (s[2] - s[0])
        return n * (s[1] + x * (s[3] - s[1])) - p * self.vol, (x, *s)

    def state(self, held: Vec, vapour: bool) -> dict[str, Any]:
        n, p = held[0], self.guess
        for _ in range(60):
            f = self.at(n, p)[0] - held[-1]
            slope = (self.at(n, p + 10)[0] - self.at(n, p - 10)[0]) / 20
            p -= f / slope
            if abs(f / slope) < 1e-6:
                break
        self.guess = p
        x, v_l, h_l, v_v, h_v, temp = self.at(n, p)[1]
        one = np.array([1.0])
        return {"T": temp, "P": p, "psi": x, "x": one, "y": one, "h_l": h_l, "h_v": h_v,
                "V_L": n * (1 - x) * v_l, "V_V": n * x * v_v}  # fmt: skip


class Drum:
    """Section R3 of the ruling: held = (N_i, U), then r. Outlets: law, capacity, opening."""

    def __init__(self, fluid: Any, vapor: tuple[str, float, float], liquid: tuple[str, float],
                 dp: float, p_out: float, pi: dict[str, float], tau_i: float) -> None:  # fmt: skip
        self.fluid, self.vapor, self.liquid = fluid, vapor, liquid
        self.dp, self.p_out, self.pi, self.tau_i = dp, p_out, pi, tau_i
        self.feed, self.duty, self.regime, self.vapour = 0.0, 0.0, "tracking", True

    def flow(self, law: str, capacity: float, opening: float, p: float, share: float) -> float:
        f = {"valve": 1.0, "valve_void": share, "pump": 0.0}[law]
        return opening * capacity * (1.0 if law == "pump" else f * (p - self.p_out) / self.dp)

    def view(self, y: Vec) -> dict[str, Any]:
        fl, c = self.fluid, self.pi
        q = fl.state(y[:-1], self.vapour)
        q["level"] = q["V_L"] / fl.vol
        err = c["sp"] - q["level"]
        q["u"] = c["bias"] + c["K"] * (err + y[-1] / self.tau_i)
        q["out"] = {"tracking": q["u"], "high": 1.0, "low": 0.0}[self.regime]
        q["dr"] = err + (q["out"] - q["u"]) / c["K"]
        law, cap, opening = self.vapor
        q["F_V"] = self.flow(law, cap, opening, q["P"], q["V_V"] / fl.vol) if self.vapour else 0.0
        q["F_L"] = self.flow(*self.liquid, q["out"], q["P"], q["level"])
        return q

    def rhs(self, _t: float, y: Vec) -> Vec:
        q, fl = self.view(y), self.fluid
        dn = self.feed * fl.z_feed - q["F_L"] * q["x"] - q["F_V"] * q["y"]
        du = self.feed * fl.h_feed + self.duty - q["F_L"] * q["h_l"] - q["F_V"] * q["h_v"]
        return np.array([*dn, du, q["dr"]])

    def advance(self, t: float, y: Vec, end: float, watch_: dict[str, Any], scale: Vec, out: Any,
                first: float) -> tuple[float, Vec, str | None]:  # fmt: skip
        """To `end` or to the first zero of a watch function; `out(t, y)` at every grid time."""
        fs = []
        for f in watch_.values():

            def g(s: float, z: Vec, f: Any = f) -> float:
                return f(z)

            g.terminal, g.direction = True, -1  # type: ignore[attr-defined]
            fs.append(g)
        r = solve_ivp(self.rhs, (t, end), y, "Radau", dense_output=True, events=fs, rtol=1e-10,
                      atol=1e-11 * scale, first_step=first, max_step=40.0)  # fmt: skip
        out(r)
        hit = [i for i, te in enumerate(r.t_events) if len(te)]
        name = list(watch_)[hit[0]] if hit else None
        return float(r.t[-1]), r.y[:, -1], name


def euler(drum: Drum, y: Vec, h: float, steps: int) -> Vec:
    """Implicit Euler, the formula of F7's harness at order 1."""
    scale = np.array([5e4, 1e9, 10.0])
    for _ in range(steps):
        old = y
        for _ in range(8):
            res = (y - old - h * drum.rhs(0.0, y)) / scale
            jac = np.empty((3, 3))
            for j in range(3):
                e = np.zeros(3)
                e[j] = 1e-5 * scale[j]
                up = (y + e - old - h * drum.rhs(0.0, y + e)) / scale
                jac[:, j] = (up - res) / 1e-5
            dy = np.linalg.solve(jac, -res)
            y = y + dy * scale
            if np.max(abs(dy)) < 1e-10:
                break
    return y


def tx9(vapor_law: str, tau_i: float) -> tuple[list[tuple[str, float]], dict[float, Vec], Drum]:
    """TX-9 written as section R3's drum: dp_nominal 1e5 Pa, both capacities 20 mol/s."""
    fluid = Mixture()
    pi = {"sp": 0.8, "K": -4.0, "bias": 0.5}
    drum = Drum(fluid, (vapor_law, 20.0, 1.0), ("valve", 20.0), 1e5, 1e5, pi, tau_i)
    drum.feed, drum.duty, drum.vapour, drum.regime = 10.0, 1e5, False, "high"
    n0 = 1 / (1e-4 * (1 - 1e-9 * 5e4))
    y = np.array([n0 / 2, n0 / 2, n0 * (2000 + fluid.poynting(1.5e5)) - 1.5e5, 0.0])
    scale = np.array([5e3, 5e3, 5e7, 100.0])
    grid, times = {0.0: y}, [200.0 * i for i in range(1, 21)]
    events: list[tuple[str, float]] = []

    def keep(r: Any) -> None:
        for s in times:
            if r.t[0] < s <= r.t[-1]:
                grid[s] = r.sol(s)

    t = 0.0
    for end in (2000.0, 4000.0):
        first = 1e-3
        while t < end:
            w: dict[str, Any] = {}
            if drum.vapour:
                w["vapour_vanishes"] = lambda z: drum.view(z)["psi"] * 1e3
            else:
                w["vapour_appears"] = lambda z: -fluid.incipient(z[:-1], drum.view(z))
            if drum.regime == "high":
                w["out_max_left"] = lambda z: drum.view(z)["u"] - 1
            else:
                w["out_max_reached"] = lambda z: 1 - drum.view(z)["u"]
                w["out_min_reached"] = lambda z: drum.view(z)["u"]
            t, y, name = drum.advance(t, y, end, w, scale, keep, first)
            if name is None:
                continue
            events.append((name, t))
            first = 1e-4
            drum.vapour = {"vapour_appears": True, "vapour_vanishes": False}.get(name, drum.vapour)
            drum.regime = {"out_max_left": "tracking", "out_max_reached": "high",
                           "out_min_reached": "low"}.get(name, drum.regime)  # fmt: skip
            if len(events) > 40:
                return events, grid, drum
        drum.duty = 2e4
    return events, grid, drum


def drum_tx9() -> dict[str, Any]:
    ref = REF["TX-9B"]
    events, grid, _ = tx9("valve_void", 500.0)
    claim(
        [e for e, _ in events] == [e["id"] for e in ref["events"]],
        "C1: the drum of R3 on TX-9's data has TX-9B's event sequence",
    )
    late = [abs(t - float(e["t"])) for (_, t), e in zip(events, ref["events"], strict=True)]
    names, scale = ("N_A", "N_B", "U", "r"), (5e3, 5e3, 5e7, 100.0)
    err = max(
        abs(y[i] - float(ref["grid"][f"{t:g}"][c])) / s
        for t, y in grid.items()
        for i, (c, s) in enumerate(zip(names, scale, strict=True))
    )
    claim(err < 1e-7, "C1: E against TX-9B below 1e-7 in the held columns, 21 grid times")
    claim(max(late) < 1e-3, "C1: the four instants within 1 ms of TX-9B's")
    quick, _, _ = tx9("valve_void", 100.0)
    claim(
        [e for e, _ in quick] == [e for e, _ in events],
        "C2: TX-9 with tau_i = 100 s (no solution under the frozen rule): TX-9B's four events",
    )
    plain, _, _ = tx9("valve", 500.0)
    claim(
        {e for e, _ in plain} == {"vapour_appears", "vapour_vanishes"} and len(plain) > 8,
        "C3: with `valve` on the vapour outlet the bubble of TX-9 vents and returns in a cycle",
    )
    return {
        "E_held_columns": sig(err, 2),
        "event_error_s": [sig(x, 2) for x in late],
        "tau_i_100": [[e, sig(t, 7)] for e, t in quick],
        "vapor_outlet_valve": [[e, sig(t, 6)] for e, t in plain],
        "new_phase_growth_mol_s": new_phase(ref["events"][0]["at"]),
    }


def new_phase(at: dict[str, str]) -> dict[str, dict[str, float]]:
    """d(amount of the new phase)/dt in the two-phase set where its amount is zero. The one-phase
    set is left there, so a negative rate means that neither set is admissible (it slides)."""
    fluid, step = Mixture(), 1e-4

    def rate(held: Vec, w: Vec, dn_du: Vec, liquid: bool) -> float:
        amount = []
        for y in (held, held + step * dn_du):
            fluid.z_guess = w.copy()
            psi = fluid.state(y, True)["psi"]
            amount.append((y[0] + y[1]) * (1 - psi if liquid else psi))
        return sig((amount[1] - amount[0]) / step, 4)

    out: dict[str, dict[str, float]] = {"vapour_in_flooded_drum": {}, "liquid_in_vapour_drum": {}}
    # TX-9's appearance: the liquid outlet is open, the vapour outlet starts to draw
    held = np.array([float(at[c]) for c in ("N_A", "N_B", "U")])
    w = np.array([float(at[c]) for c in ("T", "P", "psi")])
    q = fluid.parts(held, w, True)
    full = 20 * (q["P"] - 1e5) / 1e5
    for law, f_v in (("valve_void", 0.0), ("valve", full)):
        dn = 5.0 - full * q["x"] - f_v * q["y"]
        du = 10 * fluid.h_feed + 1e5 - full * q["h_l"] - f_v * q["h_v"]
        out["vapour_in_flooded_drum"][law] = rate(held, w, np.array([*dn, du]), False)
    # a drum full of vapour at its dew point, 350 K; 5 mol/s of vapour in and out, -20 kW
    z, temp = fluid.z_feed, 350.0
    p = brentq(lambda x: float(np.sum(z / fluid.k(temp, x))) - 1, 5e4, 4e5, xtol=1e-9)
    n = p / (RG * temp)
    h_v = 100 * (temp - 300) + float(z @ fluid.lat)
    held, w = np.array([n / 2, n / 2, n * h_v - p]), np.array([temp, p, 1.0])
    q = fluid.parts(held, w, True)
    for law, f_l in (("valve_void", 0.0), ("valve", 20 * (p - 1e5) / 1e5), ("valve_closed", 0.0)):
        dn = -f_l * q["x"]
        du = -2e4 - f_l * q["h_l"]
        out["liquid_in_vapour_drum"][law] = rate(held, w, np.array([*dn, du]), True)
    # the growth is linear in the draw: where does it change sign?
    first, second = out.values()
    draw = 20 * (p - 1e5) / 1e5
    share = second["valve_closed"] / (second["valve_closed"] - second["valve"])

    def at_opening(opening: float) -> float:
        dn = -opening * draw * q["x"]
        return rate(held, w, np.array([*dn, -2e4 - opening * draw * q["h_l"]]), True)

    claim(
        at_opening(0.2) > 0 > at_opening(0.3) and abs(at_opening(share)) < 1e-3,
        "C3: liquid in a dry drum grows under an open valve that draws less than condenses",
    )
    claim(first["valve_void"] > 0 and first["valve"] > 0, "C3: vapour in a flooded drum grows")
    claim(
        second["valve"] < 0 < second["valve_void"] == second["valve_closed"],
        "C3: liquid in a vapour-filled drum grows under valve_void or a closed valve and shrinks "
        "under an open valve: that run slides",
    )
    second |= {"valve_at_opening_0.2": at_opening(0.2), "opening_at_zero_growth": sig(share, 3)}
    return out


def level_loop() -> dict[str, float]:
    """The largest unclamped output u at level 0 of a level controller on the liquid valve (limits 0
    and 1, bias 0.5, sp 0.5, tau_i 200 s). K r / tau_i <= out_max - out_bias holds for ever once it
    holds (section 3.2), so u <= out_max + K sp there. 2000 random level histories; the first
    2000 s are flooded, which reaches the bound. Euler steps of 1 s, with slack 0.0025 |K|."""
    rng, top = np.random.default_rng(12), {}
    for k in (-1.0, -2.0):
        r, worst = np.zeros(2000), -math.inf
        for block in range(150):
            level = np.ones(2000) if block < 50 else rng.choice([0.0, 0.4, 0.6, 1.0], 2000)
            for _ in range(40):
                u = 0.5 + k * (0.5 - level + r / 200)
                r += 0.5 - level + (np.clip(u, 0, 1) - u) / k
                worst = max(worst, float(np.max(0.5 + k * (0.5 + r / 200))))
        bound = 1 + 0.5 * k
        claim(
            abs(worst - bound) <= -0.0025 * k, f"C9: K = {k:g}: u at level 0 is at most {bound:g}"
        )
        top[f"K = {k:g}"] = bound
    return top


def example() -> dict[str, Any]:
    """The document of F7-refresh 3.7: steady start, feed step at 60 s, 1800 s."""
    fluid = Water()
    pi = {"sp": 0.5, "K": -2.0, "bias": 0.5}
    drum = Drum(fluid, ("valve", 80.0, 0.5), ("valve", 120.0), 5e5, 5e5, pi, 200.0)
    drum.duty = 1.7e6

    def rest(feed: float) -> tuple[Vec, dict[str, float]]:
        """The steady state from two balances alone: level = sp, one equation in P."""

        def surplus(p: float) -> float:
            _, h_l, _, h_v, _ = fluid.sat(p)
            f_v = 40 * (p - 5e5) / 5e5
            return feed * fluid.h_feed + 1.7e6 - f_v * h_v - (feed - f_v) * h_l

        p = brentq(surplus, 5.001e5, 5e6, xtol=1e-6, rtol=1e-15)
        v_l, _, v_v, _, temp = fluid.sat(p)
        f_v = 40 * (p - 5e5) / 5e5
        out = (feed - f_v) / (120 * (p - 5e5) / 5e5)
        n = 1.0 / v_l + 1.0 / v_v
        fluid.guess = p
        y = np.array([n, fluid.at(n, p)[0], 200 * (out - 0.5) / -2])
        return y, {"P": p, "T": temp, "F_V": f_v, "F_L": feed - f_v, "out": out, "r": y[2]}

    final, new = rest(120.0)
    y, old = rest(100.0)
    drum.feed = 100.0
    rate = drum.rhs(0.0, y)
    claim(
        max(abs(rate[0]) / 100, abs(rate[1]) / 1.7e6, abs(rate[2])) < 1e-8,
        "C4: the rows hold at the steady state found from the balances alone",
    )
    drum.feed = 120.0
    levels = {h: drum.view(euler(drum, y, h, round(240 / h)))["level"] for h in (4.0, 2.0, 1.0)}
    fluid.guess = old["P"]
    marks = [60.0, 120.0, 300.0, 600.0, 1200.0, 1800.0]
    rows, spread = {}, {}

    def keep(r: Any) -> None:
        seen = [drum.view(r.sol(t)) for t in np.linspace(60, 1800, 1741)]
        for key in ("P", "level", "u"):
            values = [q[key] for q in seen]
            spread[key] = [sig(min(values), 5), sig(max(values), 5)]
        for t in marks:
            q = drum.view(r.sol(t))
            rows[f"{t:g}"] = {c: sig(q[c], 6) for c in ("P", "T", "level", "out", "F_V", "F_L")}

    w = {
        "out_max_reached": lambda z: 1 - drum.view(z)["u"],
        "out_min_reached": lambda z: drum.view(z)["u"],
        "outlet_flow_reversal": lambda z: drum.view(z)["P"] - 5e5,
    }
    scale = np.array([5e4, 1e9, 10.0])
    t, end, name = drum.advance(60.0, y, 1800.0, w, scale, keep, 1e-3)
    claim(name is None and t == 1800.0, "C5: no phase, regime or reversal event in the example")
    late = [levels[h] - rows["300"]["level"] for h in (4.0, 2.0, 1.0)]
    claim(
        1.8 < late[0] / late[1] < 2.2 and 1.8 < late[1] / late[2] < 2.2,
        "C7: implicit Euler: the error of the level at 300 s halves with h = 4, 2, 1 s",
    )
    far = drum.advance(1800.0, end, 20000.0, w, scale, lambda r: None, 1e-2)[1]
    gap = abs(far - final) / np.array([5e4, 1e9, 1.0])
    claim(float(np.max(gap)) < 1e-6, "C6: the run settles on the second steady state (20000 s)")
    return {
        "steady_100": {c: sig(x, 7) for c, x in old.items()},
        "steady_120": {c: sig(x, 7) for c, x in new.items()},
        "trajectory": rows,
        "range_after_step": spread,
        "implicit_euler_level_at_300_s": {f"{h:g}": sig(x, 6) for h, x in levels.items()},
        "events": [],
        "gap_to_steady_120_at_20000_s": sig(float(np.max(gap)), 1),
    }


def main(argv: list[str]) -> int:
    doc = {
        "format": "f7-rulings-v1",
        "generator": "docs/derivations/scripts/f7_rulings.py",
        "controller": controller(),
        "watch": watching(),
        "drum_tx9": drum_tx9(),
        "drum_example": example(),
        "largest_u_at_level_0": level_loop(),
        "claims": CLAIMS,
    }
    data = (json.dumps(doc, indent=1) + "\n").encode()
    if "--check" in argv:
        same = OUT.exists() and OUT.read_bytes() == data
        print(f"f7_rulings: {'PASS' if same else 'FAIL'} ({len(CLAIMS)} claims)")
        return 0 if same else 1
    OUT.write_bytes(data)
    print(f"f7_rulings: wrote {OUT.name} ({len(CLAIMS)} claims)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
