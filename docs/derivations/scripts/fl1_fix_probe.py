"""Measurement probe for the FL1 fix round (LINE07-FL1-FIX, 2026-12-16): ADR 0064 Amendment 4's
early union, emulated on the bisection trace of today's `_bracketed`, under the shipped trial set
(v1) and under an emulation of F5-trials-v2 (Amendment 5), before either change is implemented.

It changes no production file. Per PH flash (`cubic.pr-v1` on X08's PR records, P = 101 325 Pa,
the method's box (200, 1000) K) it records:

- `n_tp`: TP flashes of the flash as shipped (EU off), and the bisection trace (T, phase set);
- for every bracket in order, Amendment 4's gate (G1 to G4, as fixed in the fix round) on the
  bracket's two end sets; where it holds and the key pair is not settled, the attempt (the union
  solved by `solve_set`, then A1 to A6) and its code; `n_tp_eu` = 2 + k at the first accepted
  bracket k (the trace is EU off's, which an early union leaves unchanged until it is accepted);
- the accepted union's T, amounts, the recomputed ln-f, balance and spec residuals, and its test.

The v2 emulation wraps `phase.stability.run_trials` (the name `tangent_plane` calls): on a
`single` face, unless a v1 job already ends on a witness (the skip rule S read on final points;
retention of non-terminal points is not emulated), job 2 (W = exp(d), held on the largest present
root, `stab1_f5_count.Held`) runs and its end enters the outcomes only when it is a witness on the
held root. Its tm* on the held root bounds the reporting root's from above, so every witness the
emulation adds v2 also has; `held_root_not_least_gibbs` counts the added witnesses whose held root
is not least-Gibbs at W (where v2 would report another root).

    cd <worktree at the numerics head> && OPENBLAS_NUM_THREADS=1 \\
      PYTHONPATH=src:tests/f5:<main>/docs/derivations/scripts <main>/.venv/bin/python \\
      <main>/docs/derivations/scripts/fl1_fix_probe.py <out.json>
"""

from __future__ import annotations

import importlib
import json
import math
import sys
from dataclasses import replace
from itertools import combinations
from pathlib import Path
from typing import Any

import numpy as np

HERE = Path(__file__).resolve().parent
FL1 = json.loads((HERE / "fl1_reference.json").read_text(encoding="utf-8"))
FL1 = FL1.get("values", FL1)
STAB1 = json.loads((HERE / "stab1_reference.json").read_text(encoding="utf-8"))
STAB1 = STAB1.get("values", STAB1)

mp = importlib.import_module("openflowsheet.phase.multiphase")
st = importlib.import_module("openflowsheet.phase.stability")
tr = importlib.import_module("openflowsheet.phase.trials")
FlashError = importlib.import_module("openflowsheet.phase.multiphase").FlashError
Held = importlib.import_module("stab1_f5_count").Held  # also installs its counting wrappers
cgt1 = importlib.import_module("test_stability_cgt1")
_count_run_trials = importlib.import_module("stab1_f5_count")._run_trials  # the shipped run_trials

TAU_TM, TAU_COMP, TAU_BETA = 1e-8, mp.TAU_COMP, mp.TAU_BETA
P_ATM = 101325.0
BOX = (200.0, 1000.0)
MODE = {"v2": False}
COUNT: dict[str, int] = {}


def _bump(key: str, by: int = 1) -> None:
    COUNT[key] = COUNT.get(key, 0) + by


