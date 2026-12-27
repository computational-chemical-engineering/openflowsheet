"""Reference values for `docs/derivations/TX-registration.md` (the 0.8 dynamic cases, TX).

Two kinds of reference, both in 40-digit `decimal` arithmetic (standard library only):

- closed forms (TX-1, TX-2, TX-3, TX-5, TX-7, TX-7S, TX-8 and the fixed-step BDF table), and
- Radau IIA collocation (`tx_radau.py`) of the registered rows (`tx_cases.py`) for TX-4, TX-6 and
  TX-9, run twice with orders 13 and 17 (TX-6: 17 and 21); the registered error bound is the
  difference of the two runs.

Every closed form is also compared with the collocation of the same registered rows, so a slip in
either the formula or the rows stops the script. Nothing here calls OpenFlowsheet code. The script
refuses to emit when a claim fails; the claims it checked are listed in the JSON.

    python3 docs/derivations/scripts/tx_reference.py          # write the JSON (about 2 minutes)
    python3 docs/derivations/scripts/tx_reference.py --check  # byte-compare; exit 1 on drift
"""

from __future__ import annotations

import json
import sys
from collections.abc import Callable
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import tx_cases as tx  # noqa: E402
import tx_radau as radau  # noqa: E402
from tx_cases import Case, numbers  # noqa: E402
from tx_radau import ONE, OPS, ZERO, Problem, solve  # noqa: E402

OUT = HERE / "tx_reference.json"
CLAIMS: list[str] = []
Vec = list[Decimal]
dec = Decimal
C_TOL = 100  # the registered constant C of the trajectory criterion, E <= C rtol
LOOSEST = dec("1e-6") * C_TOL  # the loosest band that decides correctness (TX-A1)


def claim(ok: bool, text: str) -> None:
    if not ok:
        raise SystemExit(f"tx_reference: claim failed: {text}")
    CLAIMS.append(text)


def s(x: Decimal) -> str:
    """17 significant digits: a double is recovered exactly."""
    return "0" if x == 0 else f"{+x:.16e}"


def table(case: Case, grid: dict[Decimal, Vec]) -> dict[str, dict[str, str]]:
    return {
        f"{t.normalize():f}": {c: s(x) for c, x in zip(case.columns, v, strict=True)}
        for t, v in sorted(grid.items())
    }


def distance(case: Case, a: dict[Decimal, Vec], b: dict[Decimal, Vec]) -> Decimal:
    """max over grid times and columns of |a - b| / s_q: the document's E."""
    scale = [dec(case.scales[c]) for c in case.columns]
    return max(abs(p - q) / w for t in a for p, q, w in zip(a[t], b[t], scale, strict=True))


# events ------------------------------------------------------------------------------------------


def event_rates(
    case: Case, eid: str, t: Decimal, v: Vec, reg: dict[str, int]
) -> tuple[Decimal, Decimal]:
    """(dg/dt, tau_e) of event `eid` just before it fires. dg/dt follows the solution (algebraic
    columns re-solved). tau_e = sum over all columns of |dg/dv_q| s_q / |dg/dt|, g as registered:
    to first order a trajectory within E of the reference locates the event within tau_e E."""
    pb = Problem(case)
    v = pb.consistent(t, v, reg)
    f = pb.f(t, v, reg)

    def g(w: Vec) -> Decimal:
        return case.g(OPS, t, w, reg, eid)  # type: ignore[misc]

    step, rate, spread = dec("1e-14"), ZERO, ZERO
    for j in range(len(v)):
        w = list(v)
        w[j] += step * pb.scale[j]
        spread += abs(g(w) - g(v)) / step
        if j < case.nd:
            rate += (g(pb.consistent(t, w, reg)) - g(v)) / (step * pb.scale[j]) * f[j]
    return rate, spread / abs(rate)


def event_record(case: Case, e: dict[str, Any]) -> dict[str, Any]:
    before = [e["before"][c] for c in case.columns]
    rate, tau = event_rates(case, e["id"], e["t"], before, e["reg_before"])
    want = next(x.direction for x in case.events if x.id == e["id"])
    claim((rate > 0) == (want == "rising"), f"{case.id} {e['id']}: g crosses transversally, {want}")
    return {
        "id": e["id"],
        "t": s(e["t"]),
        "dg_dt": s(rate),
        "tau_e": s(tau),
        "at": {c: s(x) for c, x in e["before"].items()},
        "discrete_after": e["reg"],
    }


def resolve(pb: Problem, t: Decimal, v: Vec, reg: dict[str, int], _eid: str) -> Vec:
    return pb.consistent(t, v, reg)


def collocate(
    case: Case, v0: Vec, stages: int, h0: str, growth: str, h_max: str, **kw: Any
) -> dict[str, Any]:
    def mesh(eid: str, _reg: dict[str, int]) -> tuple[str, str, str]:
        # the collapse of the last bubble starts a 0.05 s pressure layer
        return ("0.004" if eid == "vapour_vanishes" else h0), growth, h_max

    return radau.run(case, v0, stages, mesh, resolve, **kw)


def by_collocation(
    case: Case, v0: Vec, meshes: tuple[tuple[Any, ...], tuple[Any, ...]], **kw: Any
) -> dict[str, Any]:
    """Two runs; the second is the reference, their difference the bound."""
    a = collocate(case, v0, *meshes[0], **kw)
    b = collocate(case, v0, *meshes[1], **kw)
    claim(
        [e["id"] for e in a["events"]] == [e["id"] for e in b["events"]],
        f"{case.id}: both orders give one event sequence",
    )
    bound = distance(case, a["grid"], b["grid"])
    dt = max(
        (abs(p["t"] - q["t"]) / q["t"] for p, q in zip(a["events"], b["events"], strict=True)),
        default=ZERO,
    )
    claim(
        bound < dec("1e-16") and dt < dec("1e-16"),
        f"{case.id}: two collocation orders agree below 1e-16 (normalised; events relative)",
    )
    b["method"] = (
        f"Radau IIA, orders {2 * meshes[0][0] - 1} and {2 * meshes[1][0] - 1}, {b['steps']} steps"
    )
    b["bound"], b["bound_t"] = bound, dt
    return b


def entry(case: Case, run: dict[str, Any], method: str, **more: Any) -> dict[str, Any]:
    return {
        "title": case.title,
        "data": case.data,
        "columns": dict(zip(case.columns, case.units, strict=True)),
        "differential": list(case.columns[: case.nd]),
        "scales": case.scales,
        "initial_condition": case.initial,
        "discrete_initial": case.reg0,
        "time_events": [{"t": t, "assign": a} for t, a in case.breaks],
        "method": method,
        "events": [event_record(case, e) for e in run["events"]],
        "grid": table(case, run["grid"]),
        "algebraic_block_rcond1": blocks(case, run),
        **more,
    }


def blocks(case: Case, run: dict[str, Any]) -> dict[str, str]:
    """O-16: rcond_1 of the scaled dg/dz at t_0 and after every event (columns by s_q; the rows are
    registered dimensionless or are divided by their own column's scale)."""
    nd, n = case.nd, len(case.columns)
    if nd == n:
        return {}
    pb = Problem(case)
    points = [("0", ZERO, run["grid"][ZERO], case.reg0)]
    points += [
        (e["id"], e["t"], [e["after"][c] for c in case.columns], e["reg"]) for e in run["events"]
    ]
    out = {}
    for name, t, v, reg in points:
        jac = pb.jac(t, v, reg, pb.f(t, v, reg))
        m = [[jac[i][j] * pb.scale[j] for j in range(nd, n)] for i in range(nd, n)]
        m = [[x / max(abs(y) for y in row) for x in row] for row in m]
        k = n - nd
        cols = [
            solve([list(r) for r in m], [ONE if i == j else ZERO for i in range(k)])
            for j in range(k)
        ]
        norm = max(sum(abs(m[i][j]) for i in range(k)) for j in range(k))
        inv = max(sum(abs(x) for x in c) for c in cols)
        label = name if name not in out else f"{name}@{t:.1f}"
        out[label] = f"{1 / (norm * inv):.6e}"
        claim(
            1 / (norm * inv) > dec("1e-7"),
            f"{case.id} at {label}: rcond_1 of the algebraic block is above 1e-7",
        )
    return out


# linear algebra for the closed forms -------------------------------------------------------------


def expm_times(a: list[Vec], t: Decimal, y: Vec, w: Vec) -> Vec:
    """exp(a t) y by the Taylor series on substeps h with |W^-1 a W h| <= 2, W = diag(w)."""
    n = len(y)
    norm = max(sum(abs(a[i][j]) * w[j] for j in range(n)) / w[i] for i in range(n)) * abs(t)
    parts = int(norm / 2) + 1
    h = t / parts
    for _ in range(parts):
        term, total = list(y), list(y)
        for k in range(1, 50):
            term = [h / k * sum((r[j] * term[j] for j in range(n) if r[j]), ZERO) for r in a]
            total = [p + q for p, q in zip(total, term, strict=True)]
        y = total
    return y


def root(f: Callable[[Decimal], Decimal], lo: Decimal, hi: Decimal) -> Decimal:
    flo, fhi = f(lo), f(hi)
    if not flo * fhi < 0:
        raise SystemExit(f"root: no sign change on [{lo}, {hi}]")
    for _ in range(130):
        mid = (lo + hi) / 2
        fm = f(mid)
        lo, hi, flo = (mid, hi, fm) if fm * flo > 0 else (lo, mid, flo)
    return (lo + hi) / 2


def agree(
    case: Case, grid: dict[Decimal, Vec], events: list[Decimal], v0: Vec, mesh: tuple[Any, ...]
) -> dict[str, Any]:
    """The closed form against the collocation of the registered rows."""
    run = collocate(case, v0, *mesh)
    e = distance(case, grid, run["grid"])
    claim(
        e < dec("1e-18"),
        f"{case.id}: closed form equals the collocation of the registered rows below 1e-18",
    )
    claim(
        len(events) == len(run["events"])
        and all(abs(p - q["t"]) < dec("1e-16") for p, q in zip(events, run["events"], strict=True)),
        f"{case.id}: closed-form event times equal the collocation's below 1e-16 s",
    )
    run["grid"] = grid
    for t, q in zip(events, run["events"], strict=True):
        q["t"] = t
    return run


def mutant(
    case: Case, ref: dict[Decimal, Vec], other: dict[Decimal, Vec], what: str
) -> dict[str, str]:
    e = distance(case, ref, other)
    claim(
        e > 10 * LOOSEST,
        f"{case.id} mutation ({what}) moves E by more than 10 times the loosest band",
    )
    return {"mutation": what, "E": f"{e:.3e}"}


def patched(case: Case, change: Callable[[Decimal, Vec, dict[str, int], Vec], Vec]) -> Case:
    """The case with its evaluated rows altered: a mutation control."""

    def rows(o: Any, t: Any, v: Vec, reg: dict[str, int]) -> Vec:
        return change(t, v, reg, case.rows(o, t, v, reg))

    return replace(case, rows=rows)


# the cases ---------------------------------------------------------------------------------------


def tx1() -> dict[str, Any]:
    case, d = tx.TX1, numbers(tx.TX1_DATA, OPS)

    def at(t: Decimal, t_step: Decimal = d.t_s) -> Vec:
        m, u, t0 = d.m_0, d.U_0, ZERO
        for t1, f in ((min(t, t_step), d.F_0), (t, d.F_1)):
            if t1 > t0:
                decay = (-d.k * (t1 - t0)).exp()
                m_ss, u_ss = f / d.k, (f * d.c * (d.T_in - d.T_ref) + d.Q) / d.k
                m, u, t0 = m_ss + (m - m_ss) * decay, u_ss + (u - u_ss) * decay, t1
        return [m, u, d.k * m, d.T_ref + u / (m * d.c)]

    grid = {dec(t): at(dec(t)) for t in case.grid}
    v0 = grid[ZERO]
    claim(
        v0[3] == 320 and v0[2] == dec("0.8"),
        "TX-1: T_0 = 320 K and F_out,0 = 0.8 kg/s follow from (m_0, U_0)",
    )
    run = agree(case, grid, [], v0, (9, "10", "1", "10"))
    late = {t: at(t, d.t_s + 10) for t in grid}
    lost = patched(
        case,
        lambda t, v, reg, f: [f[0], f[1] + v[2] * d.c * (v[3] - d.T_ref) * dec("0.01"), *f[2:]],
    )
    return entry(
        case,
        run,
        "closed form",
        mutations=[
            mutant(case, grid, late, "the inflow step taken 10 s late"),
            mutant(
                case,
                grid,
                collocate(lost, v0, 7, "10", "1", "10")["grid"],
                "1 % of the outlet enthalpy flow lost",
            ),
        ],
    )