def _run_trials_v2(evaluator: Any, temperature: float, pressure: float, reference: Any, d: Any,
                   models: Any, active: Any, *, root_rule: bool = True, starts: Any = None,
                   reverse: bool = False) -> Any:  # fmt: skip
    outs, records = _count_run_trials(
        evaluator, temperature, pressure, reference, d, models, active,
        root_rule=root_rule, starts=starts, reverse=reverse,
    )  # fmt: skip
    _bump("tests")
    single = getattr(evaluator, "fluid_model", None) == "single" and starts is None
    if not MODE["v2"] or not single:
        return outs, records
    if any(o.reached is None and o.tm < -TAU_TM for o in outs):
        _bump("job2_skipped")
        return outs, records
    z = np.asarray(reference, dtype=float)
    on = z > 0.0
    w0 = np.where(on, np.exp(np.where(on, d, 0.0)), 0.0)
    outs = list(outs)
    for model in models:
        o2, _ = _count_run_trials(
            Held(evaluator, "largest"), temperature, pressure, reference, d, [model], active,
            root_rule=root_rule, starts=[("ideal_vapour", w0)],
        )  # fmt: skip
        _bump("job2_run")
        for o in o2:
            if o.reached is None and o.tm < -TAU_TM:
                # v2 reports a job's point on its reporting root (least-Gibbs at W; 64-l)
                w = np.asarray(o.w, dtype=float)
                least = tr.evaluate_point(evaluator, model, temperature, pressure, w)
                if least.root != o.root:
                    _bump("held_root_not_least_gibbs")
                    o = replace(
                        o,
                        root=least.root,
                        ln_v=float(least.ln_v),
                        tm=tr.tm_star(w, least.ln_phi, np.asarray(d, dtype=float), on),
                    )
                _bump("job2_witness_added")
                outs.append(o)
    return outs, records


st.run_trials = _run_trials_v2

_tp0 = mp._tp
TRACE: list[tuple[float, list[Any]]] = []


def _tp_traced(face: Any, z: Any, t: float, p: float, warm: Any, point: str, reverse: bool,
               opening: Any = None) -> Any:  # fmt: skip
    out = _tp0(face, z, t, p, warm, point, reverse, opening)
    TRACE.append((t, list(out[0])))
    return out


mp._tp = _tp_traced


def _key(slots: list[Any]) -> tuple:
    return tuple(sorted((s.model, s.root) for s in slots))


def _desc(slots: list[Any]) -> list:
    return [[s.phase.render(), s.root, float(sum(s.n))] + [float(v) for v in mp._x(s)]
            for s in slots]  # fmt: skip


def gate(face: Any, z: Any, p: float, target: float, lo: float, hi: float, s_lo: list,
         s_hi: list) -> tuple[Any, str]:  # fmt: skip
    """Amendment 4's gate, G1 to G4 (fix round): (union with lever amounts, t0, info) or None."""
    support = int(np.count_nonzero(z > 0.0))
    if len(s_lo) != support or len(s_hi) != support:
        return None, "G1"
    pairs = sorted(
        (float(np.max(np.abs(mp._x(a) - mp._x(b)))), i, j)
        for i, a in enumerate(s_lo) for j, b in enumerate(s_hi)
        if a.model == b.model and a.root == b.root
    )  # fmt: skip
    used_lo: set[int] = set()
    used_hi: set[int] = set()
    for _dx, i, j in pairs:
        if i not in used_lo and j not in used_hi:
            used_lo.add(i)
            used_hi.add(j)
    free_lo = [i for i in range(len(s_lo)) if i not in used_lo]
    free_hi = [j for j in range(len(s_hi)) if j not in used_hi]
    if len(free_lo) != 1 or len(free_hi) != 1:
        return None, "G2"
    extra = s_hi[free_hi[0]]
    union = [*s_lo, replace(extra, phase=mp._next(list(s_lo), extra.model))]
    for a, b in combinations(union, 2):
        if (
            a.model == b.model
            and a.root == b.root
            and float(np.max(np.abs(mp._x(a) - mp._x(b)))) <= TAU_COMP
        ):
            return None, "G3"
    t0 = 0.5 * (lo + hi)
    try:
        rows = [mp._x(s) for s in union]
        spec = [mp._at(face, s.model, t0, p, np.asarray(s.n), s.root).h for s in union]
        scale = abs(target) / z.sum() if target else 1.0
        a = np.vstack([np.array(rows).T, np.array(spec)[None, :] / scale])
        b = np.concatenate([z, [target / scale]])
        amounts, _, rank, sv = np.linalg.lstsq(a, b, rcond=None)
    except (FlashError, np.linalg.LinAlgError) as error:
        return None, f"G4 ({type(error).__name__})"
    info = {"t0": t0, "lever": amounts.tolist(), "rank": int(rank),
            "sigma_ratio": float(sv.min() / sv.max())}  # fmt: skip
    if rank < len(union) or not np.all(amounts > TAU_BETA * z.sum()):
        return None, f"G4 {info}"
    start = [replace(s, n=tuple(float(v) for v in amount * x))
             for s, amount, x in zip(union, amounts, rows, strict=True)]  # fmt: skip
    return (start, t0, info), "open"