def tx2() -> dict[str, Any]:
    case, d = tx.TX2, numbers(tx.TX2_DATA, OPS)
    # augmented state (m1, m2, r, F, slope, 1)
    w = [dec(1000), dec(1000), dec(10), dec(10), dec("0.1"), ONE]
    g = d.F_max * d.K_c
    a = [
        [-d.k12, d.k12, ZERO, ONE, ZERO, ZERO],
        [d.k12, -d.k12 + g / d.M, -g / d.tau_i, ZERO, ZERO, -d.F_max * d.bias - g * d.sp],
        [ZERO, -1 / d.M, ZERO, ZERO, ZERO, d.sp],
        [ZERO, ZERO, ZERO, ZERO, ONE, ZERO],
        [ZERO] * 6,
        [ZERO] * 6,
    ]

    def out(y: Vec) -> Vec:
        pv = y[1] / d.M
        return [
            y[0],
            y[1],
            y[2],
            d.k12 * (y[0] - y[1]),
            pv,
            d.bias + d.K_c * (d.sp - pv + y[2] / d.tau_i),
        ]

    u0 = d.F_0 / d.F_max
    m2 = d.sp * d.M
    y0 = [m2 + d.F_0 / d.k12, m2, d.tau_i * (u0 - d.bias) / d.K_c, d.F_0, ZERO, ONE]
    claim(
        max(abs(x) for x in Problem(case).f(ZERO, out(y0), case.reg0)) < dec("1e-35"),
        "TX-2: the registered initial state is the steady state at t_0 (r_0 = -8 s, not 0)",
    )
    slope = (d.F_1 - d.F_0) / (d.t_b - d.t_a)
    ya = expm_times(a, d.t_a, y0, w)
    yb = expm_times(a, d.t_b - d.t_a, [*ya[:4], slope, ONE], w)

    def at(t: Decimal) -> Vec:
        if t <= d.t_a:
            return out(expm_times(a, t, y0, w))
        if t <= d.t_b:
            return out(expm_times(a, t - d.t_a, [*ya[:4], slope, ONE], w))
        return out(expm_times(a, t - d.t_b, [*yb[:3], d.F_1, ZERO, ONE], w))

    grid = {dec(t): at(dec(t)) for t in case.grid}
    v0 = grid[ZERO]
    run = agree(case, grid, [], v0, (9, "10", "1", "10"))
    step = patched(
        case,
        lambda t, v, reg, f: [
            f[0] + (d.F_1 - tx.tx2_inflow(OPS, t, reg) if reg["ramp"] else 0),
            *f[1:],
        ],
    )
    frozen = patched(case, lambda t, v, reg, f: [f[0], f[1], ZERO, *f[3:]])
    return entry(
        case,
        run,
        "closed form (matrix exponential)",
        mutations=[
            mutant(
                case,
                grid,
                collocate(step, v0, 7, "10", "1", "10")["grid"],
                "the ramp applied as a step at t_a",
            ),
            mutant(
                case,
                grid,
                collocate(frozen, v0, 7, "10", "1", "10")["grid"],
                "the integral row dropped",
            ),
        ],
    )


def tx3() -> dict[str, Any]:
    case, d = tx.TX3, numbers(tx.TX3_DATA, OPS)
    x0 = ((1 + 8 * d.K * d.n_0).sqrt() - 1) / (4 * d.K)
    claim(x0 == dec("0.3"), "TX-3: x_0 = 0.3 exactly solves 2 K x^2 + x = n_0")
    b = 4 * d.K

    def at(t: Decimal) -> Vec:
        # ln x + 4 K x = ln x0 + 4 K x0 - k t, i.e. x = W(4 K x0 exp(4 K x0 - k t)) / (4 K)
        rhs = (b * x0).ln() + b * x0 - d.k * t
        w = max(rhs, ONE) if rhs > 1 else rhs.exp()
        for _ in range(200):
            dw = (w + w.ln() - rhs) / (1 + 1 / w)
            w = w - dw if w > dw else w / 2
            if abs(dw) < dec("1e-38") * w:
                break
        x = w / b
        return [x + 2 * d.K * x * x, x, d.K * x * x]

    grid = {dec(t): at(dec(t)) for t in case.grid}
    run = agree(case, grid, [], grid[ZERO], (9, "5", "1", "5"))
    guess = Problem(case).consistent(ZERO, [d.n_0, ONE, ONE], {})
    claim(
        abs(guess[1] - x0) < dec("1e-30") and abs(guess[2] - dec("0.9")) < dec("1e-30"),
        "TX-3: Newton from the inconsistent guess (x, y) = (1, 1) reaches (0.3, 0.9)",
    )
    single = patched(case, lambda t, v, reg, f: [f[0], v[0] - v[1] - v[2], f[2]])
    return entry(
        case,
        run,
        "closed form (Lambert W)",
        second_root={"x": "-0.35", "y": "1.225"},
        mutations=[
            mutant(
                case,
                grid,
                collocate(
                    single, Problem(single).consistent(ZERO, grid[ZERO], {}), 7, "5", "1", "5"
                )["grid"],
                "the dimer counted as one monomer unit",
            ),
        ],
    )


def drum_start() -> tuple[Vec, Any]:
    d = numbers(tx.DRUM_DATA, OPS)
    p0 = d.P_b + d.F / d.C_L
    n0 = d.V / (d.v_0 * (1 - d.kappa * (p0 - d.P_r)))
    u0 = n0 * (d.c_p * (d.T_F - d.T_r) + tx.drum_g(OPS, d, p0)) - p0 * d.V
    # the registered start is what 17 digits can carry
    held = [dec(s(x)) for x in (n0 * d.z_A, n0 * d.z_B, u0)]
    return [*held, d.T_F, p0, ZERO], d


DRUM_MESH = ((7, "2", "1.5", "40"), (9, "2", "1.5", "40"))