def attempt(face: Any, z: Any, p: float, target: float, lo: float, hi: float,
            opened: Any) -> dict[str, Any]:  # fmt: skip
    start, t0, info = opened
    out: dict[str, Any] = {"bracket": [lo, hi], **info}
    try:
        slots, t, residual, count, removed = mp.solve_set(face, start, z, p, t0, "PH", target)
    except (FlashError, np.linalg.LinAlgError) as error:
        out["code"] = f"no_convergence ({type(error).__name__}: {str(error)[:80]})"
        return out
    out.update({"T": t, "newton": count, "slots": _desc(slots), "removed": removed})
    if len(slots) != len(start):
        out["code"] = "vanished"
        return out
    if not lo <= t <= hi:
        out["code"] = "outside_bracket"
        return out
    for a, b in combinations(slots, 2):
        if (
            a.model == b.model
            and a.root == b.root
            and float(np.max(np.abs(mp._x(a) - mp._x(b)))) <= TAU_COMP
        ):
            out["code"] = "collapsed"
            return out
    amounts = np.array([sum(s.n) for s in slots])
    balance = np.sum([np.asarray(s.n) for s in slots], axis=0) - z
    spec = mp._extensive(face, slots, t, p, "h") - target
    scale = abs(target) / z.sum()
    out["final"] = {
        "ln_f_max": residual,
        "amount_min_over_n": float(amounts.min() / z.sum()),
        "balance_rel_max": float(np.max(np.abs(balance[z > 0]) / z[z > 0])),
        "spec_over_scale": float(abs(spec) / scale),
    }
    if (
        not (np.all(np.isfinite(amounts)) and math.isfinite(t))
        or amounts.min() <= TAU_BETA * z.sum()
    ):
        out["code"] = "unconverged (amount)"
        return out
    f = out["final"]
    if f["ln_f_max"] > 1e-10 or f["balance_rel_max"] > 1e-11 or f["spec_over_scale"] > 1e-11:
        out["code"] = "unconverged (residual)"
        return out
    report = mp._test(face, slots, t, p, False)
    out["test"] = {"result": report.result, "reason": report.reason,
                   "claim": report.claim_level, "tm_min": report.tm_min}  # fmt: skip
    if report.result == "fail":
        out["code"] = "witness"
    elif report.result != "pass":
        out["code"] = "unassessed"
    else:
        out["code"] = "accepted"
    return out


def flash(face: Any, n: tuple, target: float, molar: Any) -> dict[str, Any]:
    TRACE.clear()
    COUNT.clear()
    z = np.asarray(n, dtype=float)
    found = mp.flash_face(face, n, "PH", P_ATM, target, molar, t_box=BOX)
    trace = list(TRACE)
    tests = COUNT.get("tests", 0)
    res: dict[str, Any] = {
        "n_tp": len(trace),
        "tests": tests,
        "v2": {k: v for k, v in COUNT.items() if k != "tests"},
        "result": {"T": found.temperature, "slots": _desc(list(found.slots))},
        "trace": [[t, [s.phase.render() + f"/r{s.root}" for s in slots]] for t, slots in trace],
    }
    # the brackets of the trace: (k, lo, hi, s_lo, s_hi) after k midpoints
    (lo, s_lo), (hi, s_hi) = trace[0], trace[1]
    brackets = [(0, lo, hi, s_lo, s_hi)]
    for k, (t, slots) in enumerate(trace[2:], start=1):
        if mp._extensive(face, slots, t, P_ATM, "h") - target < 0.0:
            lo, s_lo = t, slots
        else:
            hi, s_hi = t, slots
        brackets.append((k, lo, hi, s_lo, s_hi))
    settled: set[tuple] = set()
    events = []
    res["n_tp_eu"] = len(trace)
    for k, lo, hi, s_lo, s_hi in brackets:
        pair = (_key(s_lo), _key(s_hi))
        if pair in settled:
            continue
        opened, why = gate(face, z, P_ATM, target, lo, hi, s_lo, s_hi)
        if opened is None:
            if why != "G1":
                events.append({"k": k, "bracket": [lo, hi], "gate": why})
            continue
        TRACE.clear()
        out = attempt(face, z, P_ATM, target, lo, hi, opened)
        out["k"] = k
        events.append(out)
        if out["code"] == "accepted":
            res["n_tp_eu"] = 2 + k
            res["eu_result"] = out
            break
        if not out["code"].startswith("no_convergence"):
            settled.add(pair)
    res["eu_events"] = events
    return res


def main(argv: list[str]) -> int:
    wh = cgt1._pr(("W", "H"))
    w = cgt1._pr(("W",))
    feeds = {"drum": (40.0, 60.0), "hexane_side": (10.0, 90.0)}
    cases: dict[str, Any] = {}
    dec = cgt1.VALUES["PR_DECANTER"]
    n_x08 = (float(dec["feed"]["n_W"]), float(dec["feed"]["n_H"]))
    mass = sum(a * m for a, m in zip(n_x08, wh.molar_masses, strict=True))
    cases["drum_x08"] = (wh, n_x08, float(dec["drum"]["h_mass"]) * mass)
    for feed, n in feeds.items():
        for th in ("0.25", "0.5", "0.75"):
            h = float(FL1["jump"][feed]["theta"][th]["h_target_molar"]) * sum(n)
            cases[f"{feed}_theta_{th}"] = (wh, n, h)
    hl, dh = float(FL1["pure_W"]["h_L"]), float(FL1["pure_W"]["dh_vap"])
    cases["pure_W_theta_0.5"] = (w, (100.0,), 100.0 * (hl + 0.5 * dh))
    cases["WH-340_ph"] = (wh, (0.1, 99.9), float(STAB1["ph"]["H_target_J"]))
    out: dict[str, Any] = {"box": BOX, "P": P_ATM, "cases": {}}
    for mode in ("v1", "v2"):
        MODE["v2"] = mode == "v2"
        for name, (face, n, h) in cases.items():
            out["cases"].setdefault(name, {})[mode] = flash(face, n, h, face.molar_masses)
        # the checker's misfire bracket: z_W = 0.001, ends at 300 K and 342 K
        TRACE.clear()
        z = np.array([0.1, 99.9])
        target = float(STAB1["ph"]["H_target_J"])
        ends = [(t, list(mp._tp(wh, z, t, P_ATM, None, "point", False)[0])) for t in (300.0, 342.0)]
        opened, why = gate(wh, z, P_ATM, target, 300.0, 342.0, ends[0][1], ends[1][1])
        mis = {"ends": [[t, _desc(s)] for t, s in ends], "gate": why}
        if opened is not None:
            mis["attempt"] = attempt(wh, z, P_ATM, target, 300.0, 342.0, opened)
        out.setdefault("misfire_300_342", {})[mode] = mis
    Path(argv[1]).write_text(json.dumps(out, indent=1, default=repr), encoding="utf-8")
    for name, per in out["cases"].items():
        line = [name]
        for mode in ("v1", "v2"):
            r = per[mode]
            codes = [e.get("code", e.get("gate")) for e in r["eu_events"]]
            line.append(
                f"{mode}: n_tp {r['n_tp']} eu {r['n_tp_eu']} T {r['result']['T']!r} "
                f"slots {len(r['result']['slots'])} tests {r['tests']} {r['v2']} {codes}"
            )
        print(" | ".join(line))
    for mode in ("v1", "v2"):
        m = out["misfire_300_342"][mode]
        print(
            "misfire",
            mode,
            m["gate"],
            m.get("attempt", {}).get("code"),
            m.get("attempt", {}).get("lever"),
        )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