def drum_claims(case: Case, run: dict[str, Any]) -> None:
    """The registered trajectory against the thermodynamics it was not computed from: SYN-001's
    potentials g_i^L, g_i^V with the compressible liquid."""
    d = numbers(tx.DRUM_DATA, OPS)
    worst, two_phase, p_min, y_max = ZERO, 0, dec("1e9"), ZERO
    regs = [(ZERO, case.reg0)] + [(e["t"], e["reg"]) for e in run["events"]]
    for t, v in run["grid"].items():
        reg = [r for t0, r in regs if t0 <= t][-1]
        q = tx.drum_parts(OPS, v, reg)
        temp, p, psi, _, _ = tx.drum_split(v)
        p_min, y_max = min(p_min, p), max(y_max, q["phi"])
        for x, y, lat, tb in zip(q["x"], q["y"], (d.L_A, d.L_B), (d.T_b_A, d.T_b_B), strict=True):
            rt = d.R * temp
            g_l = tx.drum_g(OPS, d, p) + rt * x.ln()
            g_v = lat - temp * lat / tb + rt * (y * p / d.P_r).ln()
            if reg["vapour"]:
                worst = max(worst, abs(g_v - g_l) / rt)
            else:  # subcooled: the incipient vapour has sum K x < 1
                continue
        two_phase += reg["vapour"]
        if not reg["vapour"]:
            k_a, k_b = tx.drum_k(OPS, d, temp, p)
            claim(
                k_a * q["x"][0] + k_b * q["x"][1] <= 1 and psi == 0,
                f"{case.id} at t = {t}: the flooded drum is at or below its bubble point",
            )
    claim(
        two_phase >= 5 and worst < dec("1e-25"),
        f"{case.id}: equal chemical potentials of both components at every two-phase grid point",
    )
    claim(p_min > d.P_b + 1000, f"{case.id}: P stays above the back pressure, no outlet reverses")
    claim(y_max < dec("0.5"), f"{case.id}: the void fraction stays below 1/2")


def tx4() -> dict[str, Any]:
    case = tx.TX4
    v0, d = drum_start()
    f0 = Problem(case).f(ZERO, Problem(case).consistent(ZERO, v0, case.reg0), case.reg0)
    claim(
        max(abs(f0[0]), abs(f0[1]), abs(f0[2] - d.Q_1) / d.Q_1) < dec("1e-9"),
        "TX-4: at t_0 the drum is at the unheated steady state; only the heater moves it",
    )
    run = by_collocation(case, v0, DRUM_MESH)
    claim(
        [e["id"] for e in run["events"]] == ["vapour_appears", "vapour_vanishes"],
        "TX-4: one appearance, one disappearance",
    )
    drum_claims(case, run)
    no_pv = patched(
        case, lambda t, v, reg, f: [*f[:4], f[4] + v[4] * d.V / (d.c_p * 100 * d.V / d.v_0), *f[5:]]
    )
    start = Problem(no_pv).consistent(ZERO, v0, case.reg0)
    late = collocate(replace(case, breaks=(("2002", {"heater": 1}),)), v0, 5, "2", "1.5", "40")
    late["grid"].pop(dec("2002"), None)
    return entry(
        case,
        run,
        run["method"],
        bound=f"{run['bound']:.1e}",
        bound_event_relative=f"{run['bound_t']:.1e}",
        mutations=[
            mutant(
                case,
                run["grid"],
                collocate(no_pv, start, 5, "2", "1.5", "40")["grid"],
                "U closed as an enthalpy (the -PV term dropped)",
            ),
            mutant(case, run["grid"], late["grid"], "the duty step taken 2 s late"),
        ],
    )


def tx9(run4: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    case = tx.TX9
    v, _ = drum_start()
    v0 = [*v[:3], ZERO, *v[3:], ONE]
    run = by_collocation(case, v0, DRUM_MESH)
    order = ["vapour_appears", "out_max_left", "out_max_reached", "vapour_vanishes"]
    claim(
        [e["id"] for e in run["events"]] == order, "TX-9: the event sequence is " + ", ".join(order)
    )
    drum_claims(case, run)
    left, reached = run["events"][1], run["events"][2]
    claim(left["before"]["r"] == 0, "TX-9: r stays exactly 0 while the output starts saturated")
    for t in ("0", "200", "400"):
        a = [run["grid"][dec(t)][i] for i in (0, 1, 2, 4, 5, 6)]
        b = [dec(x) for x in run4["grid"][t].values()]
        claim(
            all(abs(p - q) <= dec("1e-15") * max(abs(q), ONE) for p, q in zip(a, b, strict=True)),
            f"TX-9 equals TX-4 at t = {t} s, before the output leaves its limit",
        )
    claim(
        reached["before"]["r"] == run["grid"][dec(4000)][3],
        "TX-9: r is frozen from out_max_reached to the end",
    )
    saved = tx.PI9_DATA["tau_i"]
    tx.PI9_DATA["tau_i"] = "100"  # the rows read this table; restored below
    tx._NUMBERS.clear()
    found = ""
    try:
        collocate(case, v0, 5, "2", "1.5", "40")
    except SystemExit as exc:
        found = str(exc)
    finally:
        tx.PI9_DATA["tau_i"] = saved
        tx._NUMBERS.clear()
    when = str(left["t"])[:9]
    claim(
        "sliding" in found and f"t = {when}" in found,
        f"TX-9 with tau_i = 100 s: the frozen rule has no solution past its return at t = {when} s",
    )
    wind = collocate(replace(case, reg0=case.reg0 | {"rule": 1}), v0, 5, "2", "1.5", "40")
    main = entry(
        case,
        run,
        run["method"],
        rule="frozen",
        bound=f"{run['bound']:.1e}",
        bound_event_relative=f"{run['bound_t']:.1e}",
        mutations=[
            mutant(
                case, run["grid"], wind["grid"], "no anti-windup: the integral runs while saturated"
            ),
        ],
    )
    alt_case = tx.TX9B
    alt = by_collocation(alt_case, v0, DRUM_MESH)
    drum_claims(alt_case, alt)
    claim(
        [e["id"] for e in alt["events"]] == order, "TX-9B: the event sequence is TX-9's, 4 events"
    )
    c = numbers(tx.PI9_DATA, OPS)
    out_, in_ = (e["before"]["r"] for e in alt["events"][1:3])
    (t_out, t_in), end = (e["t"] for e in alt["events"][1:3]), dec(4000)
    held = [(ZERO, ZERO, t_out, out_)]  # (opening, r there, a later time, r there)
    held += [(ZERO, ZERO, dec(t), alt["grid"][dec(t)][3]) for t in (200, 400)]
    held += [(t_in, in_, dec(t), alt["grid"][dec(t)][3]) for t in (2400, 3000)]
    held.append((t_in, in_, end, alt["grid"][end][3]))
    claim(
        max(abs(held_integral(c, r0, t - t0) - r) for t0, r0, t, r in held) < dec("1e-16") * 100,
        "TX-9B: while saturated r is its closed form, at 200, 400, 2400, 3000, 4000 s and the exit",
    )
    return main, entry(
        alt_case,
        alt,
        alt["method"],
        rule="back_calculation",
        bound=f"{alt['bound']:.1e}",
        bound_event_relative=f"{alt['bound_t']:.1e}",
        mutations=[
            mutant(
                alt_case, alt["grid"], run["grid"], "the integral frozen while saturated (TX-9)"
            ),
            mutant(
                alt_case,
                alt["grid"],
                wind["grid"],
                "no anti-windup: the integral runs while saturated",
            ),
        ],
    )


def held_integral(c: Any, r_0: Decimal, dt: Decimal) -> Decimal:
    """r after `dt` at the upper limit under back-calculation with tau_t = tau_i: the row is
    dr/dt = (out_max - bias)/K_c - r/tau_i, which does not contain the measurement."""
    rest = c.tau_i * (c.out_max - c.bias) / c.K_c
    return rest + (r_0 - rest) * (-dt / c.tau_i).exp()


def tx5() -> dict[str, Any]:
    case, d = tx.TX5, numbers(tx.TX5_DATA, OPS)
    r_s = d.R / d.M
    cv, cp = d.cv_R * r_s, d.cp_R * r_s
    m_ss = d.F_p / d.k
    t_d = (1 + d.m_0 / m_ss).ln() / d.k

    def at(t: Decimal) -> Vec:
        if t < t_d:
            m = (d.m_0 + m_ss) * (-d.k * t).exp() - m_ss
            return [m, m * cv * d.T_0, d.T_0]
        m = d.F_in * (t - d.t_r) if t > d.t_r else ZERO
        return [m, m * cp * d.T_in, d.cp_R / d.cv_R * d.T_in]

    grid = {dec(t): at(dec(t)) for t in case.grid}
    claim(
        abs((d.m_0 + m_ss) * (-d.k * t_d).exp() - m_ss) < dec("1e-35"),
        "TX-5: the closed-form m(t_d) is zero",
    )
    # the rows against the closed form, on the evacuation and on the refill
    pb = Problem(case)
    claim(
        max(
            abs(x)
            for x in pb.f(
                ZERO, [d.F_in * 7, d.F_in * 7 * cp * d.T_in, dec(420)], {"pump": 0, "inflow": 1}
            )[2:]
        )
        < dec("1e-35"),
        "TX-5: T = gamma T_in = 420 K closes the refill's energy row at any m",
    )
    evac = replace(case, breaks=(), events=(), g=None, grid=("0", "40", "80", "120"))
    run = collocate(evac, grid[ZERO], 9, "10", "1", "10")
    claim(
        distance(case, {t: grid[t] for t in run["grid"]}, run["grid"]) < dec("1e-18"),
        "TX-5: closed form equals the collocation of the registered rows below 1e-18",
    )
    doc = {
        "title": case.title,
        "data": case.data,
        "columns": dict(zip(case.columns, case.units, strict=True)),
        "differential": ["m", "U"],
        "scales": case.scales,
        "initial_condition": case.initial,
        "discrete_initial": case.reg0,
        "time_events": [{"t": t, "assign": a} for t, a in case.breaks],
        "method": "closed form",
        "events": [
            {
                "id": "drained",
                "t": s(t_d),
                "dg_dt": s(-d.F_p),
                "tau_e": s(ONE / d.F_p),
                "at": {"m": "0", "U": "0", "T": "300"},
                "discrete_after": {"pump": 0, "inflow": 0},
            }
        ],
        "grid": {},
        "dormant": {"from": s(t_d), "to": "200"},
        "scope": {
            "TX": {"grid_to": "120", "ends": "drained"},
            "X26": {"grid_from": "140", "content": "dormancy and refill (F7-refresh U-1)"},
        },
    }
    for t, v in grid.items():
        null_t = t_d <= t <= d.t_r
        doc["grid"][f"{t.normalize():f}"] = {
            "m": s(v[0]),
            "U": s(v[1]),
            "T": None if null_t else s(v[2]),
        }
    claim(
        sum(1 for w in doc["grid"].values() if w["T"] is None) == 4,
        "TX-5: four grid points fall in the dormant interval, the refill instant included",
    )
    clamp = {t: ([ZERO, ZERO, v[2]] if t >= 120 and t <= d.t_r else v) for t, v in grid.items()}
    doc["mutations"] = [
        mutant(case, grid, clamp, "the vessel emptied at the last output before the event"),
        mutant(
            case,
            grid,
            {t: [v[0], v[1], dec(300) if t > d.t_r else v[2]] for t, v in grid.items()},
            "the refill seeded with T_in instead of the enthalpy",
        ),
    ]
    return doc


def tx6() -> dict[str, Any]:
    case = tx.TX6
    v0 = [ONE, ZERO, ZERO]
    run = by_collocation(
        case, v0, ((9, "1e-4", "1.3", "1e12"), (11, "1e-4", "1.25", "1e12")), extra=("1e11",)
    )
    end = run["grid"].pop(dec("1e11"))
    published = [
        dec("0.2083340149701255e-07"),
        dec("0.8333360770334713e-13"),
        dec("0.9999999791665050"),
    ]
    claim(
        max(abs(p / q - 1) for p, q in zip(end, published, strict=True)) < dec("2e-14"),
        "TX-6: at t = 1e11 s the IVP test set's published ROBER solution is met within 2e-14"
        " relative",
    )
    claim(
        max(abs(sum(v, ZERO) - 1) for v in run["grid"].values()) < dec("1e-28"),
        "TX-6: A + B + C = 1 at every grid point",
    )
    slow = collocate(
        patched(
            case,
            lambda t, v, reg, f: [
                f[0] - dec("100") * v[1] * v[2],
                f[1] + dec("100") * v[1] * v[2],
                f[2],
            ],
        ),
        v0,
        9,
        "1e-4",
        "1.6",
        "1e12",
    )
    return entry(
        case,
        run,
        run["method"],
        bound=f"{run['bound']:.1e}",
        bound_event_relative=f"{run['bound_t']:.1e}",
        mutations=[mutant(case, run["grid"], slow["grid"], "k3 one per cent low")],
    )


def tx7(case: Case) -> tuple[dict[Decimal, Vec], list[Decimal], Callable[[Decimal], Decimal]]:
    """Closed form of TX-7 or TX-7S. For the sliding case the return is the Filippov one: the
    output stays at its limit until the tracking law would carry it inward."""
    d = numbers(case.data, OPS)

    def matrix(f: Decimal) -> list[Vec]:  # d/dt (m, r, 1) while tracking
        return [
            [
                d.F_max * d.K_c / d.M,
                -d.F_max * d.K_c / d.tau_i,
                f - d.F_max * (d.bias + d.K_c * d.sp),
            ],
            [-1 / d.M, ZERO, d.sp],
            [ZERO, ZERO, ZERO],
        ]

    def unsat(m: Decimal, r: Decimal) -> Decimal:
        return d.bias + d.K_c * (d.sp - m / d.M + r / d.tau_i)

    y0, w = [d.m_0, d.r_0, ONE], [dec(1000), dec(10), ONE]
    ya = expm_times(matrix(d.F_0), d.t_a, y0, w)
    t_in = d.t_a + root(
        lambda x: unsat(*expm_times(matrix(d.F_1), x, ya, w)[:2]) - d.out_max, ONE / 100, dec(40)
    )
    m_in, r_in, _ = expm_times(matrix(d.F_1), t_in - d.t_a, ya, w)
    m_b = m_in + (d.F_1 - d.F_max) * (d.t_b - t_in)
    fall = d.F_max - d.F_0
    t_back = d.t_b + (m_b - m_in) / fall  # frozen r: v = out_max again exactly at m = m_in

    def push(m: Decimal) -> Decimal:
        """dv/dt of the tracking law on the falling limit branch."""
        return d.K_c * (fall / d.M + (d.sp - m / d.M) / d.tau_i)

    m_out, r_out, t_out = m_in, r_in, t_back
    if push(m_in) > 0:  # sliding: r follows so that v = out_max until push = 0
        m_out = d.M * (d.sp + d.tau_i * fall / d.M)
        t_out = d.t_b + (m_b - m_out) / fall
        r_out = d.tau_i * ((d.out_max - d.bias) / d.K_c - d.sp + m_out / d.M)

    def at(t: Decimal) -> Vec:
        if t <= d.t_a:
            m, r, _ = expm_times(matrix(d.F_0), t, y0, w)
        elif t <= t_in:
            m, r, _ = expm_times(matrix(d.F_1), t - d.t_a, ya, w)
        elif t <= t_out:
            m = m_in + (d.F_1 - d.F_max) * (t - t_in) if t <= d.t_b else m_b - fall * (t - d.t_b)
            r = r_in if t <= t_back else d.tau_i * ((d.out_max - d.bias) / d.K_c - d.sp + m / d.M)
            return [m, r, m / d.M, d.out_max]
        else:
            m, r, _ = expm_times(matrix(d.F_0), t - t_out, [m_out, r_out, ONE], w)
        return [m, r, m / d.M, unsat(m, r)]

    return {dec(t): at(dec(t)) for t in case.grid}, [t_in, t_back, t_out], push


def back_calculated_claim(case: Case, run: dict[str, Any]) -> None:
    """The closed form of TX-7 or TX-7S under back-calculation, against the collocation: matrix
    exponentials while tracking; at the limit m is a straight line and r `held_integral`."""
    d = numbers(case.data, OPS)

    def linear(f: Decimal, dt: Decimal, y: Vec) -> Vec:
        a = [
            [
                d.F_max * d.K_c / d.M,
                -d.F_max * d.K_c / d.tau_i,
                f - d.F_max * (d.bias + d.K_c * d.sp),
            ],
            [-1 / d.M, ZERO, d.sp],
            [ZERO, ZERO, ZERO],
        ]
        return expm_times(a, dt, y, [dec(1000), dec(10), ONE])

    def unsat(m: Decimal, r: Decimal) -> Decimal:
        return d.bias + d.K_c * (d.sp - m / d.M + r / d.tau_i)

    y0 = [d.m_0, d.r_0, ONE]
    ya = linear(d.F_0, d.t_a, y0)
    t_in = d.t_a + root(lambda x: unsat(*linear(d.F_1, x, ya)[:2]) - d.out_max, ONE / 100, dec(40))
    m_in, r_in, _ = linear(d.F_1, t_in - d.t_a, ya)

    def held(t: Decimal) -> Vec:
        m = m_in + (d.F_1 - d.F_max) * (min(t, d.t_b) - t_in)
        m -= (d.F_max - d.F_0) * max(t - d.t_b, ZERO)
        return [m, held_integral(d, r_in, t - t_in), ONE]

    t_out = root(lambda x: unsat(*held(x)[:2]) - d.out_max, d.t_b, d.t_b + 100)
    y_out = held(t_out)

    def at(t: Decimal) -> Vec:
        if t <= d.t_a:
            y = linear(d.F_0, t, y0)
        elif t <= t_in:
            y = linear(d.F_1, t - d.t_a, ya)
        else:
            y = held(t) if t <= t_out else linear(d.F_0, t - t_out, y_out)
        limited = t_in < t <= t_out
        return [y[0], y[1], y[0] / d.M, d.out_max if limited else unsat(y[0], y[1])]

    gap = distance(case, {t: at(t) for t in run["grid"]}, run["grid"])
    late = max(abs(e["t"] - t) for e, t in zip(run["events"], (t_in, t_out), strict=True))
    claim(
        gap < dec("1e-18") and late < dec("1e-16"),
        f"{case.id}: closed form equals the collocation below 1e-18, events below 1e-16 s",
    )


def tx7_all() -> dict[str, dict[str, Any]]:
    case = tx.TX7
    grid, (t_in, t_back, t_out), push = tx7(case)
    v0 = grid[ZERO]
    run = agree(case, grid, [t_in, t_back], v0, (9, "10", "1", "10"))
    claim(
        t_back == t_out and push(run["events"][1]["before"]["m"]) < 0,
        "TX-7: the return is transversal under the frozen rule",
    )
    a, b = run["events"]
    claim(
        abs(a["before"]["m"] - b["before"]["m"]) < dec("1e-20"),
        "TX-7: with r frozen the output returns at exactly the level at which it saturated",
    )
    claim(max(v[2] for v in grid.values()) < 1, "TX-7: the tank does not overflow")
    wind = collocate(replace(case, reg0=case.reg0 | {"rule": 1}), v0, 7, "10", "1", "10")
    out = {
        "TX-7": entry(
            case,
            run,
            "closed form (matrix exponential by regime)",
            rule="frozen",
            mutations=[
                mutant(
                    case, grid, wind["grid"], "no anti-windup: the integral runs while saturated"
                )
            ],
        )
    }
    alt_case = tx.TX7B
    alt = by_collocation(alt_case, v0, ((9, "10", "1", "10"), (11, "10", "1", "10")))
    back_calculated_claim(alt_case, alt)
    out["TX-7B"] = entry(
        alt_case,
        alt,
        alt["method"],
        rule="back_calculation",
        bound=f"{alt['bound']:.1e}",
        bound_event_relative=f"{alt['bound_t']:.1e}",
        mutations=[
            mutant(alt_case, alt["grid"], grid, "the integral frozen while saturated (TX-7)"),
            mutant(
                alt_case,
                alt["grid"],
                wind["grid"],
                "no anti-windup: the integral runs while saturated",
            ),
        ],
    )

    case = tx.TX7S
    grid, (t_in, t_back, t_out), push = tx7(case)
    try:
        collocate(case, grid[ZERO], 7, "10", "1", "10")
        found = ""
    except SystemExit as exc:
        found = str(exc)
    d = numbers(case.data, OPS)
    m_back = grid[dec(150)][0] - (d.F_max - d.F_0) * (t_back - d.t_b)
    claim(
        "sliding" in found and push(m_back) > 0 and t_out > t_back,
        "TX-7S: under the frozen rule the output returns to its limit and the tracking law "
        "pushes it back: no solution, neither regime is admissible",
    )
    alt_case = replace(case, id="TX-7SB", reg0=case.reg0 | {"rule": 2})
    alt = by_collocation(alt_case, grid[ZERO], ((9, "5", "1", "5"), (11, "5", "1", "5")))
    claim(
        [e["id"] for e in alt["events"]] == ["out_max_reached", "out_max_left"],
        "TX-7S under back-calculation: one saturation, one return, no sliding",
    )
    back_calculated_claim(alt_case, alt)
    out["TX-7S"] = {
        "title": case.title,
        "data": case.data,
        "scales": case.scales,
        "t_saturated": s(t_in),
        "t_first_return": s(t_back),
        "dv_dt_tracking_at_return": s(push(m_back)),
        "dv_dt_frozen_at_return": s(d.K_c * (d.F_max - d.F_0) / d.M),
        "filippov": {"t_release": s(t_out), "grid": table(case, grid)},
        "back_calculation": {
            "events": [event_record(alt_case, e) for e in alt["events"]],
            "grid": table(case, alt["grid"]),
        },
    }
    return out


def tx8() -> dict[str, Any]:
    d = numbers(tx.TX8_DATA, OPS)
    t_end = d.t_end

    def cosim(h: Decimal, flux: str) -> tuple[dict[Decimal, Vec], Decimal, Decimal]:
        """Child first: it advances over [t_n, t_n + h] with the tank temperature held at T(t_n) and
        returns the heat it gave up; the owner then applies the mean flux, held."""
        temp, jacket, t = d.T_0, d.T_j0, ZERO
        grid, moved, received = {ZERO: [temp, jacket]}, ZERO, ZERO
        for i in range(int(t_end / h)):
            eq = temp + d.q_h / d.UA
            new = eq + (jacket - eq) * (-d.UA * h / d.C_j).exp()
            given = d.q_h * h - d.C_j * (new - jacket)
            q = given / h if flux == "mean" else d.UA * (jacket - temp)
            t_eq = d.T_in + q / d.Fc
            temp = t_eq + (temp - t_eq) * (-d.Fc * h / d.mc).exp()
            jacket, t = new, (i + 1) * h
            moved += given
            received += q * h
            grid[t] = [temp, jacket]
        return grid, moved, received

    a = [
        [-(d.Fc + d.UA) / d.mc, d.UA / d.mc, d.Fc * d.T_in / d.mc],
        [d.UA / d.C_j, -d.UA / d.C_j, d.q_h / d.C_j],
        [ZERO, ZERO, ZERO],
    ]
    points = [dec(50 * i) for i in range(21)]
    mono = {
        t: expm_times(a, t, [d.T_0, d.T_j0, ONE], [dec(100), dec(100), ONE])[:2] for t in points
    }

    def gap(g: dict[Decimal, Vec]) -> Decimal:
        return max(abs(p - q) / 100 for t in points for p, q in zip(g[t], mono[t], strict=True))

    full, moved, received = cosim(d.H, "mean")
    half = cosim(d.H / 2, "mean")[0]
    quarter = cosim(d.H / 4, "mean")[0]
    start, given_s, received_s = cosim(d.H, "start")
    claim(
        abs(moved - received) < dec("1e-25"),
        "TX-8: with the mean flux the heat the child gives up is the heat the owner receives",
    )
    defect = (received_s - given_s) / moved
    claim(
        abs(defect) > dec("1e-3"),
        "TX-8 mutation (flux sampled at the start of the interval): more than 1e-3 of the heat "
        "is lost at the interface",
    )
    r1, r2 = gap(full) / gap(half), gap(half) / gap(quarter)
    claim(
        dec("1.9") < r1 < dec("2.1") and dec("1.9") < r2 < dec("2.1"),
        "TX-8: the splitting error halves with the exchange step (first order)",
    )
    claim(
        gap(full) > 10 * LOOSEST,
        "TX-8: the co-simulated answer differs from the monolithic one by more than 10 times "
        "the loosest band",
    )

    pairs = [(p, q) for t in points for p, q in zip(full[t], start[t], strict=True)]
    shift = max(abs(p - q) / 100 for p, q in pairs)
    claim(shift > 10 * LOOSEST, "TX-8 mutation (start-of-interval flux) moves E by over 10 bands")

    def rows(g: dict[Decimal, Vec]) -> dict[str, dict[str, str]]:
        return {
            f"{t:f}": {"U": s(d.mc * (g[t][0] - d.T_ref)), "T": s(g[t][0]), "T_j": s(g[t][1])}
            for t in points
        }

    return {
        "title": "a tank with a co-simulated heated jacket",
        "data": tx.TX8_DATA,
        "columns": {"U": "J", "T": "K", "T_j": "K (child)"},
        "differential": ["U"],
        "scales": {"U": "1e8", "T": "100", "T_j": "100"},
        "method": "closed form (exact recurrence)",
        "heat_exchanged_J": s(moved),
        "grid": rows(full),
        "grid_half_step": rows(half),
        "monolithic": rows(mono),
        "splitting_error": {
            "H": f"{gap(full):.6e}",
            "H/2": f"{gap(half):.6e}",
            "H/4": f"{gap(quarter):.6e}",
        },
        "mutations": [
            {
                "mutation": "flux sampled at the start of the interval",
                "interface_defect_relative": f"{defect:.6e}",
                "E": f"{shift:.3e}",
            },
        ],
    }


# the BDF table -----------------------------------------------------------------------------------


def bdf_flc(
    k: int,
    times: Vec,
    exact: Callable[[Decimal], Decimal],
    n_steps: int,
    lam: Decimal,
    f: Decimal,
    lead: str,
) -> Decimal:
    """Fixed-leading-coefficient BDF of order k for y' = f - lam y on the prescribed `times`
    (DASSL: Brenan, Campbell and Petzold 1996, section 5.2): the predictor P interpolates the last
    k + 1 values; with alpha_s = -sum_{j<=k} 1/j the corrector solves
    P'(t_n) - alpha_s/h_n (y_n - P(t_n)) = f - lam y_n."""
    y = [exact(t) for t in times[: len(times) - n_steps]]
    for n in range(len(times) - n_steps, len(times)):
        tn, h = times[n], times[n] - times[n - 1]
        nodes, vals = times[n - 1 - k : n], y[n - 1 - k : n]
        p = dp = ZERO
        for i, ti in enumerate(nodes):
            others = [x for j, x in enumerate(nodes) if j != i]
            den = ONE
            for x in others:
                den *= ti - x
            num = ONE
            for x in others:
                num *= tn - x
            p += vals[i] * num / den
            dp += vals[i] * num / den * sum((1 / (tn - x) for x in others), ZERO)
        if lead == "fixed":
            alpha = -sum((ONE / j for j in range(1, k + 1)), ZERO)
        else:
            alpha = -sum((h / (tn - times[n - j]) for j in range(1, k + 1)), ZERO)
        y.append((f + alpha / h * -p - dp) / (lam - alpha / h))
    return y[-1]


def bdf_table() -> dict[str, Any]:
    d = numbers(tx.TX1_DATA, OPS)
    m_ss = d.F_0 / d.k

    def exact(t: Decimal) -> Decimal:
        return m_ss + (d.m_0 - m_ss) * (-d.k * t).exp()

    out: dict[str, Any] = {
        "problem": "dm/dt = F_0 - k m of TX-1, m(0) = m_0, exact m(t) as history",
        "t_end": "1000",
        "exact": s(exact(dec(1000))),
        "constant_step": {},
        "alternating_step": {},
    }
    classical = {
        1: ([1, -1], 1),
        2: ([3, -4, 1], 2),
        3: ([11, -18, 9, -2], 6),
        4: ([25, -48, 36, -16, 3], 12),
        5: ([137, -300, 300, -200, 75, -12], 60),
    }
    for k in range(1, 6):
        row = {}
        errs = []
        for h, n in ((50, 20), (25, 40)):
            times = [dec(h * i) for i in range(-k - 1, n + 1)]
            y = bdf_flc(k, times, exact, n, d.k, d.F_0, "fixed")
            hist = [exact(t) for t in times[: k + 2]]
            c, q = classical[k]
            for _ in range(n):
                past = sum((c[j] * hist[-j] for j in range(1, k + 1)), ZERO)
                hist.append((q * h * d.F_0 - past) / (c[0] + q * h * d.k))
            claim(
                abs(y / hist[-1] - 1) < dec("1e-28"),
                f"BDF{k}, h = {h} s: the fixed-leading form reduces to the classical formula",
            )
            errs.append(abs(y - exact(dec(1000))))
            row[f"h={h}"] = s(y)
        slope = (errs[0] / errs[1]).ln() / dec(2).ln()
        row["observed_order"] = f"{slope:.4f}"
        claim(
            abs(slope - k) < dec("0.35"),
            f"BDF{k}: observed order between h = 50 s and 25 s is within 0.35 of {k}",
        )
        out["constant_step"][str(k)] = row
        times, t = [], ZERO
        steps = [dec(40) if i % 2 else dec(60) for i in range(20)]
        times = [ZERO - dec(50) * (k + 1 - i) for i in range(k + 1)] + [ZERO]
        for h in steps:
            t += h
            times.append(t)
        fixed = bdf_flc(k, times, exact, 20, d.k, d.F_0, "fixed")
        variable = bdf_flc(k, times, exact, 20, d.k, d.F_0, "variable")
        rel = abs(fixed / variable - 1)
        if k > 1:
            claim(
                rel > dec("1e-8"),
                f"BDF{k}, alternating steps: a variable leading coefficient moves the result by "
                "more than 1e-8 relative",
            )
        else:
            claim(
                fixed == variable or rel < dec("1e-30"),
                "BDF1, alternating steps: both forms coincide",
            )
        out["alternating_step"][str(k)] = {
            "y": s(fixed),
            "variable_coefficient_differs_by": f"{rel:.3e}" if k > 1 else "0",
        }
    out["alternating_step"]["steps"] = (
        "history at -50 (k+1), ..., -50, 0 s; then 60, 40, 60, 40, ... s, 20 steps"
    )
    return out


# output ------------------------------------------------------------------------------------------


def build() -> dict[str, Any]:
    cases: dict[str, Any] = {
        "TX-1": tx1(),
        "TX-2": tx2(),
        "TX-3": tx3(),
        "TX-4": tx4(),
        "TX-5": tx5(),
        "TX-6": tx6(),
    }
    cases |= tx7_all()
    cases["TX-8"] = tx8()
    cases["TX-9"], cases["TX-9B"] = tx9(cases["TX-4"])
    return {
        "format": "tx-reference-v1",
        "generator": "docs/derivations/scripts/tx_reference.py",
        "criterion": {
            "E": "max over grid and columns of |y - y_ref| / s_q",
            "C": C_TOL,
            "loosest_band": s(LOOSEST),
        },
        "cases": cases,
        "bdf": bdf_table(),
        "claims": CLAIMS,
    }


def main(argv: list[str]) -> int:
    data = (json.dumps(build(), indent=1, ensure_ascii=False) + "\n").encode()
    if "--check" in argv:
        same = OUT.exists() and OUT.read_bytes() == data
        print(f"tx_reference: {'PASS' if same else 'FAIL'} ({len(CLAIMS)} claims)")
        return 0 if same else 1
    OUT.write_bytes(data)
    print(f"tx_reference: wrote {OUT.name} ({len(CLAIMS)} claims)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
